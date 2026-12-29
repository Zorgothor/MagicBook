/**
 * Cloudflare Worker — CORS-прокси для dnd.su.
 *
 * Браузер не может напрямую читать ответы dnd.su из-за отсутствия CORS.
 * Worker выполняет серверный запрос к dnd.su и возвращает ответ с CORS,
 * не меняя формат (HTML остаётся HTML — его разбирает клиент).
 *
 * Схема запроса: {WORKER}/{host}/{path}, например
 *   https://magicbook-proxy.workers.dev/dnd.su/spells/
 *   https://magicbook-proxy.workers.dev/5e14.dnd.su/bestiary/70-manes/
 *
 * Ограничения безопасности:
 *  - только GET/OPTIONS;
 *  - только разрешённые хосты (dnd.su, 5e14.dnd.su);
 *  - только разрешённые префиксы путей;
 *  - запрещён произвольный прокси;
 *  - таймаут и ограничение частоты запросов;
 *  - краткое кэширование ответов.
 */

export const ALLOWED_HOSTS = new Set(["dnd.su", "5e14.dnd.su"]);

export const ALLOWED_PREFIXES = [
  "/spells/",
  "/piece/spells/",
  "/bestiary/",
  "/piece/bestiary/",
  "/items/",
  "/piece/items/",
  "/homebrew/",
];

export const UPSTREAM_TIMEOUT_MS = 20000;

/**
 * Разрешённый origin опубликованного MagicBook (GitHub Pages).
 * Задаётся переменной ALLOWED_ORIGIN в wrangler.toml ([vars]) и может быть
 * переопределён через env при развёртывании на другом домене.
 */
export const DEFAULT_ALLOWED_ORIGIN = "https://zorgothor.github.io";

/** Собирает CORS-заголовки для конкретного разрешённого origin. */
export function corsHeaders(origin = DEFAULT_ALLOWED_ORIGIN) {
  return {
    "Access-Control-Allow-Origin": origin,
    "Access-Control-Allow-Methods": "GET, OPTIONS",
    "Access-Control-Allow-Headers": "*",
    "Access-Control-Max-Age": "86400",
  };
}

const WINDOW_MS = 60_000;
const MAX_REQUESTS = 120;

/** Скользящее окно ограничения частоты по IP. */
export function createRateLimiter({ windowMs = WINDOW_MS, maxRequests = MAX_REQUESTS, now = Date.now } = {}) {
  const buckets = new Map();
  return function rateLimitExceeded(ip) {
    const current = now();
    let timestamps = buckets.get(ip);
    if (!timestamps) {
      timestamps = [];
      buckets.set(ip, timestamps);
    }
    const cutoff = current - windowMs;
    while (timestamps.length && timestamps[0] < cutoff) {
      timestamps.shift();
    }
    if (timestamps.length >= maxRequests) {
      return true;
    }
    timestamps.push(current);
    return false;
  };
}

/** Разбирает путь запроса в { host, path } или null при некорректном пути. */
export function parseTarget(pathname) {
  const match = /^\/([^/]+)(\/.*)$/.exec(pathname);
  if (!match) {
    return null;
  }
  return { host: match[1].toLowerCase(), path: match[2] };
}

export function isAllowed(host, path) {
  return (
    ALLOWED_HOSTS.has(host) &&
    ALLOWED_PREFIXES.some((prefix) => path.startsWith(prefix)) &&
    !path.includes("..")
  );
}

/**
 * Создаёт обработчик запросов. Зависимости передаются явно, чтобы логику
 * можно было тестировать без развёрнутого Worker.
 */
export function createHandler(deps = {}) {
  const {
    fetchImpl = globalThis.fetch,
    cachesImpl = globalThis.caches,
    setTimeoutImpl = setTimeout,
    clearTimeoutImpl = clearTimeout,
    allowedOrigin = null,
  } = deps;

  const rateLimitExceeded = createRateLimiter(deps.rateLimit || {});

  return async function handle(request, env, ctx) {
    const cors = corsHeaders(
      (env && env.ALLOWED_ORIGIN) || allowedOrigin || DEFAULT_ALLOWED_ORIGIN,
    );

    if (request.method === "OPTIONS") {
      return new Response(null, { status: 204, headers: cors });
    }
    if (request.method !== "GET") {
      return new Response("Method not allowed", {
        status: 405,
        headers: cors,
      });
    }

    const ip = request.headers.get("CF-Connecting-IP") || "unknown";
    if (rateLimitExceeded(ip)) {
      return new Response("Too many requests", {
        status: 429,
        headers: cors,
      });
    }

    const url = new URL(request.url);
    const target = parseTarget(url.pathname);
    if (!target) {
      return new Response("Bad request", { status: 400, headers: cors });
    }
    const { host, path } = target;
    const fullPath = path + (url.search || "");
    if (!isAllowed(host, fullPath)) {
      return new Response("Forbidden", { status: 403, headers: cors });
    }
    const targetUrl = `https://${host}${fullPath}`;

    const cache = cachesImpl.default;
    const cached = await cache.match(request);
    if (cached) {
      return cached;
    }

    const controller = new AbortController();
    const timer = setTimeoutImpl(() => controller.abort(), UPSTREAM_TIMEOUT_MS);
    try {
      const upstream = await fetchImpl(targetUrl, {
        method: "GET",
        redirect: "follow",
        headers: {
          "User-Agent":
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
          Accept: "*/*",
        },
        signal: controller.signal,
      });

      const response = new Response(upstream.body, upstream);
      response.headers.set(
        "Access-Control-Allow-Origin",
        cors["Access-Control-Allow-Origin"],
      );
      response.headers.set(
        "Access-Control-Allow-Methods",
        cors["Access-Control-Allow-Methods"],
      );
      response.headers.set(
        "Access-Control-Expose-Headers",
        "Content-Type",
      );

      if (upstream.ok) {
        response.headers.set("Cache-Control", "public, max-age=300");
        ctx.waitUntil(cache.put(request, response.clone()));
      }
      return response;
    } catch (error) {
      const aborted = controller.signal.aborted;
      return new Response(aborted ? "Upstream timeout" : "Upstream error", {
        status: aborted ? 504 : 502,
        headers: cors,
      });
    } finally {
      clearTimeoutImpl(timer);
    }
  };
}

const defaultHandler = createHandler();

export default {
  fetch: (request, env, ctx) => defaultHandler(request, env, ctx),
};
