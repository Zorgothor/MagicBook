/** Общий HTTP-клиент к dnd.su (порт net.py).

 * Единая точка всех сетевых запросов. В браузере запросы идут через
 * CORS-прокси (Cloudflare Worker), если он задан; иначе напрямую (будет
 * заблокировано CORS — см. README).
 */

import { DND_GATEWAY } from "./config";

export const CONNECTION_ERROR_TEXT = "Не удалось подключиться к dnd.su";

/**
 * Преобразует абсолютный URL dnd.su в URL прокси вида
 * GATEWAY/<host>/<path>. Прокси сам валидирует допустимые хосты и пути.
 */
export function resolveDndUrl(url: string, gateway: string = DND_GATEWAY): string {
  if (!gateway) {
    return url;
  }
  const match = /^https?:\/\/([^/]+)(\/.*)?$/.exec(url);
  if (!match) {
    return url;
  }
  const host = match[1];
  const path = match[2] || "/";
  return gateway.replace(/\/+$/, "") + "/" + host + path;
}

/** Загружает страницу и возвращает её текст (utf-8, ошибки игнорируются). */
export async function download(url: string, timeout = 20): Promise<string> {
  const target = resolveDndUrl(url);
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeout * 1000);
  try {
    const response = await fetch(target, {
      method: "GET",
      signal: controller.signal,
    });
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`);
    }
    const buffer = await response.arrayBuffer();
    return new TextDecoder("utf-8", { fatal: false }).decode(buffer);
  } finally {
    clearTimeout(timer);
  }
}
