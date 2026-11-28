// Server App - service worker. Keeps the app shell for offline start; live data always comes from the server.
const CACHE = 'serverapp-v1';
const SHELL = ['/serverApp/', '/serverApp/icon-192.png', '/serverApp/manifest.webmanifest'];
self.addEventListener('install', e => { e.waitUntil(caches.open(CACHE).then(c => c.addAll(SHELL)).catch(() => {})); self.skipWaiting(); });
self.addEventListener('activate', e => { e.waitUntil(caches.keys().then(k => Promise.all(k.filter(x => x !== CACHE).map(x => caches.delete(x))))); self.clients.claim(); });
self.addEventListener('fetch', e => {
  const r = e.request;
  if (r.method !== 'GET' || !new URL(r.url).pathname.startsWith('/serverApp/')) { return; }
  e.respondWith(fetch(r).then(res => { if (res.ok && res.type === 'basic' && !res.redirected) { const cp = res.clone(); caches.open(CACHE).then(c => c.put(r, cp)); } return res; })
    .catch(() => caches.match(r)));
});
