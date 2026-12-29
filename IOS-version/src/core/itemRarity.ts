/** Варианты редкости для предметов с «Редкость варьируется» (порт item_rarity.py). */

import type { Block } from "./description";

export const VARIES = "Редкость варьируется";

export const ORDER = [
  "Обычный",
  "Необычный",
  "Редкий",
  "Очень редкий",
  "Легендарный",
  "Артефакт",
] as const;

const FORMS = [
  "очень\\s+редк(?:ий|ая|ое|ие|ого|ому|им|ом|ую|ой|их|ими)",
  "необычн(?:ый|ая|ое|ые|ого|ому|ым|ом|ую|ой|ых|ыми)",
  "обычн(?:ый|ая|ое|ые|ого|ому|ым|ом|ую|ой|ых|ыми)",
  "редк(?:ий|ая|ое|ие|ого|ому|им|ом|ую|ой|их|ими)",
  "легендарн(?:ый|ая|ое|ые|ого|ому|ым|ом|ую|ой|ых|ыми)",
  "артефакт(?:ный|ная|ное|ные|ного|ному|ным|ном|ную|ной|ных|ными)?",
].join("|");

const RARITY_TOKEN = new RegExp(`(?<![а-я])(?:${FORMS})(?![а-я])`);
const FULL_RARITY = new RegExp(`^\\s*(?:${FORMS})\\s*[.,;]?\\s*$`);
const PARENTHESES = /\(([^()]{1,160})\)/;

function normalize(value: unknown): string {
  let text = String(value ?? "");
  for (const ch of ["\u00a0", "\u2007", "\u2009", "\u202f"]) {
    text = text.split(ch).join(" ");
  }
  text = text.replace(/[\u00ad\u200b\ufeff]/g, "").replace(/ё/g, "е").replace(/Ё/g, "Е");
  return text.replace(/\s+/g, " ").trim().toLowerCase();
}

function runsText(runs: unknown): string {
  return (Array.isArray(runs) ? runs : [])
    .map((run) => (run && typeof run === "object" ? String((run as { text?: unknown }).text ?? "") : ""))
    .join("");
}

function canonical(value: string): string {
  if (value.startsWith("очень")) return "Очень редкий";
  if (value.startsWith("необыч")) return "Необычный";
  if (value.startsWith("обычн")) return "Обычный";
  if (value.startsWith("легендар")) return "Легендарный";
  if (value.startsWith("редк")) return "Редкий";
  if (value.startsWith("артефакт")) return "Артефакт";
  return "";
}

function addTokens(target: Set<string>, text: unknown): void {
  const value = normalize(text);
  for (const match of value.matchAll(new RegExp(RARITY_TOKEN.source, "g"))) {
    const c = canonical(match[0]);
    if (c) target.add(c);
  }
}

function addExact(target: Set<string>, text: unknown): void {
  const value = normalize(text);
  if (value && FULL_RARITY.test(value)) {
    const c = canonical(value);
    if (c) target.add(c);
  }
}

function addParenthesized(target: Set<string>, text: unknown): void {
  const value = String(text ?? "");
  for (const match of value.matchAll(new RegExp(PARENTHESES.source, "g"))) {
    addExact(target, match[1]);
  }
}

function descriptionVaries(blocks: Block[]): boolean {
  for (const block of blocks ?? []) {
    if (!block || typeof block !== "object") continue;
    if (block.type !== "head") continue;
    const text = normalize(runsText(block.runs));
    if (text.includes("редкость варьируется") || text.includes("качество варьируется")) {
      return true;
    }
  }
  return false;
}

/** Проверяет, что предмет может иметь несколько редкостей. */
export function isVarying(rarities: unknown, blocks?: Block[]): boolean {
  if (blocks) {
    return descriptionVaries(blocks);
  }
  for (const rarity of Array.isArray(rarities) ? rarities : []) {
    const value = normalize(rarity);
    if (value.includes("редкость варьируется") || value.includes("качество варьируется")) {
      return true;
    }
  }
  return false;
}

/** Возвращает доступные редкости из описания предмета. */
export function variants(blocks: Block[]): string[] {
  if (!blocks || !descriptionVaries(blocks)) {
    return [];
  }
  const found = new Set<string>();
  for (const block of blocks) {
    if (!block || typeof block !== "object") continue;
    switch (block.type) {
      case "head":
        addTokens(found, runsText(block.runs));
        break;
      case "table":
        for (const row of block.rows ?? []) {
          if (!Array.isArray(row)) continue;
          for (const cell of row) {
            addExact(found, cell);
          }
        }
        break;
      case "p":
        addParenthesized(found, runsText(block.runs));
        break;
      case "h":
        addParenthesized(found, block.text);
        break;
      case "list":
        for (const item of block.items ?? []) {
          addParenthesized(found, runsText(item));
        }
        break;
    }
  }
  const orderIndex = (value: string): number => {
    const idx = ORDER.indexOf(value as (typeof ORDER)[number]);
    return idx >= 0 ? idx : ORDER.length;
  };
  return Array.from(found).sort((a, b) => {
    const ai = orderIndex(a);
    const bi = orderIndex(b);
    if (ai !== bi) return ai - bi;
    return a < b ? -1 : a > b ? 1 : 0;
  });
}
