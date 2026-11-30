// Offline support for the phone app.
// Page: network first (so updates arrive), cached copy when offline.
// Pieces, engine, icons: cache first -> instant, never blank while the network is slow.
// Bump CACHE when any of those files change.
const CACHE = 'chess-master-v3';
const FILES = ['./', 'index.html', 'manifest.webmanifest', 'lib/chess.min.js', 'wasm/stockfish.js', 'wasm/stockfish.wasm',
  'icons/icon-180.png', 'icons/icon-192.png', 'icons/icon-512.png',
  ...['p', 'n', 'b', 'r', 'q', 'k'].flatMap(t => ['w', 'b'].map(c => `pieces/${c}${t}.png`))];

self.addEventListener('install', e => e.waitUntil(caches.open(CACHE).then(c => c.addAll(FILES)).then(() => self.skipWaiting())));
self.addEventListener('activate', e => e.waitUntil(
  caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim())));

const store = (req, res) => { if (res.ok){ const copy = res.clone(); caches.open(CACHE).then(c => c.put(req, copy)); } return res; };
self.addEventListener('fetch', e => {
  if (e.request.method !== 'GET') return;
  if (e.request.mode === 'navigate')
    return e.respondWith(fetch(e.request).then(r => store(e.request, r))
      .catch(() => caches.match(e.request, {ignoreSearch: true}).then(r => r || caches.match('index.html'))));
  e.respondWith(caches.match(e.request, {ignoreSearch: true}).then(hit => hit || fetch(e.request).then(r => store(e.request, r))));
});
