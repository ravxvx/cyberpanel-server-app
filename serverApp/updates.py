#!/usr/bin/env python3
"""System updates for Server App (runs as root).

    updates.py scan            -> refreshes the package lists and writes /var/lib/dockermanager/updates.json
    updates.py status          -> JSON: last scan + the state of a running install
    updates.py run <kind>      -> security | all : installs packages (run detached by the panel)
    updates.py autosec on|off  -> automatic security updates (unattended-upgrades)
    updates.py reboot          -> reboots the server in 10 seconds

The scan is cached (daily cron + "Check now"), so opening the page never waits for apt.
"""
import glob
import json
import os
import re
import subprocess
import sys
import time

STATE_DIR = "/var/lib/serverapp"
SCAN = STATE_DIR + "/updates.json"
RUN = STATE_DIR + "/updates-run.json"
LOG = "/var/log/serverapp/updates.log"
ENV = dict(os.environ, DEBIAN_FRONTEND="noninteractive", NEEDRESTART_MODE="a", LC_ALL="C")
APT_OPTS = ["-y", "-o", "Dpkg::Options::=--force-confdef", "-o", "Dpkg::Options::=--force-confold"]
# end of security support (year, month). Sources: php.net/supported-versions, mariadb.org/about/#maintenance-policy,
# ubuntu.com/about/release-cycle (standard support).
PHP_EOL = {"5.6": (2018, 12), "7.0": (2019, 1), "7.1": (2019, 12), "7.2": (2020, 11), "7.3": (2021, 12), "7.4": (2022, 11),
           "8.0": (2023, 11), "8.1": (2025, 12), "8.2": (2026, 12), "8.3": (2027, 12), "8.4": (2028, 12), "8.5": (2029, 12)}
MARIADB_EOL = {"10.3": (2023, 5), "10.4": (2024, 6), "10.5": (2025, 6), "10.6": (2026, 7), "10.11": (2028, 2), "11.4": (2029, 5)}
UBUNTU_EOL = {"20.04": (2025, 5), "22.04": (2027, 6), "24.04": (2029, 5)}
CATEGORIES = [("PHP", re.compile(r"^(lsphp|php)")), ("Database", re.compile(r"^(mariadb|mysql|galera|libmariadb)")),
              ("Web server", re.compile(r"^(openlitespeed|lsws)")), ("Kernel", re.compile(r"^linux-")),
              ("Docker", re.compile(r"^(docker|containerd)")), ("Security tools", re.compile(r"^(crowdsec|imunify|clamav)"))]


def run(cmd, timeout=600, env=None):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env=env)
        return r.returncode, r.stdout + r.stderr
    except (subprocess.TimeoutExpired, OSError) as exc:
        return 1, str(exc)


def write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "w") as handle:
        json.dump(data, handle)
    os.replace(path + ".tmp", path)


def read_json(path):
    try:
        with open(path) as handle:
            return json.load(handle)
    except (OSError, ValueError):
        return {}


def eol_info(table, series):
    end = table.get(series)
    if not end:
        return None
    now = time.localtime()
    months_left = (end[0] - now.tm_year) * 12 + (end[1] - now.tm_mon)
    return {"until": "%04d-%02d" % end, "months_left": months_left, "ended": months_left < 0}


def upgradable():
    code, out = run(["apt", "list", "--upgradable"], timeout=120, env=ENV)
    pkgs = []
    for line in out.splitlines():
        m = re.match(r"^([^/\s]+)/(\S+)\s+(\S+)\s+\S+\s+\[upgradable from: ([^\]]+)\]", line)
        if not m:
            continue
        name, pockets, new, old = m.groups()
        cat = next((c for c, rx in CATEGORIES if rx.search(name)), "System")
        pkgs.append({"name": name, "from": old, "to": new, "security": "-security" in pockets, "category": cat})
    return pkgs


