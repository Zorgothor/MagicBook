/** Определение зарядов магического предмета по описанию (порт item_charges.py). */

import type { Block } from "./description";

export const MAX_CHARGES = 99;

const CHARGE = "заряд(?:ов|ами|ах|ам|ом|ы|у|е|а)?";
const CHARGE_B = `(?<![а-яёa-z])${CHARGE}(?![а-яёa-z])`;
const NUMBER = "(\\d{1,3})";
const QUALIFIERS =
  "(?:\\s+(?:в\\s+себе|собой|свои|свой|своих|собственные|собственных|" +
  "внутренние|внутренних|магические|магических|особые|особых|запас|" +
  "запасом|несколько|много|мало)){0,3}";
const MODIFIERS =
  "(?:\\s*(?:до|около|всего|ровно|целых|не\\s+более|максимум|" +
  "максимально|на|из))?";
const ADJECTIVE = "(?:\\s+[а-яёa-z-]+)?";
const VERBS =
  "(?:имеет|имеются|имеется|содержит|содержатся|содержится|вмещает|" +
  "хранит|обладает|располагает|насчитывает|включает|нес[её]т|носит|" +
  "предоставляет)";
const SUBJECT_WORDS =
  "(?!(?:есть|имеется|имеются|находится|находятся|содержится|" +
  "содержатся|хранится|хранятся|имеет|содержит|обладает|" +
  "располагает|вмещает)(?![а-яёa-z]))[а-яёa-z-]+";
const SUBJECT = `${SUBJECT_WORDS}(?:\\s+${SUBJECT_WORDS}){0,2}`;
const PRESENCE_VERB =
  "(?:есть|имеется|имеются|находится|находятся|содержится|содержатся|" +
  "хранится|хранятся)";

interface NumberPattern {
  explicit: boolean;
  regex: RegExp;
}

const NUMBER_PATTERNS: NumberPattern[] = [
  {
    explicit: false,
    regex: new RegExp(
      `(?<![а-яёa-z])${VERBS}(?![а-яёa-z])${QUALIFIERS}${MODIFIERS}` +
        `\\s+${NUMBER}${ADJECTIVE}\\s+${CHARGE_B}`,
      "i",
    ),
  },
  {
    explicit: false,
    regex: new RegExp(
      `(?<![а-яёa-z])у\\s+${SUBJECT}\\s+(?:${PRESENCE_VERB}\\s+)?` +
        `${MODIFIERS}\\s*${NUMBER}${ADJECTIVE}\\s+${CHARGE_B}`,
      "i",
    ),
  },
  {
    explicit: false,
    regex: new RegExp(
      `(?<![а-яёa-z])(?:в|внутри)\\s+${SUBJECT}\\s+` +
        `(?:${PRESENCE_VERB}\\s+)?${MODIFIERS}\\s*` +
        `${NUMBER}${ADJECTIVE}\\s+${CHARGE_B}`,
      "i",
    ),
  },
  {
    explicit: false,
    regex: new RegExp(
      `(?<![а-яёa-z])(?:с|со)\\s+${MODIFIERS}\\s*` +
        `${NUMBER}${ADJECTIVE}\\s+${CHARGE_B}`,
      "i",
    ),
  },
  {
    explicit: true,
    regex: new RegExp(
      "(?:максимальное\\s+количество|максимальное\\s+число|максимум|" +
        "количество|число|емкость|ёмкость|запас)\\s+" +
        "(?:зарядов\\s*)?[:\\-—–|=]\\s*" +
        `${NUMBER}(?:\\s*${CHARGE_B})?`,
      "i",
    ),
  },
  {
    explicit: true,
    regex: new RegExp(
      "(?:максимальное\\s+количество|максимальное\\s+число|максимум|" +
        "количество|число)\\s+зарядов\\s+" +
        `${NUMBER}(?![0-9])`,
      "i",
    ),
  },
  {
    explicit: true,
    regex: new RegExp(
      "(?:^|[:;,(])\\s*(?:зарядов|заряды|заряд)\\s*[:\\-—–|=]\\s*" +
        `${NUMBER}(?![0-9])`,
      "i",
    ),
  },
  {
    explicit: true,
    regex: new RegExp(
      "(?<![а-яёa-z])(?:зарядов|заряды|заряд)\\s+(?:у|в|на)\\s+" +
        "[^.,;!?:]{0,25}?\\s*[:\\-—–|=]\\s*" +
        `${NUMBER}(?![0-9])`,
      "i",
    ),
  },
  {
    explicit: true,
    regex: new RegExp(
      "(?:запас(?:ом)?\\s+(?:из\\s+)?|рассчитан[аоы]?\\s+на\\s+|" +
        "емкост[ьи]\\s+в\\s+|вмещает\\s+)" +
        `${NUMBER}${ADJECTIVE}\\s+${CHARGE_B}`,
      "i",
    ),
  },
  {
    explicit: false,
    regex: new RegExp(
      "(?:^|[:;,(])\\s*(?:до\\s+|всего\\s+|максимум\\s+)?" +
        `${NUMBER}${ADJECTIVE}\\s+${CHARGE_B}`,
      "i",
    ),
  },
];

