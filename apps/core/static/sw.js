const CACHE_NAME  = 'musicas-v2';
const AUDIO_CACHE = 'musicas-audio-v1';
const OFFLINE_URL = '/offline/';
const KEEP_CACHES = [CACHE_NAME, AUDIO_CACHE];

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
    caches.keys()
      .then(keys => Promise.all(keys.filter(k => !KEEP_CACHES.includes(k)).map(k => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', e => {
  if (e.request.method !== 'GET') return;

  const url = new URL(e.request.url);

  // API: network-only
  if (url.pathname.startsWith('/api/')) return;

  // Áudio salvo offline: cache-first (serve do cache se disponível)
  if (url.pathname.startsWith('/media/arquivos/musicas/')) {
    e.respondWith(
      caches.open(AUDIO_CACHE).then(cache =>
        cache.match(e.request).then(hit => hit || fetch(e.request))
      )
    );
    return;
  }

  // Demais /media/ (imagens, etc.): network-only
  if (url.pathname.startsWith('/media/')) return;

  e.respondWith(
    fetch(e.request)
      .then(res => {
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

// Mensagens da página: CACHE_AUDIO e UNCACHE_AUDIO
self.addEventListener('message', e => {
  const { type, audioUrl, downloadId } = e.data || {};
  const client = e.source;

  if (type === 'CACHE_AUDIO') {
    caches.open(AUDIO_CACHE).then(async cache => {
      try {
        const res = await fetch(audioUrl);
        if (res.ok) {
          await cache.put(audioUrl, res);
          client.postMessage({ type: 'AUDIO_CACHED', downloadId });
        } else {
          client.postMessage({ type: 'AUDIO_ERROR', downloadId });
        }
      } catch {
        client.postMessage({ type: 'AUDIO_ERROR', downloadId });
      }
    });
  }

  if (type === 'UNCACHE_AUDIO') {
    caches.open(AUDIO_CACHE).then(cache => cache.delete(audioUrl));
  }
});
