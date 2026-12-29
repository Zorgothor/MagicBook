/** Общие проверки ссылок D&D.su для парсеров описаний (порт links.py). */

/**
 * Ссылка ведёт на страницу Бестиария с параметрами фильтрации.
 * Повторяет поведение Python urlparse: относительный путь и протокол-относительные
 * ссылки считаются принадлежащими dnd.su.
 */
export function isBestiaryFilterHref(href: unknown): boolean {
  const raw = String(href ?? "").trim();
  let value = raw;
  if (value.startsWith("//")) {
    value = "http:" + value;
  }

  let host = "";
  let path = value;
  let query = "";
  const absolute = /^(https?:\/\/)([^/?#]+)([^?#]*)(\?[^#]*)?/i.exec(value);
  if (absolute) {
    host = absolute[2].toLowerCase();
    path = absolute[3];
    query = absolute[4] || "";
  } else {
    const q = value.indexOf("?");
    if (q >= 0) {
      path = value.slice(0, q);
      query = value.slice(q + 1);
    }
  }

  if (host !== "" && host !== "dnd.su" && host !== "www.dnd.su") {
    return false;
  }
  if (path !== "/bestiary/" && path !== "/bestiary") {
    return false;
  }
  return Boolean(query);
}
