/** Общие хелперы разбора HTML-страниц dnd.su (порт dnd_parsing.py). */

import { stripTags, unescape } from "./html";

const ARTICLE_RE = new RegExp(
  '<div class="card__body new-article"[^>]*>(.*?)</div>\\s*' +
    '<div class="card__footer">',
  "s",
);

function escapeRegExp(value: string): string {
  return value.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

/** Соответствие кодов фильтра (data-list) их названиям с dnd.su. */
export function parseOptionsMap(
  page: string,
  name: string,
): { byCode: Record<string, string>; order: string[] } {
  const match = new RegExp(
    `name=["']${escapeRegExp(name)}["'][^>]*data-list=(["'])(.*?)\\1`,
    "s",
  ).exec(page);
  if (!match) {
    return { byCode: {}, order: [] };
  }
  let groups: unknown;
  try {
    groups = JSON.parse(unescape(match[2]));
  } catch {
    return { byCode: {}, order: [] };
  }
  const byCode: Record<string, string> = {};
  const order: string[] = [];
  for (const group of Array.isArray(groups) ? groups : []) {
    for (const item of (group as { list?: unknown[] }).list ?? []) {
      const code = String((item as { value?: unknown }).value ?? "").trim();
      const title = String((item as { title?: unknown }).title ?? "").trim();
      if (!code || !title) continue;
      byCode[code] = title;
      if (!order.includes(title)) order.push(title);
    }
  }
  return { byCode, order };
}

/** Разбирает window.filterItems = {...}; из фрагмента списка. */
export function parseFilterItems(fragment: unknown): Record<string, unknown> {
  const source = String(fragment ?? "");
  const marker = /window\.filterItems\s*=\s*/.exec(source);
  if (!marker) return {};
  const start = (marker.index ?? 0) + marker[0].length;
  if (source[start] !== "{") return {};
  let depth = 0;
  let inString = false;
  let escaped = false;
  let end = -1;
  for (let i = start; i < source.length; i++) {
    const ch = source[i];
    if (inString) {
      if (escaped) {
        escaped = false;
      } else if (ch === "\\") {
        escaped = true;
      } else if (ch === '"') {
        inString = false;
      }
      continue;
    }
    if (ch === '"') {
      inString = true;
    } else if (ch === "{") {
      depth += 1;
    } else if (ch === "}") {
      depth -= 1;
      if (depth === 0) {
        end = i + 1;
        break;
      }
    }
  }
  if (end < 0) return {};
  try {
    return JSON.parse(source.slice(start, end)) as Record<string, unknown>;
  } catch {
    return {};
  }
}

/** Возвращает HTML тела статьи card__body new-article или пустую строку. */
export function articleHtml(page: unknown): string {
  const match = ARTICLE_RE.exec(String(page ?? ""));
  return match ? match[1] : "";
}

/** Имя сущности из заголовка страницы dnd.su. */
export function pageName(page: unknown, fallback = ""): string {
  const value = String(page ?? "");
  let match =
    /<span[^>]*data-copy="([^"]+)"/s.exec(value) ||
    /<h1[^>]*>(.*?)<\/h1>/s.exec(value) ||
    /<title[^>]*>(.*?)<\/title>/s.exec(value);
  if (!match) return fallback;
  let name = unescape(match[1].replace(/<[^>]+>/g, " "));
  name = name.replace(/\s+/g, " ").trim();
  for (const separator of [" — ", " – ", " / "]) {
    if (name.includes(separator)) {
      name = name.split(separator, 1)[0].trim();
    }
  }
  return name || fallback;
}

export { stripTags };
