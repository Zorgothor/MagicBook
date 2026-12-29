/** Данные бестиария dnd.su (порт bestiary_api.py). */

import { parseFilterItems, parseOptionsMap, stripTags } from "../core/dndParsing";
import { normalizeName } from "../core/textSearch";
import { download } from "./net";
import { fetchCreature } from "./spellsApi";

export interface Creature {
  id: string;
  name: string;
  link: string;
  cr: string;
  letter: string;
  sizes: string[];
  types: string[];
}

export interface Bestiary {
  creatures: Creature[];
  sizeOrder: string[];
  typeOrder: string[];
  letters: string[];
  crValues: string[];
  sizeByCode: Record<string, string>;
  typeByCode: Record<string, string>;
  crByCode: Record<string, string>;
}

const BESTIARY_PAGE_URL = "https://dnd.su/bestiary/";
const BESTIARY_LIST_URL =
  "https://dnd.su/piece/bestiary/index-list/?content=multiverse";

const ITEM_BLOCK = "<div class='col list-item__beast";

function parseDangerMap(page: string): Record<string, string> {
  const match = /name=["']danger["'][^>]*data-list=(["'])(.*?)\1/s.exec(page);
  if (!match) return {};
  let groups: unknown;
  try {
    groups = JSON.parse(
      match[2].replace(/&quot;/g, '"').replace(/&amp;/g, "&"),
    );
  } catch {
    return {};
  }
  const byCode: Record<string, string> = {};
  for (const group of Array.isArray(groups) ? groups : []) {
    for (const item of (group as { list?: unknown[] }).list ?? []) {
      const code = String((item as { value?: unknown }).value ?? "").trim();
      const title = String((item as { title?: unknown }).title ?? "").trim();
      if (!code || !title) continue;
      const value = title.split(/\s*[-–]\s*/, 1)[0].trim();
      if (value) byCode[code] = value;
    }
  }
  return byCode;
}

function parseCreatures(
  fragment: string,
  sizeByCode: Record<string, string>,
  typeByCode: Record<string, string>,
  filterItems: Record<string, unknown>,
): Creature[] {
  const creatures: Creature[] = [];
  for (const chunk of fragment.split(ITEM_BLOCK).slice(1)) {
    const gt = chunk.indexOf(">");
    if (gt < 0) continue;
    const head = chunk.slice(0, gt);
    const body = chunk.slice(gt + 1);
    const idMatch = /data-id='(\d+)'/.exec(head);
    const letterMatch = /data-letter='([^']*)'/.exec(head);
    const titleMatch = /<div class='list-item-title'>(.*?)<\/div>/s.exec(body);
    const linkMatch = /href='([^']+)'/.exec(body);
    const crMatch = /list-mark__danger'>\[<span>([^<]*)<\/span>\]/.exec(body);
    if (!(idMatch && letterMatch && titleMatch && linkMatch && crMatch)) {
      continue;
    }
    const name = stripTags(titleMatch[1]).replace(/\s+/g, " ").trim();
    if (!name) continue;
    const creatureId = idMatch[1];
    const info = (filterItems[creatureId] as Record<string, unknown>) ?? {};
    const sizeCodes = ((info.size as unknown[]) ?? []).map((c) => String(c));
    const sizes: string[] = [];
    for (const code of sizeCodes) {
      const title = sizeByCode[code] ?? code;
      if (title && !sizes.includes(title)) sizes.push(title);
    }
    const typeCodes = ((info.type as unknown[]) ?? []).map((c) => String(c));
    const types: string[] = [];
    for (const code of typeCodes) {
      const title = typeByCode[code] ?? code;
      if (title && !types.includes(title)) types.push(title);
    }
    creatures.push({
      id: creatureId,
      name,
      link: linkMatch[1].replace(/&amp;/g, "&").trim(),
      cr: crMatch[1].trim(),
      letter: letterMatch[1].trim().toLowerCase(),
      sizes,
      types,
    });
  }
  return creatures;
}

export function crSortKey(cr: unknown): [number, number, string] {
  const value = String(cr ?? "").trim();
  if (!value) return [1, 998, value];
  if (value === "?" || value === "—" || value === "-") return [2, 999, value];
  try {
    if (value.includes("/")) {
      const [numerator, denominator] = value.split("/", 2);
      return [
        0,
        parseFloat(numerator) / parseFloat(denominator),
        value,
      ];
    }
    return [0, parseFloat(value), value];
  } catch {
    return [1, 997, value];
  }
}

