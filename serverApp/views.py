"""Server App - the whole CyberPanel server on the phone (installable web app)."""
import base64
import functools
import json
import os
import re
import shlex
import time
import traceback

from django.http import JsonResponse
from django.views.decorators.http import require_POST

PLUGIN_DIR = os.path.dirname(os.path.abspath(__file__))
COLLECT = os.path.join(PLUGIN_DIR, "collect.py")
UPDATES = os.path.join(PLUGIN_DIR, "updates.py")
PWA_DIR = os.path.join(PLUGIN_DIR, "pwa")
LOG_DIR = "/var/log/serverapp"
ERRLOG = LOG_DIR + "/plugin-errors.log"
B64_RE = re.compile(r"^[A-Za-z0-9+/=]{1,20000}$")
MAINT = "/usr/local/sbin/dockersuite-maint"   # Docker Suite's tool: safe update of own plugins from GitHub
# other panels the phone app can switch to: (folder that must exist, address, name)
PANELS = [(None, "/base/", "CyberPanel (full panel)"), ("dockerSuite", "/dockerSuite/", "Docker Suite"),
          ("wordpressToolkitPro", "/wordpressToolkitPro/", "WP Toolkit Pro")]
PWA_FILES = {"manifest.webmanifest": "application/manifest+json", "sw.js": "application/javascript",
             "icon-192.png": "image/png", "icon-512.png": "image/png", "icon-maskable.png": "image/png"}


def _run(command):
    # Lazy import: if CyberPanel moves this module only this plugin breaks, never the whole panel.
    from plogical.processUtilities import ProcessUtilities
    return ProcessUtilities.outputExecutioner(command)


def _sh(script):
    """Runs a shell snippet as root (the panel process itself is not root) and always returns text."""
    out = _run("bash -c " + shlex.quote(script))
    return out if isinstance(out, str) else ""


def _log_error(where, exc):
    try:
        line = "[%s] %s: %s\n%s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), where, exc, traceback.format_exc(limit=6))
        enc = base64.b64encode(line.encode("utf-8", "replace")).decode()
        _sh("mkdir -p %s && chmod 700 %s && echo %s | base64 -d >> %s" % (LOG_DIR, LOG_DIR, enc, shlex.quote(ERRLOG)))
    except Exception:  # noqa: BLE001
        pass


def guarded(fn):
    @functools.wraps(fn)
    def wrapper(request, *args, **kwargs):
        try:
            return fn(request, *args, **kwargs)
        except Exception as exc:  # noqa: BLE001
            _log_error(fn.__name__, exc)
            return JsonResponse({"ok": False, "error": "Internal error in %s: %s (details: %s)" % (fn.__name__, exc, ERRLOG)})
    return wrapper


def _is_admin(request):
    try:
        from plogical.acl import ACLManager
        return "userID" in request.session and bool(ACLManager.loadedACL(request.session["userID"])["admin"])
    except Exception:  # noqa: BLE001
        return False


def _json_from(out):
    out = (out or "").strip()
    try:
        return JsonResponse(json.loads(out.splitlines()[-1] if out else "{}"))
    except ValueError:
        return JsonResponse({"ok": False, "error": "Unexpected answer: %s" % out[-300:]})


def _detached(cmd):
    """Long or panel-restarting jobs run as their own systemd unit, so a panel restart cannot stop them."""
    unit = "serverapp-job-%d" % int(time.time() * 1000)
    _sh("mkdir -p %s; if command -v systemd-run >/dev/null 2>&1; then systemd-run --quiet --collect --unit=%s %s; "
        "else setsid nohup %s > /dev/null 2>&1 < /dev/null & fi" % (LOG_DIR, unit, cmd, cmd))


LOGIN_BOUNCE = ("<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width'>"
                "<title>Server App</title><script>try{localStorage.setItem('saReturn',String(Date.now()))}"
                "catch(e){}location.replace('/');</script><a href='/'>Log in</a>")


