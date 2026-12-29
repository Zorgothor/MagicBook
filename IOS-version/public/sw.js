/* MagicBook service worker.
 *
 * Стратегия кэширования (разделение источников данных):
 *  - оболочка приложения и статические ресурсы (HTML/JS/CSS/шрифты/иконки)
 *    кэшируются по precache-manifest.json под версионированным именем кэша;
 *  - пользовательские данные хранятся только в IndexedDB и в этот кэш
 *    НЕ попадают;
 *  - данные dnd.su загружаются сетью (через наш Worker) и кэшируются
 *    приложением в IndexedDB, а не этим service worker;
 *  - временные сетевые запросы проходят без кэширования.
 *
 * При каждой сборке идентификатор __BUILD_ID__ заменяется на новый, поэтому
 * браузер устанавливает новый service worker и согласованный набор ресурсов.
 */

const CACHE_PREFIX = "magicbook-";
const BUILD_ID = "__BUILD_ID__";
const CACHE_NAME = CACHE_PREFIX + BUILD_ID;
const MANIFEST_URL = new URL("precache-manifest.json", self.location).href;

self.addEventListener("install", (event) => {
  event.waitUntil(
    (async () => {
      const cache = await caches.open(CACHE_NAME);
      try {
        const response = await fetch(MANIFEST_URL);
        if (!response.ok) {
          throw new Error("manifest fetch failed");
        }
        const manifest = await response.json();
        const files = Array.isArray(manifest.files) ? manifest.files : [];
        if (files.length) {
          await cache.addAll(files);
        }
      } catch (error) {
        // Не удалось получить манифест (например, офлайн при установке):
        // оставляем пустой кэш — оболочка докачается при следующем запуске.
        console.warn("[sw] precache skipped:", error);
      }
      await self.skipWaiting();
    })(),
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    (async () => {
      const keys = await caches.keys();
      await Promise.all(
        keys
          .filter((key) => key.startsWith(CACHE_PREFIX) && key !== CACHE_NAME)
          .map((key) => caches.delete(key)),
      );
      await self.clients.claim();
    })(),
  );
});

self.addEventListener("fetch", (event) => {
  const request = event.request;
  if (request.method !== "GET") {
    return;
  }

  const url = new URL(request.url);

  // Внешние запросы (dnd.su, наш Worker) не трогаем: пусть идут сетью,
  // приложение само решает, что и как кэшировать в IndexedDB.
  if (url.origin !== self.location.origin) {
    return;
  }

  // Навигация — мгновенный ответ из precache с фоновым обновлением.
  // Это убирает чёрный экран при iOS-свайпе «Назад», когда WebKit
  // перезапрашивает оболочку приложения.
  if (request.mode === "navigate") {
    event.respondWith(
      (async () => {
        const cache = await caches.open(CACHE_NAME);
        const cached =
          (await cache.match(request)) ||
          (await cache.match(new URL("index.html", self.location).href));
        const network = fetch(request)
          .then(async (response) => {
            if (response && response.ok) {
              await cache.put(request, response.clone());
            }
            return response;
          })
          .catch(() => null);
        if (cached) {
          event.waitUntil(network);
          return cached;
        }
        const response = await network;
        if (response) {
          return response;
        }
        return new Response("", { status: 503, statusText: "Offline" });
      })(),
    );
    return;
  }

  // Статические ресурсы — cache-first с докачкой.
  event.respondWith(
    caches.match(request).then((cached) => {
      if (cached) {
        return cached;
      }
      return fetch(request).then((response) => {
        if (response.ok) {
          const copy = response.clone();
          caches.open(CACHE_NAME).then((cache) => cache.put(request, copy));
        }
        return response;
      });
    }),
  );
});
