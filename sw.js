// Offline support. Code and JSON: answer from the cache, refresh in the background. Pictures and fonts: cache first.
const CACHE = 'f180-v2';
const SHELL = ['./', 'app.css', 'manifest.webmanifest', 'icon-192.png', 'fonts/NotoNastaliqUrdu.ttf',
  'js/core.js', 'js/ai.js', 'js/data.js', 'js/pages/index.js', 'js/pages/today.js', 'js/pages/review.js',
  'js/pages/vocab.js', 'js/pages/progress.js', 'js/pages/settings.js', 'js/pages/about.js',
  'js/pages/grammar.js', 'js/pages/listening.js', 'js/pages/scenes.js', 'js/pages/speaking.js', 'js/pages/reading.js', 'js/pages/library.js',
  'js/pages/writing.js', 'js/pages/culture.js', 'js/pages/tests.js', 'js/basic-words.js', 'icon-512.png', 'data/index.json', 'data/word-index.json'];
const HERE = new URL('./', self.location).href;

const isCode = url => /\.(js|css|html|webmanifest)$|\/$/.test(new URL(url).pathname);
const isFixed = url => /\.(jpg|jpeg|png|webp|svg|ttf|woff2|mp3)$/.test(new URL(url).pathname);
const cacheable = r => r && r.status === 200 && r.type === 'basic';

async function keep(cache, url) {
  const r = await fetch(url, { cache: 'no-cache' });
  if (cacheable(r)) await cache.put(url, r.clone());
  return r;
}

self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE).then(c => Promise.allSettled(SHELL.map(u => keep(c, new URL(u, HERE).href)))).then(() => self.skipWaiting()));
});

self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(names => Promise.all(names.filter(n => n.startsWith('f180-') && n !== CACHE).map(n => caches.delete(n))))
    .then(() => self.clients.claim()));
});

// The page hands over files it loaded before this worker was in charge.
self.addEventListener('message', e => {
  if (!Array.isArray(e.data?.keep)) return;
  e.waitUntil(caches.open(CACHE).then(async cache => {
    for (const url of e.data.keep) {
      if (url.startsWith(HERE) && !(await cache.match(url))) await keep(cache, url).catch(() => {});
    }
  }));
});

const stamp = r => r.headers.get('etag') || r.headers.get('last-modified');

// When one code file changed, refresh them all, so that old and new files never mix after a reload.
let refreshing = null;
function refreshCode(cache) {
  refreshing ||= (async () => {
    const urls = (await cache.keys()).map(r => r.url).filter(isCode);
    await Promise.allSettled(urls.map(u => keep(cache, u)));
    for (const client of await self.clients.matchAll()) client.postMessage('updated');
    refreshing = null;
  })();
  return refreshing;
}

async function answer(e, url) {
  const cache = await caches.open(CACHE);
  const saved = await cache.match(url);
  if (saved && isFixed(url)) return saved;
  const fresh = keep(cache, url);
  if (!saved) return fresh;
  e.waitUntil(fresh.then(r => {
    if (cacheable(r) && isCode(url) && stamp(r) !== stamp(saved)) return refreshCode(cache);
  }).catch(() => {}));
  return saved;
}

self.addEventListener('fetch', e => {
  const { request } = e;
  if (request.method !== 'GET' || !request.url.startsWith(HERE) || request.headers.has('range')) return;
  const url = request.mode === 'navigate' ? HERE : request.url.split('#')[0];
  // Build tools and tests are not part of the app.
  if (url.startsWith(`${HERE}build/`)) return;
  e.respondWith(answer(e, url).catch(() => new Response('', { status: 503, statusText: 'Offline' })));
});
