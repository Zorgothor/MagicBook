/** Клиент dnd.su: заклинания и существа (порт dnd_api.py). */

import {
  blocksFromCreatureHtml,
  blocksFromHtml,
  creaturePath,
  type Block,
} from "../core/description";
import { articleHtml, pageName } from "../core/dndParsing";
import { Spell } from "../core/spells";
import { download } from "./net";

export const SPELLS_URL = "https://dnd.su/spells/";
export const SPELLS_DATA_URL = "https://dnd.su/piece/spells/index-list/";
export const CREATURE_SITES = ["https://5e14.dnd.su", "https://dnd.su"];

/** Проверяет доступность интернета по сайту dnd.su. */
export async function checkInternet(timeout = 5): Promise<boolean> {
  try {
    await download(SPELLS_URL, timeout);
    return true;
  } catch {
    return false;
  }
}

/** Загружает заклинания с dnd.su. Возвращает (успешно, список). */
export async function fetchSpells(timeout = 20): Promise<[boolean, Spell[]]> {
  let data: string;
  try {
    data = await download(SPELLS_DATA_URL, timeout);
  } catch {
    return [false, []];
  }
  const match = /window\.LIST\s*=\s*(\{.*\})\s*;?\s*<\/script>/s.exec(data);
  if (!match) {
    return [false, []];
  }
  let payload: { cards?: Record<string, unknown>[] };
  try {
    payload = JSON.parse(match[1]);
  } catch {
    return [false, []];
  }
  const spells: Spell[] = [];
  let index = 0;
  for (const card of payload.cards ?? []) {
    index += 1;
    const title = String(card.title ?? "").trim();
    if (!title) continue;
    const levelRaw = String(card.level ?? "1").trim();
    const isCurse =
      levelRaw.toLowerCase() === "заговор" || card.item_prefix === 0;
    let level: number;
    if (isCurse) {
      level = 0;
    } else if (/^\d+$/.test(levelRaw)) {
      level = parseInt(levelRaw, 10);
    } else {
      level = 1;
    }
    const link = String(card.link ?? "").trim();
    spells.push(new Spell(index, title, level, isCurse, link));
  }
  return [true, spells];
}

/** Загружает страницу заклинания и возвращает (успешно, блоки описания). */
export async function fetchSpellDescription(
  link: string,
  timeout = 20,
): Promise<[boolean, Block[]]> {
  if (!link) {
    return [false, []];
  }
  const url = link.startsWith("http") ? link : "https://dnd.su" + link;
  let page: string;
  try {
    page = await download(url, timeout);
  } catch {
    return [false, []];
  }
  const match = articleHtml(page);
  if (!match) {
    return [false, []];
  }
  const blocks = blocksFromHtml(match);
  if (!blocks.length) {
    return [false, []];
  }
  return [true, blocks];
}

/** Загружает характеристики существа из бестиария. */
export async function fetchCreature(
  path: string,
  timeout = 20,
  sites: string[] = CREATURE_SITES,
): Promise<
  [boolean, { name: string; link: string; blocks: Block[] } | null]
> {
  const key = creaturePath(path);
  if (!key) {
    return [false, null];
  }
  for (const site of sites) {
    let page: string;
    try {
      page = await download(site + key, timeout);
    } catch {
      continue;
    }
    const match = articleHtml(page);
    if (!match) continue;
    const blocks = blocksFromCreatureHtml(match);
    if (!blocks.length) continue;
    const name = pageName(page) || key;
    return [true, { name, link: key, blocks }];
  }
  return [false, null];
}
