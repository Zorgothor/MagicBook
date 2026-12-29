/** Общие проверки и разбор ссылок D&D.su для парсеров описаний и переходов. */

export interface BestiaryLinkData {
  crByCode: Record<string, string>;
  typeByCode: Record<string, string>;
  sizeByCode: Record<string, string>;
}

export interface BestiaryLinkFilters {
  letter?: string[];
  cr?: string[];
  size?: string[];
  type?: string[];
}

export interface BestiaryLinkTarget {
  creature: string;
  url: string;
  filters: BestiaryLinkFilters;
  unsupported: Record<string, string[]>;
}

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

const ALLOWED_BESTIARY_HOSTS = new Set(["", "dnd.su", "www.dnd.su", "5e14.dnd.su"]);
const BESTIARY_CREATURE_RE = /^\/(?:homebrew\/)?bestiary\/\d+-[^/]+\/?$/i;

function hostOf(href: string): string {
  const match = /^(?:[a-z][a-z0-9+.-]*:)?\/\/([^/?#]+)/i.exec(href);
  if (!match) return "";
  let host = match[1].toLowerCase();
  const colon = host.indexOf(":");
  if (colon >= 0) host = host.slice(0, colon);
  return host;
}

function pathOf(href: string): string {
  let value = href;
  const scheme = value.indexOf("://");
  if (scheme >= 0) {
    const slash = value.indexOf("/", scheme + 3);
    value = slash >= 0 ? value.slice(slash) : "/";
  } else if (value.startsWith("//")) {
    const slash = value.indexOf("/", 2);
    value = slash >= 0 ? value.slice(slash) : "/";
  }
  const question = value.indexOf("?");
  if (question >= 0) value = value.slice(0, question);
  const hash = value.indexOf("#");
  if (hash >= 0) value = value.slice(0, hash);
  return value || "/";
}

function queryOf(href: string): string {
  const question = href.indexOf("?");
  if (question < 0) return "";
  let query = href.slice(question + 1);
  const hash = query.indexOf("#");
  if (hash >= 0) query = query.slice(0, hash);
  return query;
}

function decodeQueryPart(value: string): string {
  const spaced = value.replace(/\+/g, " ");
  try {
    return decodeURIComponent(spaced);
  } catch {
    return spaced;
  }
}

function parseQuery(query: string): Record<string, string[]> {
  const result: Record<string, string[]> = {};
  if (!query) return result;
  for (const pair of query.split("&")) {
    if (!pair) continue;
    const eq = pair.indexOf("=");
    const rawName = eq >= 0 ? pair.slice(0, eq) : pair;
    const rawValue = eq >= 0 ? pair.slice(eq + 1) : "";
    const name = decodeQueryPart(rawName);
    if (!name) continue;
    const value = decodeQueryPart(rawValue);
    const list = result[name] ?? [];
    list.push(value);
    result[name] = list;
  }
  return result;
}

function splitValues(raw: string[] | undefined): string[] {
  const result: string[] = [];
  for (const item of raw ?? []) {
    for (const part of String(item).split("|")) {
      const value = part.trim();
      if (value && !result.includes(value)) result.push(value);
    }
  }
  return result;
}

/** Нормализует ссылку на конкретное существо dnd.su. */
export function bestiaryCreaturePath(href: unknown): string {
  const value = String(href ?? "").trim();
  if (!value) return "";
  const host = hostOf(value);
  if (!ALLOWED_BESTIARY_HOSTS.has(host)) return "";
  let path = pathOf(value);
  if (!BESTIARY_CREATURE_RE.test(path)) return "";
  if (!path.endsWith("/")) path += "/";
  return path;
}

/** Разбирает ссылку на бестиарий в набор внутренних фильтров. */
export function parseBestiaryLink(
  href: unknown,
  data: BestiaryLinkData | null | undefined,
): BestiaryLinkTarget {
  const url = String(href ?? "").trim();
  const target: BestiaryLinkTarget = {
    creature: "",
    url,
    filters: {},
    unsupported: {},
  };
  const creature = bestiaryCreaturePath(url);
  if (creature) {
    target.creature = creature;
    return target;
  }
  if (!isBestiaryFilterHref(url)) {
    return target;
  }
  const query = parseQuery(queryOf(url));
  const letters: string[] = [];
  const crValues: string[] = [];
  const sizes: string[] = [];
  const types: string[] = [];
  const addUnsupported = (name: string, value: string): void => {
    const list = target.unsupported[name] ?? [];
    if (!list.includes(value)) list.push(value);
    target.unsupported[name] = list;
  };

  for (const raw of splitValues(query.letter)) {
    const value = raw.trim().toLowerCase();
    if (value && !letters.includes(value)) letters.push(value);
  }
  for (const code of splitValues(query.danger)) {
    const value = data?.crByCode?.[code];
    if (!value) addUnsupported("danger", code);
    else if (!crValues.includes(value)) crValues.push(value);
  }
  for (const code of splitValues(query.type)) {
    const value = data?.typeByCode?.[code];
    if (!value) addUnsupported("type", code);
    else if (!types.includes(value)) types.push(value);
  }
  for (const code of splitValues(query.size)) {
    const value = data?.sizeByCode?.[code];
    if (!value) addUnsupported("size", code);
    else if (!sizes.includes(value)) sizes.push(value);
  }
  const known = new Set(["letter", "danger", "type", "size"]);
  for (const [name, raw] of Object.entries(query)) {
    if (known.has(name)) continue;
    const values = splitValues(raw);
    if (values.length) target.unsupported[name] = values;
  }
  if (letters.length) target.filters.letter = letters;
  if (crValues.length) target.filters.cr = crValues;
  if (sizes.length) target.filters.size = sizes;
  if (types.length) target.filters.type = types;
  return target;
}

/** URL исходной страницы dnd.su для «прочих» фильтров. */
export function filteredBestiaryPageUrl(href: unknown): string {
  const query = queryOf(String(href ?? "").trim());
  if (!query) return "https://dnd.su/bestiary/";
  const parsed = parseQuery(query);
  const parts: string[] = [];
  for (const [name, values] of Object.entries(parsed)) {
    for (const value of values) {
      parts.push(`${encodeURIComponent(name)}=${encodeURIComponent(value)}`);
    }
  }
  return `https://dnd.su/bestiary/?${parts.join("&")}`;
}

export function describeUnsupported(
  unsupported: Record<string, string[]>,
): string {
  return Object.entries(unsupported)
    .map(([name, values]) => `${name}=${values.join("|")}`)
    .join(", ");
}
