#!/bin/sh
# Adds (or refreshes) the "Server App" sidebar link in a safe form: if the plugin's URL ever disappears
# (e.g. after a CyberPanel upgrade) the link is hidden instead of breaking the panel.
#   sh /usr/local/CyberCP/serverApp/repair-menu.sh && systemctl restart lscpd
IDX="${1:-/usr/local/CyberCP/baseTemplate/templates/baseTemplate/index.html}"
[ -f "$IDX" ] || { echo "Template not found: $IDX"; exit 1; }
LINK="{# SA-BEGIN #}{% url 'serverApp' as sa_url %}{% if sa_url %}<a href=\"{{ sa_url }}\" class=\"menu-item\"><div class=\"icon-wrapper\"><i class=\"fas fa-mobile-screen\"></i></div><span>Server App</span></a>{% endif %}{# SA-END #}"
sed -i '/SA-BEGIN/d' "$IDX"
for TARGET in "url 'ListWPSites' %}\" class=\"menu-item\"" "url 'listWebsites' %}\" class=\"menu-item\""; do
  if grep -q "$TARGET" "$IDX"; then sed -i "/$TARGET/i $LINK" "$IDX"; break; fi
done
if grep -q "SA-BEGIN" "$IDX"; then echo "Sidebar link added."; else echo "WARNING: could not add the link; open /serverApp/ directly."; exit 1; fi
