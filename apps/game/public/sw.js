// Keeps the game playable offline once visited: everything it has fetched stays in a cache named for this version.
const VERSION = `undertaken-${new URL(location.href).searchParams.get('v')}`;

self.addEventListener('install', () => self.skipWaiting());

self.addEventListener('activate', (event) => {
  event.waitUntil(caches.keys().then((names) => Promise.all(names.filter((name) => name !== VERSION).map((name) => caches.delete(name)))).then(() => self.clients.claim()));
});

self.addEventListener('fetch', (event) => {
  const { request } = event;
  if (request.method !== 'GET' || new URL(request.url).origin !== location.origin) return;
  event.respondWith(fetch(request).then(async (response) => {
    if (response.ok) (await caches.open(VERSION)).put(request, response.clone());
    return response;
  }).catch(async () => (await caches.match(request)) ?? Response.error()));
});
