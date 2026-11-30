/* Офлайн-кэш Тренажёра. Версия меняется при сборке. */
const КЭШ = 'английский-3d3460c3';
const ФАЙЛЫ = ['./', './index.html', './manifest.json', './icon.svg'];

self.addEventListener('install', (событие) => {
  /* addAll падает целиком, если сервер отдал хоть один файл с Cache-Control: no-store
     или 404. Тогда офлайн не работает вовсе. Кладём по одному: что получилось — то и есть. */
  событие.waitUntil(
    caches.open(КЭШ)
      .then((кэш) => Promise.all(ФАЙЛЫ.map((файл) => кэш.add(файл).catch(() => null))))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (событие) => {
  событие.waitUntil(
    caches.keys()
      .then((ключи) => Promise.all(ключи.filter((к) => к !== КЭШ).map((к) => caches.delete(к))))
      .then(() => self.clients.claim())
  );
});

/* Оболочка приложения: если сети нет, отдаём index.html на любой переход. */
function оболочка() {
  return caches.match('./index.html')
    .then((найдено) => найдено || caches.match('./'))
    .then((найдено) => найдено || Response.error());
}

self.addEventListener('fetch', (событие) => {
  if (событие.request.method !== 'GET') return;
  const переход = событие.request.mode === 'navigate';
  событие.respondWith(
    caches.match(событие.request).then((найдено) => {
      if (найдено) return найдено;
      return fetch(событие.request)
        .then((ответ) => {
          if (ответ && ответ.ok && ответ.type !== 'opaque') {
            const копия = ответ.clone();
            caches.open(КЭШ).then((кэш) => кэш.put(событие.request, копия)).catch(() => {});
          }
          return ответ;
        })
        .catch(() => (переход ? оболочка() : Response.error()));
    })
  );
});