def app(request):
    from django.shortcuts import redirect, render
    if "userID" not in request.session:
        # Not logged in: go to the CyberPanel login, and leave a note so the panel sends us back here
        # afterwards (the snippet repair-menu.sh puts in the panel's base template reads it).
        from django.http import HttpResponse
        return HttpResponse(LOGIN_BOUNCE, status=401)  # not ok -> the service worker never caches it
    if not _is_admin(request):
        return redirect("/")
    base = os.path.dirname(PLUGIN_DIR)
    panels = [{"url": u, "name": n} for d, u, n in PANELS if d is None or os.path.isdir(os.path.join(base, d))]
    return render(request, "serverApp/app.html", {"panels": panels})


def pwa(request, name):
    from django.http import FileResponse, Http404
    if name not in PWA_FILES:
        raise Http404()
    resp = FileResponse(open(os.path.join(PWA_DIR, name), "rb"), content_type=PWA_FILES[name])
    if name == "sw.js":
        resp["Service-Worker-Allowed"] = "/serverApp/"
        resp["Cache-Control"] = "no-cache"
    return resp


@require_POST
@guarded
def api(request):
    if not _is_admin(request):
        return JsonResponse({"ok": False, "login": True, "error": "Please log in to the panel again."}, status=403)
    action = request.POST.get("action", "status")
    py = "python3 "
    if action == "status":
        return _json_from(_sh(py + shlex.quote(COLLECT) + " status"))
    if action == "act":
        data = request.POST.get("data64", "").strip()
        if not B64_RE.match(data):
            return JsonResponse({"ok": False, "error": "Invalid data."})
        return _json_from(_sh("%s%s act %s" % (py, shlex.quote(COLLECT), shlex.quote(data))))
    if action == "updates":
        return _json_from(_sh(py + shlex.quote(UPDATES) + " status"))
    if action == "upd_scan":
        _detached(py + shlex.quote(UPDATES) + " scan")
        return JsonResponse({"ok": True, "message": "Checking for updates (about a minute)..."})
    if action == "upd_run":
        kind = request.POST.get("kind", "")
        if kind not in ("security", "all"):
            return JsonResponse({"ok": False, "error": "Unknown kind."})
        _detached("%s%s run %s" % (py, shlex.quote(UPDATES), kind))
        return JsonResponse({"ok": True, "started": True})
    if action == "upd_autosec":
        on = request.POST.get("on") == "1"
        return _json_from(_sh("%s%s autosec %s" % (py, shlex.quote(UPDATES), "on" if on else "off")))
    if action in ("login_get", "login_iplock"):
        # CyberPanel logs you out when your IP changes (security level HIGH) - on a phone that happens all the time.
        from loginSystem.models import Administrator
        admin = Administrator.objects.get(pk=request.session["userID"])
        if action == "login_iplock":
            admin.securityLevel = 0 if request.POST.get("on") == "1" else 1   # 0 = HIGH (bound to IP), 1 = LOW
            admin.save(update_fields=["securityLevel"])
        return JsonResponse({"ok": True, "user": admin.userName, "iplock": int(admin.securityLevel or 0) == 0,
                             "twofa": bool(getattr(admin, "twoFA", 0))})
    if action == "reboot":
        if request.POST.get("confirm") != "RESTART":
            return JsonResponse({"ok": False, "error": "Type RESTART to confirm."})
        return _json_from(_sh(py + shlex.quote(UPDATES) + " reboot"))
    if action == "diag":
        if not os.path.exists(MAINT):
            return JsonResponse({"ok": False, "error": "The report needs Docker Suite 0.13 or newer."})
        return _json_from(_sh("%s diag" % MAINT))
    if action in ("self_check", "self_state", "self_update"):
        if not os.path.exists(MAINT):
            return JsonResponse({"ok": False, "error": "Updating from GitHub needs Docker Suite 0.12 or newer (its maintenance tool)."})
        if action == "self_update":
            _detached("%s pupdate serverApp" % MAINT)
            return JsonResponse({"ok": True, "started": True})
        return _json_from(_sh("%s %s serverApp" % (MAINT, "pcheck" if action == "self_check" else "pstate")))
    return JsonResponse({"ok": False, "error": "Unknown action."})
