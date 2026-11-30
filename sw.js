// Offline support for the phone app: network first (so updates arrive), cached copy when offline.
const CACHE = 'chess-master-v2';
const FILES = ['./', 'index.html', 'manifest.webmanifest', 'lib/chess.min.js', 'wasm/stockfish.js', 'wasm/stockfish.wasm',
  'icons/icon-180.png', 'icons/icon-192.png', 'icons/icon-512.png',
  ...['p', 'n', 'b', 'r', 'q', 'k'].flatMap(t => ['w', 'b'].map(c => `pieces/${c}${t}.png`))];

self.addEventListener('install', e => e.waitUntil(caches.open(CACHE).then(c => c.addAll(FILES)).then(() => self.skipWaiting())));
self.addEventListener('activate', e => e.waitUntil(
  caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim())));
self.addEventListener('fetch', e => {
  if (e.request.method !== 'GET') return;
  e.respondWith(fetch(e.request)
    .then(r => { const copy = r.clone(); caches.open(CACHE).then(c => c.put(e.request, copy)); return r; })
    .catch(() => caches.match(e.request, {ignoreSearch: true})));
});
