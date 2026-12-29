/** Каталог магических предметов dnd.su (порт magic_items_api.py). */

import { itemId, itemPath, blocksFromHtml, type Block } from "../core/description";
import { articleHtml, pageName, parseFilterItems, parseOptionsMap, stripTags } from "../core/dndParsing";
import { normalizeName } from "../core/textSearch";
import { download } from "./net";

export interface MagicItem {
  id: string;
  name: string;
  link: string;
  letter: string;
  types: string[];
  rarities: string[];
  attunements: string[];
}

export interface MagicItemsCatalog {
  items: MagicItem[];
  typeOrder: string[];
  rarityOrder: string[];
  attunementOrder: string[];
  letters: string[];
  typeByCode: Record<string, string>;
  rarityByCode: Record<string, string>;
  attunementByCode: Record<string, string>;
}

const ITEMS_PAGE_URL = "https://dnd.su/items/";
const ITEMS_LIST_URL = "https://dnd.su/piece/items/index-list/";
const ITEM_BLOCK = "<div class='col list-item__spell for_filter'";

export function normalizeItemId(value: unknown): string {
  return itemId(value);
}

function titles(codes: unknown, byCode: Record<string, string>): string[] {
  const result: string[] = [];
  for (const code of (codes as unknown[]) ?? []) {
    const c = String(code);
    const title = byCode[c] || c;
    if (title && !result.includes(title)) result.push(title);
  }
  return result;
}

function parseItems(
  fragment: string,
  typeByCode: Record<string, string>,
  rarityByCode: Record<string, string>,
  attunementByCode: Record<string, string>,
  filterItems: Record<string, unknown>,
): MagicItem[] {
  const items: MagicItem[] = [];
  for (const chunk of fragment.split(ITEM_BLOCK).slice(1)) {
    const gt = chunk.indexOf(">");
    if (gt < 0) continue;
    const head = chunk.slice(0, gt);
    const body = chunk.slice(gt + 1);
    const idMatch = /data-id='(\d+)'/.exec(head);
    const letterMatch = /data-letter='([^']*)'/.exec(head);
    const titleMatch = /<div class='list-item-title'>(.*?)<\/div>/s.exec(body);
    const linkMatch = /href='([^']+)'/.exec(body);
    if (!(idMatch && letterMatch && titleMatch && linkMatch)) continue;
    const name = stripTags(titleMatch[1]).replace(/\s+/g, " ").trim();
    if (!name) continue;
    const itemIdValue = idMatch[1];
    const info = (filterItems[itemIdValue] as Record<string, unknown>) ?? {};
    let link = linkMatch[1].replace(/&amp;/g, "&").trim();
    link = itemPath(link) || link;
    items.push({
      id: itemIdValue,
      name,
      link,
      letter: letterMatch[1].trim().toLowerCase(),
      types: titles(info.type, typeByCode),
      rarities: titles(info.quality, rarityByCode),
      attunements: titles(info.attunement, attunementByCode),
    });
  }
  return items;
}

export async function fetchCatalog(
  timeout = 25,
): Promise<[boolean, MagicItemsCatalog | null]> {
  let page: string;
  let fragment: string;
  try {
    page = await download(ITEMS_PAGE_URL, timeout);
    fragment = await download(ITEMS_LIST_URL, timeout);
  } catch {
    return [false, null];
  }
  const { byCode: typeByCode, order: typeOrder } = parseOptionsMap(page, "type");
  const { byCode: rarityByCode, order: rarityOrder } = parseOptionsMap(
    page,
    "quality",
  );
  const { byCode: attunementByCode, order: attunementOrder } = parseOptionsMap(
    page,
    "attunement",
  );
  const filterItems = parseFilterItems(fragment);
  const items = parseItems(
    fragment,
    typeByCode,
    rarityByCode,
    attunementByCode,
    filterItems,
  );
  if (!items.length) return [false, null];

  items.sort((a, b) => {
    const na = normalizeName(a.name);
    const nb = normalizeName(b.name);
    if (na !== nb) return na < nb ? -1 : 1;
    return a.name.toLowerCase() < b.name.toLowerCase() ? -1 : 1;
  });
  const letters = [...new Set(items.map((i) => i.letter).filter(Boolean))].sort();
  return [
    true,
    {
      items,
      typeOrder,
      rarityOrder,
      attunementOrder,
      letters,
      typeByCode,
      rarityByCode,
      attunementByCode,
    },
  ];
}

