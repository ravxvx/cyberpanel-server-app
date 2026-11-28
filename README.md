# Server App for CyberPanel

Your whole CyberPanel server on the phone - an installable web app (PWA) at `https://<panel-address>:8090/serverApp/`.

<p align="center">
  <img src="docs/screenshots/1-home.png" width="200" alt="Overview with alerts">
  <img src="docs/screenshots/2-websites.png" width="200" alt="Websites">
  <img src="docs/screenshots/3-updates.png" width="200" alt="System updates">
  <img src="docs/screenshots/4-ai.png" width="200" alt="AI assistant">
  <img src="docs/screenshots/5-docker.png" width="200" alt="Docker containers">
  <img src="docs/screenshots/6-security.png" width="200" alt="Security">
</p>

<sub>Screenshots with sample data.</sub>

- **Overview:** alerts (website down, service stopped, SSL expiring, disk or memory nearly full, infected files, stopped containers, security updates waiting, restart needed, PHP or MariaDB without security support, CyberPanel update), CPU / memory / disk / uptime, services with Restart.
- **Websites:** HTTP status, response time, WordPress and PHP version, SSL days left, last WP Toolkit Pro backup, Backup and Open buttons.
- **Updates:** Ubuntu packages (security fixes marked, grouped: PHP, Database, Web server, Kernel, Docker...), install security updates or all updates, automatic security updates on/off, restart the server when needed; CyberPanel installed vs newest; PHP versions with end of security support and the websites using them; MariaDB version and support.
- **Docker:** containers with Restart / Start.
- **AI:** chat with the Docker Suite AI assistant on the phone (same provider and key, same safety rules: read-only commands run on their own, anything that changes the server waits for your OK, secrets and disks are blocked, everything is logged). Needs Docker Suite with an AI provider set up.
- **Security:** IPs blocked by CrowdSec, ImunifyAV findings, open firewall services and ports, recent logins, last plugin-protection repair (Docker Suite).

Works with [WordPress Toolkit Pro](https://github.com/ravxvx/cyberpanel-wordpress-toolkit-pr) and [Docker Suite](https://github.com/ravxvx/cyberpanel-docker-suite) when they are installed; without them those parts are simply empty. Docker Suite's plugin protection also keeps Server App after CyberPanel upgrades.

## Install (as root)
```
cp serverApp.zip /usr/local/CyberCP/serverApp.zip      # the zip must be named exactly serverApp.zip
cd /usr/local/CyberCP
/usr/local/CyberCP/bin/python pluginInstaller/pluginInstaller.py install --pluginName serverApp
```
Refresh the panel with Ctrl+F5 - "Server App" appears in the sidebar. Ready zip: `dist/serverApp.zip`.

## On the phone
Open `https://<panel-address>:8090/serverApp/` in Chrome (Android) and choose **Install app**, or in Safari (iPhone) **Share > Add to Home Screen**. Log in with your normal panel login (administrators only).
Installing needs the panel on a domain with a real SSL certificate (CyberPanel: **SSL > Hostname SSL**); with an IP address and a self-signed certificate it works in the browser but cannot be installed.

## Security
- Every page and API call requires an administrator session of the panel.
- Actions are validated on the server: only an allow-list of services can be restarted, only existing containers and websites are accepted, the server restart needs the word RESTART.
- Package installs never remove packages (`apt-get upgrade`, existing config files are kept) and run as their own systemd unit with a log.

## License
MIT
