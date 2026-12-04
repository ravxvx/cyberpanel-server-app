# Changelog

## 0.2.3
- **Diagnostic report** card (Security tab): one tap builds a read-only summary of the server and copies it, ready to paste into a support chat. Passwords, keys and e-mail addresses are hidden. Needs Docker Suite 0.13+ (same report as its Diagnostics tab).

## 0.2.2
- **Panel login card** (Security tab): shows whether CyberPanel logs you out when your IP changes (its "security level" HIGH) and whether two-factor login is on, with one button to switch the IP binding off/on. On a phone the IP changes often, so with the binding on the panel keeps logging you out (for example when opening Email). Turning it off is suggested together with two-factor login.
- The app now also recognises CyberPanel's "IP changed, sign in again" answer and goes to the login (and back to the app afterwards).

## 0.2.1
- **New alert: PHP crashing.** Counts PHP fatal errors from the last hour in LiteSpeed's `stderr.log` (for example OPcache asking for more memory than a PHP process may use - the processes die at start and every page waits seconds). Warning from 1 error, red from 5, with the time of the last one and the error text.

## 0.2.0
- **Update from GitHub inside the app**: the Updates tab has a "Server App" card - installed vs newest version and an Update button. The update is done by Docker Suite's maintenance tool (0.12+): files checked first, the current version saved to `/root/serverapp-<version>-<date>.tar.gz`, panel tested after the switch, automatic rollback if it does not answer. The same update is also in Docker Suite > Settings.
- **Switch panel** button (top right): opens the full CyberPanel, Docker Suite or WP Toolkit Pro (only those installed). "Server App" in the panel's side menu brings you back.
- An expired session inside the app now also returns you to the app after logging in.

## 0.1.2
- The phone app now returns to itself after you log in. Before, an expired session sent you to the CyberPanel login and then to the normal CyberPanel dashboard; now the app leaves a short-lived note and the panel jumps back to Server App right after login (only for logins started from the app).

## 0.1.1
- Fix: the phone could not install the app ("cannot install"). Browsers load the web app manifest without the login cookie, and CyberPanel sends such requests to its login page; the manifest is now requested with credentials.

## 0.1.0
- First version: Overview with alerts, Websites, Updates (Ubuntu, CyberPanel, PHP, MariaDB), AI assistant (from Docker Suite), Docker, Security. Installable on the phone (manifest, service worker, icons). Daily update check at 04:41 plus "Check now". Joins Docker Suite's plugin protection when Docker Suite is installed.