def cyberpanel():
    cur = {}
    for path in ("/usr/local/CyberCP/version.txt",):
        cur = read_json(path) or cur
    latest = {}
    try:
        import urllib.request
        req = urllib.request.Request("https://cyberpanel.net/version.txt", headers={"User-Agent": "serverApp"})
        with urllib.request.urlopen(req, timeout=20) as r:
            latest = json.loads(r.read().decode("utf-8", "replace"))
    except Exception:  # noqa: BLE001
        pass

    def key(d):
        return tuple(int(x) for x in re.findall(r"\d+", str(d.get("version", "")))) + (int(d.get("build", 0) or 0),)
    newer = bool(cur and latest) and key(latest) > key(cur)
    return {"current": "%s build %s" % (cur.get("version", "?"), cur.get("build", "?")) if cur else "",
            "latest": "%s build %s" % (latest.get("version", "?"), latest.get("build", "?")) if latest else "",
            "newer": newer}


def php():
    versions = []
    for binary in sorted(glob.glob("/usr/local/lsws/lsphp*/bin/php")):
        m = re.search(r"lsphp(\d)(\d+)", binary)
        if not m:
            continue
        series = "%s.%s" % (m.group(1), m.group(2))
        code, out = run([binary, "-r", "echo PHP_VERSION;"], timeout=20)
        versions.append({"series": series, "version": out.strip()[:20] if code == 0 else "", "eol": eol_info(PHP_EOL, series), "sites": []})
    by_series = {v["series"]: v for v in versions}
    for conf in glob.glob("/usr/local/lsws/conf/vhosts/*/vhost.conf"):
        site = conf.split("/")[-2]
        try:
            m = re.search(r"lsphp(\d)(\d+)", open(conf).read())
        except OSError:
            continue
        if m:
            series = "%s.%s" % (m.group(1), m.group(2))
            by_series.setdefault(series, {"series": series, "version": "", "eol": eol_info(PHP_EOL, series), "sites": []})["sites"].append(site)
    return sorted(by_series.values(), key=lambda v: [int(x) for x in v["series"].split(".")])


def database():
    for binary in ("mariadb", "mysql"):
        code, out = run([binary, "--version"], timeout=20)
        if code == 0:
            m = re.search(r"(\d+)\.(\d+)\.(\d+)-MariaDB", out)
            if m:
                series = "%s.%s" % (m.group(1), m.group(2))
                return {"product": "MariaDB", "version": ".".join(m.groups()), "series": series, "eol": eol_info(MARIADB_EOL, series)}
            m = re.search(r"(\d+\.\d+\.\d+)", out)
            return {"product": "MySQL", "version": m.group(1) if m else "", "series": "", "eol": None}
    return {}


def ubuntu():
    info = {}
    try:
        for line in open("/etc/os-release"):
            k, _, v = line.strip().partition("=")
            info[k] = v.strip('"')
    except OSError:
        pass
    reboot_pkgs = []
    try:
        reboot_pkgs = [p.strip() for p in open("/var/run/reboot-required.pkgs") if p.strip()]
    except OSError:
        pass
    auto = False
    try:
        auto = bool(re.search(r'Unattended-Upgrade\s+"1"', open("/etc/apt/apt.conf.d/20auto-upgrades").read()))
    except OSError:
        pass
    return {"name": info.get("PRETTY_NAME", ""), "version": info.get("VERSION_ID", ""), "eol": eol_info(UBUNTU_EOL, info.get("VERSION_ID", "")),
            "kernel": os.uname().release, "reboot": os.path.exists("/var/run/reboot-required"), "reboot_pkgs": sorted(set(reboot_pkgs))[:20],
            "auto_security": auto, "unattended": os.path.exists("/usr/bin/unattended-upgrade")}


