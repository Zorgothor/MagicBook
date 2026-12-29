/** Разбор описаний dnd.su в структурированные блоки (порт description.py).
 *
 * Формат блоков общий для всех платформ:
 *   {"type":"head","runs":[...]}                — «8 уровень, преобразование»
 *   {"type":"param","label":[...],"value":[...]} — «Время накладывания: 10 минут»
 *   {"type":"p","runs":[...]}                    — абзац
 *   {"type":"h","text":"..."}                    — подзаголовок
 *   {"type":"list","items":[[...],...]}          — маркированный список
 *   {"type":"table","header":bool,"rows":[[...]]} — таблица
 */

import { isBestiaryFilterHref } from "./links";
import { unescape } from "./html";

export type Run = {
  text: string;
  bold?: boolean;
  italic?: boolean;
  sup?: boolean;
  creature?: string;
  spell?: string;
  item?: string;
  bestiary?: string;
  br?: boolean;
  dice?: Dice;
};

export interface Dice {
  count: number;
  sides: number;
  bonus: number;
  multiplier: number;
}

export type Block =
  | { type: "head"; runs: Run[] }
  | { type: "param"; label: Run[]; value: Run[] }
  | { type: "p"; runs: Run[] }
  | { type: "h"; text: string }
  | { type: "list"; items: Run[][] }
  | { type: "table"; header: boolean; rows: string[][] };

export const BLOCK_HEAD = "head";
export const BLOCK_PARAM = "param";
export const BLOCK_PARAGRAPH = "p";
export const BLOCK_HEADING = "h";
export const BLOCK_LIST = "list";
export const BLOCK_TABLE = "table";

// ---------- Кости ----------

const DICE_CORE =
  "(\\d{0,3})\\s*[кk]\\s*(\\d{1,4})" +
  "(?:\\s*([+\\-−])\\s*(\\d{1,5}))?" +
  "(?:\\s*[×x*]\\s*(\\d{1,5}))?";

const DICE_PATTERN = new RegExp(
  `(?<![\\p{L}\\p{N}_])${DICE_CORE}(?![\\p{L}\\p{N}_])`,
  "giu",
);
const DICE_FULL = new RegExp(`^${DICE_CORE}$`, "iu");

/** Возвращает параметры броска для токена вида 2к6+3 или null. */
export function parseDice(text: unknown): Dice | null {
  const value = String(text ?? "");
  const match = DICE_FULL.exec(value);
  if (!match) {
    return null;
  }
  const count = parseInt(match[1] || "1", 10);
  const sides = parseInt(match[2], 10);
  let bonus = parseInt(match[4] || "0", 10);
  const multiplier = parseInt(match[5] || "1", 10);
  if (match[3] === "-" || match[3] === "−") {
    bonus = -bonus;
  }
  if (count <= 0 || sides <= 0 || count > 1000 || sides > 1000) {
    return null;
  }
  if (multiplier <= 0 || multiplier > 10000) {
    return null;
  }
  return { count, sides, bonus, multiplier };
}

/** Бросает кости и возвращает сумму и признак критического d20. */
export function rollDiceDetails(
  dice: Dice | null | undefined,
  rng: (() => number) | null = null,
): { total: number; critical: boolean } {
  const info = (dice ?? {}) as Partial<Dice>;
  const count = info.count ?? 1;
  const sides = info.sides ?? 1;
  const bonus = info.bonus ?? 0;
  const multiplier = info.multiplier ?? 1;
  const generator = rng ?? Math.random;
  const rolls: number[] = [];
  for (let i = 0; i < count; i++) {
    rolls.push(Math.floor(generator() * sides) + 1);
  }
  const critical = sides === 20 && rolls.includes(20);
  return {
    total: rolls.reduce((a, b) => a + b, 0) * multiplier + bonus,
    critical,
  };
}

/** Честно бросает кости и возвращает итоговую сумму. */
export function rollDice(
  dice: Dice | null | undefined,
  rng: (() => number) | null = null,
): number {
  return rollDiceDetails(dice, rng).total;
}

