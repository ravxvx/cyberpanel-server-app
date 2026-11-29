# Changelog

## 0.1.1
- Fix: the phone could not install the app ("cannot install"). Browsers load the web app manifest without the login cookie, and CyberPanel sends such requests to its login page; the manifest is now requested with credentials.

## 0.1.0
- First version: Overview with alerts, Websites, Updates (Ubuntu, CyberPanel, PHP, MariaDB), AI assistant (from Docker Suite), Docker, Security. Installable on the phone (manifest, service worker, icons). Daily update check at 04:41 plus "Check now". Joins Docker Suite's plugin protection when Docker Suite is installed.
