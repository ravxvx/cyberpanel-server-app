# Changelog

## 0.1.2
- The phone app now returns to itself after you log in. Before, an expired session sent you to the CyberPanel login and then to the normal CyberPanel dashboard; now the app leaves a short-lived note and the panel jumps back to Server App right after login (only for logins started from the app).

## 0.1.1
- Fix: the phone could not install the app ("cannot install"). Browsers load the web app manifest without the login cookie, and CyberPanel sends such requests to its login page; the manifest is now requested with credentials.

## 0.1.0
- First version: Overview with alerts, Websites, Updates (Ubuntu, CyberPanel, PHP, MariaDB), AI assistant (from Docker Suite), Docker, Security. Installable on the phone (manifest, service worker, icons). Daily update check at 04:41 plus "Check now". Joins Docker Suite's plugin protection when Docker Suite is installed.
