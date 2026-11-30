// Service worker: при первом визите кладёт сайт в кеш, после этого сайт открывается без сети.
// Список файлов и версию подставляет сборка. Новая сборка даёт новую версию: старый кеш удаляется.
const VERSION = '__VERSION__';
const FILES = "__FILES__";
const CACHE = `lab-${VERSION}`;

self.addEventListener('install', (event) => {
  // cache: 'reload' — берём файлы с сервера, а не из HTTP-кеша браузера
  event.waitUntil(caches.open(CACHE).then((cache) => cache.addAll(FILES.map((file) => new Request(file, { cache: 'reload' })))).then(() => self.skipWaiting()));
});

self.addEventListener('activate', (event) => {
  event.waitUntil(caches.keys()
    .then((keys) => Promise.all(keys.filter((key) => key.startsWith('lab-') && key !== CACHE).map((key) => caches.delete(key))))
    .then(() => self.clients.claim()));
});

self.addEventListener('fetch', (event) => {
  const request = event.request;
  if (request.method !== 'GET' || new URL(request.url).origin !== self.location.origin) return;   // чужие запросы не трогаем
  if (request.mode === 'navigate') {
    // страницы: сначала сеть (свежая версия), без сети — копия из кеша, совсем без копии — страница 404
    event.respondWith(fetch(request).catch(async () => {
      const cache = await caches.open(CACHE);
      return (await cache.match(request, { ignoreSearch: true })) || (await cache.match('404.html')) || Response.error();
    }));
    return;
  }
  // остальное (стили, скрипты, шрифты, wasm): сначала кеш; имена файлов меняются вместе с версией
  event.respondWith(caches.match(request).then((hit) => hit || fetch(request)));
});