export async function fetchBestiary(timeout = 25): Promise<[boolean, Bestiary | null]> {
  let page: string;
  let fragment: string;
  try {
    page = await download(BESTIARY_PAGE_URL, timeout);
    fragment = await download(BESTIARY_LIST_URL, timeout);
  } catch {
    return [false, null];
  }
  const { byCode: sizeByCode, order: sizeOrder } = parseOptionsMap(page, "size");
  const { byCode: typeByCode, order: typeOrder } = parseOptionsMap(page, "type");
  const crByCode = parseDangerMap(page);
  const filterItems = parseFilterItems(fragment);
  const creatures = parseCreatures(fragment, sizeByCode, typeByCode, filterItems);
  if (!creatures.length) return [false, null];

  creatures.sort((a, b) => {
    const na = normalizeName(a.name);
    const nb = normalizeName(b.name);
    if (na !== nb) return na < nb ? -1 : 1;
    return a.name.toLowerCase() < b.name.toLowerCase() ? -1 : 1;
  });
  const letters = [...new Set(creatures.map((c) => c.letter).filter(Boolean))].sort();
  const crValues = [...new Set(creatures.map((c) => c.cr).filter(Boolean))].sort(
    (a, b) => {
      const [a1, a2, a3] = crSortKey(a);
      const [b1, b2, b3] = crSortKey(b);
      if (a1 !== b1) return a1 - b1;
      if (a2 !== b2) return a2 - b2;
      return a3 < b3 ? -1 : a3 > b3 ? 1 : 0;
    },
  );
  return [
    true,
    {
      creatures,
      sizeOrder,
      typeOrder,
      letters,
      crValues,
      sizeByCode,
      typeByCode,
      crByCode,
    },
  ];
}

export async function fetchFilteredLinks(
  url: string,
  timeout = 20,
): Promise<[boolean, Set<string>, Set<string>]> {
  let page: string;
  try {
    page = await download(url, timeout);
  } catch {
    return [false, new Set(), new Set()];
  }
  const links = new Set<string>();
  const names = new Set<string>();
  for (const match of page.matchAll(/data-cardlink=['"](\/bestiary\/[^'"]+)['"]/g)) {
    let path = match[1].replace(/&amp;/g, "&").trim();
    if (!path) continue;
    path = path.split("?", 1)[0];
    if (!path.endsWith("/")) path += "/";
    links.add(path);
    const start = match.index ?? 0;
    const chunk = page.slice(start, start + 2500);
    const title = /itemprop="name"[^>]*>(.*?)<\/h2>/s.exec(chunk);
    if (title) {
      let value = stripTags(title[1]);
      value = value.split("[", 1)[0].trim();
      if (value) names.add(value.toLowerCase().replace(/ё/g, "е"));
    }
  }
  if (!links.size) {
    for (const match of page.matchAll(/href=['"](\/bestiary\/\d+-[^'"]+)['"]/g)) {
      let path = match[1].replace(/&amp;/g, "&").trim();
      path = path.split("?", 1)[0];
      if (!path.endsWith("/")) path += "/";
      links.add(path);
    }
  }
  return [true, links, names];
}

let bestiaryCache: Bestiary | null = null;
let bestiaryLoading: Promise<[boolean, Bestiary | null]> | null = null;

export async function getBestiary(
  force = false,
): Promise<[boolean, Bestiary | null]> {
  if (bestiaryCache !== null && !force) {
    return [true, bestiaryCache];
  }
  if (!force && bestiaryLoading !== null) {
    return bestiaryLoading;
  }
  const loading = fetchBestiary().then(([ok, data]) => {
    if (ok && data !== null) {
      bestiaryCache = data;
      return [true, data] as [boolean, Bestiary | null];
    }
    if (bestiaryCache !== null) {
      return [false, bestiaryCache] as [boolean, Bestiary | null];
    }
    return [false, null] as [boolean, Bestiary | null];
  });
  bestiaryLoading = loading;
  try {
    return await loading;
  } finally {
    if (bestiaryLoading === loading) bestiaryLoading = null;
  }
}

export async function fetchCreatureDetails(
  path: string,
  timeout = 20,
): Promise<[boolean, { name: string; link: string; blocks: unknown[] } | null]> {
  return fetchCreature(path, timeout, ["https://dnd.su"]);
}