/** Разбивает текстовые фрагменты на обычный текст и интерактивные кости. */
export function splitDiceRuns(runs: Run[]): Run[] {
  const result: Run[] = [];
  for (const run of runs ?? []) {
    if (!run || typeof run !== "object") {
      continue;
    }
    const text = String(run.text ?? "");
    if (
      !text ||
      run.br ||
      run.creature ||
      run.spell ||
      run.item ||
      run.bestiary
    ) {
      result.push({ ...run });
      continue;
    }
    let position = 0;
    let found = false;
    for (const match of text.matchAll(DICE_PATTERN)) {
      const info = parseDice(match[0]);
      if (info === null) {
        continue;
      }
      found = true;
      if ((match.index ?? 0) > position) {
        const plain: Run = { ...run, text: text.slice(position, match.index) };
        result.push(plain);
      }
      const diceRun: Run = { ...run, text: match[0], dice: info };
      result.push(diceRun);
      position = (match.index ?? 0) + match[0].length;
    }
    if (!found) {
      result.push({ ...run });
    } else if (position < text.length) {
      result.push({ ...run, text: text.slice(position) });
    }
  }
  return result;
}

// ---------- Нормализация путей dnd.su ----------

const CREATURE_PATH = /^\/(?:homebrew\/)?bestiary\/\d[^/?#]*\/?$/i;
const SPELL_PATH = /^\/(?:homebrew\/)?spells\/\d[^/?#]*\/?$/i;
const ITEM_PATH = /^\/(?:homebrew\/)?items\/\d[^/?#]*\/?$/i;
const ABSOLUTE_URL = /^https?:\/\/([^/]+)(\/.*)$/i;

function normalizePath(href: unknown, pattern: RegExp): string {
  let value = unescape(String(href ?? "")).trim();
  if (value.startsWith("//")) {
    value = "http:" + value;
  }
  const match = ABSOLUTE_URL.exec(value);
  if (match) {
    const host = match[1].toLowerCase();
    if (host !== "dnd.su" && !host.endsWith(".dnd.su")) {
      return "";
    }
    value = match[2];
  }
  value = value.split("#", 1)[0];
  if (value.includes("?")) {
    return "";
  }
  if (!pattern.test(value)) {
    return "";
  }
  return value.endsWith("/") ? value : value + "/";
}

export function creaturePath(href: unknown): string {
  return normalizePath(href, CREATURE_PATH);
}

export function spellPath(href: unknown): string {
  return normalizePath(href, SPELL_PATH);
}

export function itemPath(href: unknown): string {
  return normalizePath(href, ITEM_PATH);
}

const ITEM_ID_RE = /\/items\/(\d+)(?:[-/?#]|$)/;
const ITEM_ID_RAW_RE = /^(\d+)(?:[-/?#]|$)/;

/** Устойчивый числовой id магического предмета dnd.su. */
export function itemId(value: unknown): string {
  const text = String(value ?? "").trim();
  if (!text) {
    return "";
  }
  const path = itemPath(text);
  const match = ITEM_ID_RE.exec(path || text);
  if (match) {
    return match[1];
  }
  const raw = ITEM_ID_RAW_RE.exec(text);
  return raw ? raw[1] : "";
}

/** Пути существ из блоков описания: {путь: текст ссылки}. */
export function creatureLinks(blocks: Block[]): Record<string, string> {
  const result: Record<string, string> = {};
  for (const block of blocks ?? []) {
    if (!block || typeof block !== "object") continue;
    let runs: Run[] = [];
    if (block.type === BLOCK_HEAD || block.type === BLOCK_PARAGRAPH) {
      runs = block.runs ?? [];
    } else if (block.type === BLOCK_PARAM) {
      runs = [...(block.label ?? []), ...(block.value ?? [])];
    } else if (block.type === BLOCK_LIST) {
      for (const item of block.items ?? []) {
        runs = runs.concat(item ?? []);
      }
    }
    for (const run of runs) {
      if (!run || typeof run !== "object") continue;
      const path = String(run.creature ?? "").trim();
      if (!path) continue;
      const text = String(run.text ?? "").trim();
      if (!(path in result) || (!result[path] && text)) {
        result[path] = text;
      }
    }
  }
  return result;
}

/** Один абзац из обычного текста (подсказки, ошибки, загрузка). */
export function plainBlocks(text: unknown): Block[] {
  const value = String(text ?? "").trim();
  if (!value) {
    return [];
  }
  return [{ type: BLOCK_PARAGRAPH, runs: [{ text: value }] }];
}

export function runsText(runs: unknown): string {
  if (!Array.isArray(runs)) {
    return "";
  }
  return runs
    .filter((r): r is Run => !!r && typeof r === "object")
    .map((r) => String(r.text ?? ""))
    .join("");
}

/** Максимальное здоровье из карточки существа (поле «Хиты»). */
export function creatureHitPoints(blocks: Block[]): number | null {
  for (const block of blocks ?? []) {
    if (!block || typeof block !== "object" || block.type !== BLOCK_PARAM) {
      continue;
    }
    const label = runsText(block.label).replace(/:$/, "").trim().toLowerCase();
    if (label !== "хиты" && label !== "hit points" && label !== "hp") {
      continue;
    }
    const value = runsText(block.value);
    const match = /\d+/.exec(value);
    if (match) {
      return parseInt(match[0], 10);
    }
  }
  return null;
}

/** Плоское текстовое представление блоков (для тестов и отладки). */
export function blocksToText(blocks: Block[]): string {
  const lines: string[] = [];
  for (const block of blocks ?? []) {
    if (!block || typeof block !== "object") continue;
    switch (block.type) {
      case BLOCK_HEAD:
        lines.push(runsText(block.runs));
        break;
      case BLOCK_PARAM:
        lines.push((runsText(block.label) + " " + runsText(block.value)).trim());
        break;
      case BLOCK_PARAGRAPH:
        lines.push(runsText(block.runs));
        break;
      case BLOCK_HEADING:
        lines.push("\n" + String(block.text ?? ""));
        break;
      case BLOCK_LIST:
        for (const item of block.items ?? []) {
          lines.push("• " + runsText(item));
        }
        break;
      case BLOCK_TABLE:
        for (const row of block.rows ?? []) {
          lines.push(row.join(" | "));
        }
        break;
    }
  }
  return lines.filter((l) => l != null).join("\n");
}

// ---------- Нормализация runs ----------

function flags(run: Run): string {
  return [
    run.bold ? "1" : "0",
    run.italic ? "1" : "0",
    run.sup ? "1" : "0",
    String(run.creature ?? ""),
    String(run.spell ?? ""),
    String(run.item ?? ""),
    String(run.bestiary ?? ""),
  ].join("\u0001");
}

function cleanRuns(raw: Run[]): Run[] {
  const items: Run[] = [];
  for (const run of raw ?? []) {
    if (!run || typeof run !== "object") continue;
    if (run.br) {
      if (items.length && items[items.length - 1].text.endsWith("\n")) {
        continue;
      }
      items.push({ text: "\n" });
      continue;
    }
    let text = String(run.text ?? "").replace(/\u00a0/g, " ");
    text = text.replace(/\s+/g, " ");
    if (!text) continue;
    const item: Run = { text };
    if (run.bold) item.bold = true;
    if (run.italic) item.italic = true;
    if (run.sup) item.sup = true;
    const creature = String(run.creature ?? "").trim();
    if (creature) item.creature = creature;
    const spell = String(run.spell ?? "").trim();
    if (spell) item.spell = spell;
    const itemLink = String(run.item ?? "").trim();
    if (itemLink) item.item = itemLink;
    const bestiary = String(run.bestiary ?? "").trim();
    if (bestiary) item.bestiary = bestiary;
    items.push(item);
  }

  const merged: Run[] = [];
  for (const item of items) {
    if (merged.length && flags(merged[merged.length - 1]) === flags(item)) {
      merged[merged.length - 1].text += item.text;
    } else {
      merged.push({ ...item });
    }
  }

  for (const item of merged) {
    item.text = item.text.replace(/[ \t]{2,}/g, " ");
    item.text = item.text.replace(/ *\n */g, "\n");
  }

  while (merged.length && !merged[0].text.replace(/[ \n]/g, "")) {
    merged.shift();
  }
  while (merged.length && !merged[merged.length - 1].text.replace(/[ \n]/g, "")) {
    merged.pop();
  }
  if (merged.length) {
    merged[0].text = merged[0].text.replace(/^[ \n]+/, "");
    merged[merged.length - 1].text = merged[merged.length - 1].text.replace(
      /[ \n]+$/,
      "",
    );
  }

  const result: Run[] = [];
  for (const item of merged) {
    if (result.length && item.text) {
      const previous = result[result.length - 1];
      while (
        item.text &&
        previous.text &&
        (previous.text[previous.text.length - 1] === " " ||
          previous.text[previous.text.length - 1] === "\n") &&
        item.text[0] === " "
      ) {
        item.text = item.text.slice(1);
      }
      if (!item.text) continue;
    }
    if (item.text) {
      result.push(item);
    }
  }
  return result;
}

// ---------- Санитизация ----------

function sanitizeRuns(raw: unknown): Run[] {
  const result: Run[] = [];
  if (!Array.isArray(raw)) return result;
  for (const run of raw) {
    if (!run || typeof run !== "object") continue;
    const text = String((run as Run).text ?? "");
    if (!text) continue;
    const item: Run = { text };
    for (const key of ["bold", "italic", "sup"] as const) {
      if ((run as Run)[key]) item[key] = true;
    }
    const creature = creaturePath((run as Run).creature);
    if (creature) item.creature = creature;
    const spell = spellPath((run as Run).spell);
    if (spell) item.spell = spell;
    const itemRef = itemPath((run as Run).item);
    if (itemRef) item.item = itemRef;
    const bestiary = String((run as Run).bestiary ?? "").trim();
    if (bestiary && isBestiaryFilterHref(bestiary)) {
      item.bestiary = bestiary;
    }
    result.push(item);
  }
  return result;
}

/** Приводит сохранённые блоки к безопасному виду. */
export function sanitizeBlocks(raw: unknown): Block[] {
  if (!Array.isArray(raw)) return [];
  const result: Block[] = [];
  for (const block of raw) {
    if (!block || typeof block !== "object") continue;
    const kind = (block as { type?: string }).type;
    if (kind === BLOCK_HEAD || kind === BLOCK_PARAGRAPH) {
      const runs = sanitizeRuns((block as { runs?: unknown }).runs);
      if (runs.length) result.push({ type: kind, runs });
    } else if (kind === BLOCK_PARAM) {
      const label = sanitizeRuns((block as { label?: unknown }).label);
      const value = sanitizeRuns((block as { value?: unknown }).value);
      if (label.length || value.length) {
        result.push({ type: BLOCK_PARAM, label, value });
      }
    } else if (kind === BLOCK_HEADING) {
      const text = String((block as { text?: unknown }).text ?? "").trim();
      if (text) result.push({ type: BLOCK_HEADING, text });
    } else if (kind === BLOCK_LIST) {
      const items: Run[][] = [];
      for (const item of (block as { items?: unknown[] }).items ?? []) {
        const runs = sanitizeRuns(item);
        if (runs.length) items.push(runs);
      }
      if (items.length) result.push({ type: BLOCK_LIST, items });
    } else if (kind === BLOCK_TABLE) {
      const rows: string[][] = [];
      for (const row of (block as { rows?: unknown[] }).rows ?? []) {
        if (Array.isArray(row)) {
          const cells = row.map((c) => String(c));
          if (cells.some(Boolean)) rows.push(cells);
        }
      }
      if (rows.length) {
        result.push({
          type: BLOCK_TABLE,
          header: Boolean((block as { header?: unknown }).header),
          rows,
        });
      }
    }
  }
  return result;
}

function blocksFromText(text: unknown): Block[] {
  const value = String(text ?? "").trim();
  if (!value) return [];
  const blocks: Block[] = [];
  let first = true;
  for (const paragraph of value.split(/\n\s*\n/)) {
    const lines = paragraph
      .split(/\n/)
      .map((l) => l.trim())
      .filter(Boolean);
    if (!lines.length) continue;
    if (first) {
      first = false;
      if (/^(Заговор|\d+\s*уровень)/.test(lines[0])) {
        blocks.push({ type: BLOCK_HEAD, runs: [{ text: lines[0] }] });
        lines.shift();
      }
    }
    for (const line of lines) {
      const match = /^([^:]{2,48}):\s*(.+)$/.exec(line);
      if (match) {
        blocks.push({
          type: BLOCK_PARAM,
          label: [{ text: match[1] + ":" }],
          value: [{ text: match[2] }],
        });
      } else {
        blocks.push({ type: BLOCK_PARAGRAPH, runs: [{ text: line }] });
      }
    }
  }
  return blocks;
}

/** Читает описание из сохранения: объект, список или старый текст. */
export function blocksFromStored(value: unknown): Block[] {
  if (typeof value === "string") return blocksFromText(value);
  if (Array.isArray(value)) return sanitizeBlocks(value);
  if (value && typeof value === "object") {
    return sanitizeBlocks((value as { blocks?: unknown }).blocks);
  }
  return [];
}

/** Значение для JSON-сохранения. */
export function storedValue(blocks: Block[]): { blocks: Block[] } {
  return { blocks: sanitizeBlocks(blocks) };
}

// ---------- HTML-парсер ----------

const VOID_ELEMENTS = new Set([
  "area",
  "base",
  "br",
  "col",
  "embed",
  "hr",
  "img",
  "input",
  "link",
  "meta",
  "param",
  "source",
  "track",
  "wbr",
]);

interface StatFrame {
  parts: Run[][];
}

class DescriptionParser {
  blocks: Block[] = [];
  private bold = 0;
  private italic = 0;
  private sup = 0;
  private desc = false;
  private descDepth: number | null = null;
  private depth = 0;

  private creatureMode: boolean;
  private creatureLink: string | null = null;
  private spellLink: string | null = null;
  private itemLink: string | null = null;
  private bestiaryLink: string | null = null;
  private skipSpan = 0;
  private subsection = false;
  private abilities: [string, string][] | null = null;
  private stat: StatFrame | null = null;
  private statDepth = 0;

  private headBuf: Run[] | null = null;
  private param: { label: Run[]; value: Run[] } | null = null;
  private paramValueStarted = false;
  private textRuns: Run[] | null = null;
  private headingRuns: Run[] | null = null;
  private table: { header: boolean; rows: string[][] } | null = null;
  private row: string[] | null = null;
  private rowHeader = false;
  private cell: string[] | null = null;
  private listBlock: { items: Run[][] } | null = null;
  private listItem: Run[] | null = null;
  private listDepth = 0;

  constructor(creature = false) {
    this.creatureMode = creature;
  }

  private appendText(target: Run[], data: unknown): void {
    let text = String(data ?? "")
      .replace(/\u00a0/g, " ")
      .replace(/[\u00ad\u200b\ufeff]/g, "");
    text = text.replace(/\s+/g, " ");
    if (!text) return;
    const run: Run = { text };
    if (this.bold) run.bold = true;
    if (this.italic) run.italic = true;
    if (this.sup) run.sup = true;
    if (this.creatureLink) run.creature = this.creatureLink;
    if (this.spellLink) run.spell = this.spellLink;
    if (this.itemLink) run.item = this.itemLink;
    if (this.bestiaryLink) run.bestiary = this.bestiaryLink;
    target.push(run);
  }

  private appendBr(): void {
    const marker: Run = { text: "", br: true };
    if (this.cell !== null) {
      this.cell.push(" ");
    } else if (this.stat !== null && this.stat.parts.length) {
      this.stat.parts[this.stat.parts.length - 1].push({ text: " " });
    } else if (this.headingRuns !== null) {
      this.headingRuns.push(marker);
    } else if (this.headBuf !== null) {
      this.headBuf.push(marker);
    } else if (this.param !== null) {
      const target = this.paramValueStarted
        ? this.param.value
        : this.param.label;
      target.push(marker);
    } else if (this.listItem !== null) {
      this.listItem.push(marker);
    } else if (this.textRuns !== null) {
      this.textRuns.push(marker);
    } else if (this.desc || this.subsection) {
      this.textRuns = [marker];
    }
  }

  private flushText(): void {
    if (this.textRuns !== null) {
      const runs = cleanRuns(this.textRuns);
      if (runs.length) {
        this.blocks.push({ type: BLOCK_PARAGRAPH, runs });
      }
      this.textRuns = null;
    }
  }

  private flushStat(): void {
    if (this.stat === null) return;
    const parts = (this.stat.parts ?? []).map((part) =>
      cleanRuns(part)
        .map((r) => r.text)
        .join("")
        .trim(),
    );
    if (parts.length && parts[0] && this.abilities !== null) {
      const value = parts.length > 1 ? parts[1] : "";
      this.abilities.push([parts[0], value]);
    }
    this.stat = null;
    this.statDepth = 0;
  }

  private flushAbilities(): void {
    const rows: string[][] = [];
    if (this.abilities) {
      rows.push(this.abilities.map(([label]) => label));
      rows.push(this.abilities.map(([, value]) => value));
    }
    if (rows.length && rows.some((row) => row.some((cell) => cell))) {
      this.blocks.push({ type: BLOCK_TABLE, header: true, rows });
    }
    this.abilities = null;
  }

  private handleStartTag(tag: string, el: Element): void {
    const classes = (el.getAttribute("class") || "").split(/\s+/);
    this.depth += 1;

    if (tag === "strong" || tag === "b") {
      this.bold += 1;
    } else if (tag === "em" || tag === "i") {
      this.italic += 1;
    } else if (tag === "sup") {
      this.sup += 1;
    }

    if (tag === "span") {
      if (classes.includes("no-decor")) {
        this.skipSpan = this.depth;
      }
      return;
    }

    if (tag === "a") {
      const href = el.getAttribute("href");
      if (this.creatureLink === null) {
        const path = creaturePath(href);
        if (path) {
          this.creatureLink = path;
        } else {
          const spell = spellPath(href);
          if (spell) {
            this.spellLink = spell;
          } else {
            const item = itemPath(href);
            if (item) {
              this.itemLink = item;
            } else if (
              this.bestiaryLink === null &&
              isBestiaryFilterHref(href)
            ) {
              this.bestiaryLink = String(href).trim();
            }
          }
        }
      }
      return;
    }

    if (tag === "br") {
      this.appendBr();
      return;
    }

    if (tag === "li") {
      if (this.creatureMode) {
        if (classes.includes("size-type-alignment")) {
          this.headBuf = [];
        } else if (classes.includes("abilities")) {
          this.abilities = [];
        } else if (classes.includes("subsection")) {
          this.subsection = true;
          this.desc = true;
          this.descDepth = this.depth;
        } else {
          this.param = { label: [], value: [] };
          this.paramValueStarted = false;
        }
        return;
      }
      if (!this.desc) {
        if (classes.includes("size-type-alignment")) {
          this.headBuf = [];
        } else if (classes.includes("subsection")) {
          // пропускаем
        } else {
          this.param = { label: [], value: [] };
          this.paramValueStarted = false;
        }
      } else if (this.listBlock !== null) {
        this.listItem = [];
      }
      return;
    }

    if (tag === "div") {
      if (this.creatureMode) {
        if (classes.includes("stat") && this.abilities !== null) {
          this.stat = { parts: [] };
          this.statDepth = this.depth;
          return;
        }
        if (this.stat !== null) {
          this.stat.parts.push([]);
          return;
        }
        if (this.subsection) {
          if (this.textRuns === null) {
            this.textRuns = [];
          }
          return;
        }
      }
      if ((el.getAttribute("itemprop") || "") === "description") {
        this.desc = true;
        this.descDepth = this.depth;
      }
      return;
    }

    if (!this.desc) {
      return;
    }

    if (tag === "blockquote") {
      this.flushText();
      this.textRuns = [];
    } else if (tag === "p") {
      this.flushText();
      this.textRuns = [];
    } else if (/^h[1-6]$/.test(tag)) {
      this.flushText();
      this.headingRuns = [];
    } else if (tag === "table") {
      this.flushText();
      this.table = { header: false, rows: [] };
    } else if (tag === "ul" || tag === "ol") {
      this.flushText();
      if (this.listBlock === null) {
        this.listBlock = { items: [] };
        this.listDepth = 1;
      } else {
        this.listDepth += 1;
      }
    } else if (tag === "tr" && this.table !== null) {
      this.row = [];
      this.rowHeader = classes.includes("table_header");
    } else if (
      (tag === "td" || tag === "th") &&
      this.row !== null
    ) {
      this.cell = [];
      if (tag === "th") {
        this.rowHeader = true;
      }
    }
  }

  private handleEndTag(tag: string): void {
    this.depth = Math.max(0, this.depth - 1);

    if (tag === "strong" || tag === "b") {
      this.bold = Math.max(0, this.bold - 1);
      if (this.param !== null) {
        this.paramValueStarted = true;
      }
    } else if (tag === "em" || tag === "i") {
      this.italic = Math.max(0, this.italic - 1);
    } else if (tag === "sup") {
      this.sup = Math.max(0, this.sup - 1);
    } else if (tag === "span") {
      if (this.skipSpan && this.depth < this.skipSpan) {
        this.skipSpan = 0;
      }
    } else if (tag === "a") {
      this.creatureLink = null;
      this.spellLink = null;
      this.itemLink = null;
      this.bestiaryLink = null;
    } else if (tag === "br") {
      return;
    }

    if (tag === "li") {
      if (this.creatureMode) {
        if (this.headBuf !== null) {
          const runs = cleanRuns(this.headBuf);
          if (runs.length) {
            this.blocks.push({ type: BLOCK_HEAD, runs });
          }
          this.headBuf = null;
        } else if (this.abilities !== null) {
          this.flushAbilities();
        } else if (this.param !== null) {
          const label = cleanRuns(this.param.label);
          const value = cleanRuns(this.param.value);
          if (label.length) {
            this.blocks.push({ type: BLOCK_PARAM, label, value });
          } else if (value.length) {
            this.blocks.push({ type: BLOCK_PARAGRAPH, runs: value });
          }
          this.param = null;
          this.paramValueStarted = false;
        } else if (this.subsection) {
          this.flushText();
          this.subsection = false;
          this.desc = false;
          this.descDepth = null;
        }
        return;
      }
      if (this.headBuf !== null) {
        const runs = cleanRuns(this.headBuf);
        if (runs.length) {
          this.blocks.push({ type: BLOCK_HEAD, runs });
        }
        this.headBuf = null;
      } else if (this.param !== null) {
        const label = cleanRuns(this.param.label);
        const value = cleanRuns(this.param.value);
        if (label.length) {
          this.blocks.push({ type: BLOCK_PARAM, label, value });
        } else if (value.length) {
          this.blocks.push({ type: BLOCK_PARAGRAPH, runs: value });
        }
        this.param = null;
        this.paramValueStarted = false;
      } else if (this.listItem !== null) {
        const runs = cleanRuns(this.listItem);
        if (runs.length && this.listBlock !== null) {
          this.listBlock.items.push(runs);
        }
        this.listItem = null;
      }
      this.flushText();
      return;
    }

    if (tag === "blockquote") {
      this.flushText();
    } else if (tag === "p" && this.textRuns !== null) {
      this.flushText();
    } else if (/^h[1-6]$/.test(tag) && this.headingRuns !== null) {
      const runs = cleanRuns(this.headingRuns);
      const text = runs.map((r) => r.text).join("").trim();
      if (text) {
        this.blocks.push({ type: BLOCK_HEADING, text });
      }
      this.headingRuns = null;
    } else if (
      (tag === "td" || tag === "th") &&
      this.cell !== null &&
      this.row !== null
    ) {
      let text = this.cell.join("");
      text = text
        .replace(/\u00a0/g, " ")
        .replace(/[\u00ad\u200b\ufeff]/g, "");
      text = text.replace(/\s+/g, " ").trim();
      this.row.push(text);
      if (this.rowHeader) {
        if (this.table) this.table.header = true;
      }
      this.cell = null;
    } else if (tag === "tr" && this.row !== null) {
      if (this.row.some((cell) => cell) && this.table) {
        this.table.rows.push(this.row);
      }
      this.row = null;
    } else if (tag === "table" && this.table !== null) {
      if (this.table.rows.length) {
        this.blocks.push({
          type: BLOCK_TABLE,
          header: Boolean(this.table.header),
          rows: this.table.rows,
        });
      }
      this.table = null;
    } else if (
      (tag === "ul" || tag === "ol") &&
      this.listBlock !== null
    ) {
      this.listDepth -= 1;
      if (this.listDepth <= 0) {
        if (this.listBlock.items.length) {
          this.blocks.push({ type: BLOCK_LIST, items: this.listBlock.items });
        }
        this.listBlock = null;
        this.listDepth = 0;
      }
    } else if (tag === "div") {
      if (this.creatureMode) {
        if (this.stat !== null) {
          if (this.depth < this.statDepth) {
            this.flushStat();
          }
          return;
        }
        if (this.subsection) {
          this.flushText();
          return;
        }
      }
      if (this.desc && this.descDepth !== null && this.depth < this.descDepth) {
        this.flushText();
        this.desc = false;
        this.descDepth = null;
      }
    }
  }

  private handleData(data: string): void {
    if (!data || this.skipSpan) return;
    if (this.cell !== null) {
      this.cell.push(data);
    } else if (this.stat !== null && this.stat.parts.length) {
      this.appendText(this.stat.parts[this.stat.parts.length - 1], data);
    } else if (this.headingRuns !== null) {
      this.appendText(this.headingRuns, data);
    } else if (this.headBuf !== null) {
      this.appendText(this.headBuf, data);
    } else if (this.param !== null) {
      const target = this.paramValueStarted
        ? this.param.value
        : this.param.label;
      this.appendText(target, data);
    } else if (this.listItem !== null) {
      this.appendText(this.listItem, data);
    } else if (this.textRuns !== null) {
      this.appendText(this.textRuns, data);
    } else if (this.desc || this.subsection) {
      this.textRuns = [];
      this.appendText(this.textRuns, data);
    }
  }

  feed(root: Node): void {
    this.walk(root);
    this.flushText();
  }

  private walk(node: Node): void {
    if (node.nodeType === Node.TEXT_NODE) {
      this.handleData(node.nodeValue ?? "");
      return;
    }
    if (node.nodeType === Node.ELEMENT_NODE) {
      const el = node as Element;
      const tag = el.tagName.toLowerCase();
      this.handleStartTag(tag, el);
      for (const child of Array.from(el.childNodes)) {
        this.walk(child);
      }
      if (!VOID_ELEMENTS.has(tag)) {
        this.handleEndTag(tag);
      }
    }
  }
}

function parseHtml(html: string): Document {
  return new DOMParser().parseFromString(html, "text/html");
}

/** Разбирает HTML-блок описания в список блоков. */
export function blocksFromHtml(fragment: string): Block[] {
  if (!fragment) return [];
  const parser = new DescriptionParser(false);
  const doc = parseHtml(fragment);
  parser.feed(doc.body);
  return parser.blocks;
}

/** Разбирает HTML-блок страницы существа в список блоков. */
export function blocksFromCreatureHtml(fragment: string): Block[] {
  if (!fragment) return [];
  const parser = new DescriptionParser(true);
  const doc = parseHtml(fragment);
  parser.feed(doc.body);
  return parser.blocks;
}