let catalogCache: MagicItemsCatalog | null = null;
let byId: Record<string, MagicItem> = {};
const detailsCache = new Map<string, { id: string; name: string; link: string; blocks: Block[] }>();

export async function getCatalog(
  force = false,
): Promise<[boolean, MagicItemsCatalog | null]> {
  if (catalogCache !== null && !force) {
    return [true, catalogCache];
  }
  const [ok, data] = await fetchCatalog();
  if (ok && data !== null) {
    catalogCache = data;
    byId = Object.fromEntries(data.items.map((i) => [i.id, i]));
    return [true, data];
  }
  if (catalogCache !== null) {
    return [false, catalogCache];
  }
  return [false, null];
}

export function getCachedItem(identifier: unknown): MagicItem | null {
  const key = normalizeItemId(identifier);
  if (key && key in byId) return byId[key];
  if (catalogCache === null) return null;
  const path = itemPath(identifier);
  const raw = String(identifier ?? "").trim();
  for (const item of catalogCache.items) {
    if ((path && item.link === path) || (raw && item.link === raw)) {
      return item;
    }
  }
  return null;
}

export async function getItem(
  identifier: unknown,
): Promise<MagicItem | null> {
  const cached = getCachedItem(identifier);
  if (cached !== null) return cached;
  if (catalogCache === null) {
    await getCatalog(false);
    return getCachedItem(identifier);
  }
  return null;
}

export async function fetchItemDetails(
  identifier: unknown,
  timeout = 20,
): Promise<[boolean, { id: string; name: string; link: string; blocks: Block[] } | null]> {
  const item = await getItem(identifier);
  const key = normalizeItemId(identifier);
  let link = "";
  if (item !== null) {
    link = item.link;
  } else {
    link = itemPath(identifier);
    if (!link && key) link = `/items/${key}/`;
  }
  if (!link) return [false, null];
  const url = link.startsWith("http") ? link : "https://dnd.su" + link;
  let page: string;
  try {
    page = await download(url, timeout);
  } catch {
    return [false, null];
  }
  const body = articleHtml(page);
  if (!body) return [false, null];
  const blocks = blocksFromHtml(body);
  if (!blocks.length) return [false, null];
  const name = pageName(page) || (item !== null ? item.name : link);
  return [
    true,
    {
      id: key || (item !== null ? item.id : ""),
      name,
      link,
      blocks,
    },
  ];
}

export function getCachedItemDetails(
  identifier: unknown,
): { id: string; name: string; link: string; blocks: Block[] } | null {
  let key = normalizeItemId(identifier);
  if (!key) {
    const path = itemPath(identifier);
    key = normalizeItemId(path);
  }
  if (!key) return null;
  return detailsCache.get(key) ?? null;
}

export async function getItemDetails(
  identifier: unknown,
  timeout = 20,
): Promise<[boolean, { id: string; name: string; link: string; blocks: Block[] } | null]> {
  const key = normalizeItemId(identifier);
  if (key) {
    const cached = detailsCache.get(key);
    if (cached !== undefined) return [true, cached];
  }
  const [ok, details] = await fetchItemDetails(identifier, timeout);
  if (ok && details) {
    const cacheKey = details.id || key;
    if (cacheKey) detailsCache.set(cacheKey, details);
    return [true, details];
  }
  if (key) {
    const cached = detailsCache.get(key);
    if (cached !== undefined) return [true, cached];
  }
  return [false, null];
}