const PRESENCE_PATTERNS: RegExp[] = [
  new RegExp(`(?<![а-яёa-z])${VERBS}(?![а-яёa-z])${QUALIFIERS}\\s+${CHARGE_B}`, "i"),
  new RegExp(
    `(?<![а-яёa-z])у\\s+${SUBJECT}\\s+(?:${PRESENCE_VERB}\\s+)?` +
      `${QUALIFIERS}\\s*${CHARGE_B}`,
    "i",
  ),
  new RegExp(
    `(?<![а-яёa-z])(?:в|внутри)\\s+${SUBJECT}\\s+` +
      `(?:${PRESENCE_VERB}\\s+)?${QUALIFIERS}\\s*${CHARGE_B}`,
    "i",
  ),
  new RegExp(`(?<![а-яёa-z])(?:с|со)\\s+${QUALIFIERS}\\s*${CHARGE_B}`, "i"),
  new RegExp(
    `${CHARGE_B}\\s+(?:не\\s+)?(?:восстанавливаются|расходуются|` +
      "тратятся|используются|можно\\s+восстановить)(?![а-яёa-z])",
    "i",
  ),
];

const NEGATIVE_PATTERNS: RegExp[] = [
  new RegExp(
    "(?<![а-яёa-z])(?:нет|без|лиш[её]н[а-яё]*)(?:\\s+[^.,;!?:]{0,35})?" +
      `\\s*${CHARGE_B}`,
    "i",
  ),
  new RegExp(
    "(?<![а-яёa-z])не\\s+(?:имеет|имеют|имеется|имеются|содержит|" +
      "содержат|содержится|содержатся|обладает|обладают|располагает|" +
      "располагают|вмещает|вмещают|хранит|хранят|требует|требуют|" +
      "требуется|требуются|использует|используют|расходует|расходуют|" +
      "восстанавливает|восстанавливают|нес[её]т|несут|носит|носят|" +
      "заряжается|заряжаются)(?:\\s+[^.,;!?:]{0,35})?\\s*" +
      `${CHARGE_B}`,
    "i",
  ),
  new RegExp(
    `${CHARGE_B}(?:\\s+[^.,;!?:]{0,25})?\\s+не\\s+` +
      "(?:требуются|требуется|нужны|нужен)",
    "i",
  ),
];

const SENTENCE_SPLIT = /[.!?;]+|\n+/;

