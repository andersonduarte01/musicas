const CACHE_NAME = 'musicas-v1';
const OFFLINE_URL = '/offline/';

const PRECACHE = [
  '/',
  OFFLINE_URL,
  'https://cdn.tailwindcss.com',
  'https://cdn.jsdelivr.net/npm/daisyui@4/dist/full.min.css',
];

self.addEventListener('install', e => {
  e.waitUntil(
    caches.open(CACHE_NAME).then(cache => cache.addAll(PRECACHE)).then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', e => {
  e.waitUntil(
    caches.keys().then(keys =>
      Promise.all(keys.filter(k => k !== CACHE_NAME).map(k => caches.delete(k)))
    ).then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', e => {
  if (e.request.method !== 'GET') return;

  const url = new URL(e.request.url);

  // Requisições de API: network-only
  if (url.pathname.startsWith('/api/')) return;

  // Arquivos de mídia: network-only (stream)
  if (url.pathname.startsWith('/media/')) return;

  e.respondWith(
    fetch(e.request)
      .then(res => {
        // Cache respostas bem-sucedidas de assets estáticos
        if (res.ok && (url.pathname.startsWith('/static/') || url.hostname !== self.location.hostname)) {
          const clone = res.clone();
          caches.open(CACHE_NAME).then(c => c.put(e.request, clone));
        }
        return res;
      })
      .catch(() =>
        caches.match(e.request).then(cached => {
          if (cached) return cached;
          if (e.request.headers.get('accept')?.includes('text/html')) {
            return caches.match(OFFLINE_URL);
          }
        })
      )
  );
});