def scan():
    code, out = run(["apt-get", "update", "-q"], timeout=300, env=ENV)
    data = {"time": int(time.time()), "apt_ok": code == 0, "apt_error": "" if code == 0 else out[-400:],
            "packages": upgradable(), "ubuntu": ubuntu(), "cyberpanel": cyberpanel(), "php": php(), "database": database()}
    pk = data["packages"]
    data["summary"] = {"total": len(pk), "security": sum(1 for p in pk if p["security"]),
                       "by_category": {c: sum(1 for p in pk if p["category"] == c) for c in sorted({p["category"] for p in pk})}}
    write_json(SCAN, data)
    return data


def log(text):
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "a") as handle:
        handle.write(time.strftime("%Y-%m-%d %H:%M:%S ") + text + "\n")


def install(kind):
    state = {"running": True, "done": False, "ok": False, "kind": kind, "started": int(time.time()), "log": []}

    def say(text):
        state["log"].append(time.strftime("%H:%M:%S ") + text)
        log("updates: " + text)
        write_json(RUN, state)
    try:
        say("refreshing package lists...")
        run(["apt-get", "update", "-q"], timeout=300, env=ENV)
        pkgs = upgradable()
        if kind == "security":
            names = [p["name"] for p in pkgs if p["security"]]
            if not names:
                say("no security updates waiting")
                state["ok"] = True
                return
            say("installing %d security update(s): %s" % (len(names), " ".join(names[:30]) + (" ..." if len(names) > 30 else "")))
            cmd = ["apt-get", "install", "--only-upgrade"] + APT_OPTS + names
        else:
            say("installing all %d update(s) (nothing is removed)" % len(pkgs))
            cmd = ["apt-get", "upgrade"] + APT_OPTS
        code, out = run(cmd, timeout=3600, env=ENV)
        for line in out.splitlines()[-25:]:
            state["log"].append(line[:200])
        if code != 0:
            raise RuntimeError("apt-get ended with code %d" % code)
        state["ok"] = True
        say("done")
        if os.path.exists("/var/run/reboot-required"):
            say("a restart of the server is needed to finish (for example a new kernel)")
    except Exception as exc:  # noqa: BLE001
        say("FAILED: %s" % exc)
    finally:
        state["running"], state["done"] = False, True
        write_json(RUN, state)
        scan()


def autosec(on):
    if on and not os.path.exists("/usr/bin/unattended-upgrade"):
        run(["apt-get", "install"] + APT_OPTS + ["unattended-upgrades"], timeout=600, env=ENV)
    with open("/etc/apt/apt.conf.d/20auto-upgrades", "w") as handle:
        handle.write('APT::Periodic::Update-Package-Lists "1";\nAPT::Periodic::Unattended-Upgrade "%s";\n' % ("1" if on else "0"))
    log("updates: automatic security updates %s" % ("on" if on else "off"))


def main():
    if os.geteuid() != 0:
        print(json.dumps({"ok": False, "error": "must run as root"}))
        return
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    arg = sys.argv[2] if len(sys.argv) > 2 else ""
    if cmd == "scan":
        scan()
        return
    if cmd == "run" and arg in ("security", "all"):
        st = read_json(RUN)
        if st.get("running") and time.time() - st.get("started", 0) < 3600:
            return
        install(arg)
        return
    if cmd == "autosec" and arg in ("on", "off"):
        autosec(arg == "on")
        data = read_json(SCAN)
        if data:
            data["ubuntu"] = ubuntu()
            write_json(SCAN, data)
        print(json.dumps({"ok": True}))
        return
    if cmd == "reboot":
        log("updates: server reboot requested from the panel")
        subprocess.Popen(["systemd-run", "--on-active=10", "--unit=serverapp-reboot-%d" % int(time.time()), "systemctl", "reboot"])
        print(json.dumps({"ok": True}))
        return
    if cmd == "status":
        print(json.dumps({"ok": True, "scan": read_json(SCAN), "run": read_json(RUN)}))
        return
    print(json.dumps({"ok": False, "error": "unknown command"}))


if __name__ == "__main__":
    main()