function blocksText(blocks: Block[]): string {
  const lines: string[] = [];
  for (const block of blocks ?? []) {
    if (!block || typeof block !== "object") continue;
    const kind = block.type;
    if (kind === "head" || kind === "p") {
      lines.push(
        (block.runs ?? [])
          .filter((r) => !!r && typeof r === "object")
          .map((r) => String(r.text ?? ""))
          .join(""),
      );
    } else if (kind === "param") {
      const label = (block.label ?? [])
        .filter((r) => !!r && typeof r === "object")
        .map((r) => String(r.text ?? ""))
        .join("");
      const value = (block.value ?? [])
        .filter((r) => !!r && typeof r === "object")
        .map((r) => String(r.text ?? ""))
        .join("");
      lines.push((label + " " + value).trim());
    } else if (kind === "h") {
      lines.push(String(block.text ?? ""));
    } else if (kind === "list") {
      for (const item of block.items ?? []) {
        lines.push(
          (item ?? [])
            .filter((r) => !!r && typeof r === "object")
            .map((r) => String(r.text ?? ""))
            .join(""),
        );
      }
    } else if (kind === "table") {
      for (const row of block.rows ?? []) {
        lines.push(row.map((c) => String(c)).join(" | "));
      }
    }
  }
  return lines.filter(Boolean).join("\n");
}

/** Возвращает (есть_заряды, максимум), максимум 0 — неизвестен. */
export function parseChargeText(text: unknown): [boolean, number] {
  const value = String(text ?? "");
  if (!value.trim()) {
    return [false, 0];
  }
  let detected = false;
  let generalMax = 0;
  let explicitMax = 0;
  for (const rawSentence of value.split(SENTENCE_SPLIT)) {
    const sentence = rawSentence.trim();
    if (!sentence) continue;
    if (NEGATIVE_PATTERNS.some((p) => p.test(sentence))) {
      continue;
    }
    let sentenceFound = false;
    for (const { explicit, regex } of NUMBER_PATTERNS) {
      for (const match of sentence.matchAll(new RegExp(regex.source, "gi"))) {
        const number = safeInt(match[1], 0);
        if (number <= 0 || number > MAX_CHARGES) continue;
        if (!sentenceFound) {
          sentenceFound = true;
          detected = true;
        }
        if (explicit && !explicitMax) {
          explicitMax = number;
        } else if (!explicit && !generalMax) {
          generalMax = number;
        }
      }
    }
    if (PRESENCE_PATTERNS.some((p) => p.test(sentence))) {
      detected = true;
    }
  }
  const maximum = explicitMax || generalMax;
  if (!detected && maximum) {
    detected = true;
  }
  return [detected, maximum];
}

/** Определяет заряды по блокам описания магического предмета. */
export function parseChargeBlocks(blocks: Block[]): [boolean, number] {
  return parseChargeText(blocksText(blocks));
}

function safeInt(value: unknown, defaultValue = 0): number {
  const n = parseInt(String(value), 10);
  return Number.isNaN(n) ? defaultValue : n;
}

/** Верхняя граница текущего значения: максимум или 99. */
export function chargesLimit(maximum = 0): number {
  const known = safeInt(maximum, 0);
  if (known > 0) {
    return Math.min(known, MAX_CHARGES);
  }
  return MAX_CHARGES;
}

/** Максимум из поля ввода: 0/пусто — неизвестен, null — ошибка. */
export function parseMaxValue(value: unknown): number | null {
  const text = String(value ?? "").trim();
  if (!text) return 0;
  if (!/^\d+$/.test(text)) return null;
  const number = parseInt(text, 10);
  if (number === 0) return 0;
  if (number >= 1 && number <= MAX_CHARGES) return number;
  return null;
}

/** Текущее значение из поля ввода (0–99/максимум) или null. */
export function parseCurrentValue(
  value: unknown,
  maximum = 0,
): number | null {
  const text = String(value ?? "").trim();
  if (!text || !/^\d+$/.test(text)) return null;
  const number = parseInt(text, 10);
  if (number >= 0 && number <= chargesLimit(maximum)) return number;
  return null;
}

/** Приводит количество зарядов к допустимому диапазону 0–99/максимум. */
export function clampCharges(value: unknown, maximum = 0): number {
  const number = safeInt(value, 0);
  return Math.max(0, Math.min(number, chargesLimit(maximum)));
}

/** Текст счётчика: «3/7» при известном максимуме, иначе «3». */
export function chargesDisplay(current: unknown, maximum = 0): string {
  const value = clampCharges(current, maximum);
  if (safeInt(maximum, 0) > 0) {
    return `${value}/${chargesLimit(maximum)}`;
  }
  return String(value);
}
