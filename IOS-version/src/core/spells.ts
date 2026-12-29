/** Модель заклинаний и фильтры (порт spells.py). */

export const ALL_FILTER = "Все";
export const CURSE_FILTER = "Заговоры";

export class Spell {
  spellId: number | string;
  name: string;
  level: number;
  isCurse: boolean;
  link: string;

  constructor(
    spellId: number | string,
    name: string,
    level: number,
    isCurse = false,
    link = "",
  ) {
    this.spellId = spellId;
    this.name = name ?? "";
    this.level = level;
    this.isCurse = isCurse;
    this.link = link ?? "";
  }

  get section(): string {
    if (this.isCurse) {
      return CURSE_FILTER;
    }
    return `${this.level} уровень`;
  }

  get displayText(): string {
    if (this.isCurse) {
      return `${this.name} · заговор`;
    }
    return `${this.name} · ${this.level} уровень`;
  }

  /** Ключ заклинания в общем хранилище: ссылка, иначе название. */
  key(): string {
    const link = this.link.trim();
    if (link) {
      return link;
    }
    return this.name.trim().toLowerCase();
  }

  /** Все возможные ключи описания (ссылка и название). */
  descriptionKeys(): string[] {
    const keys: string[] = [];
    const link = this.link.trim();
    if (link) {
      keys.push(link);
    }
    const name = this.name.trim().toLowerCase();
    if (name && !keys.includes(name)) {
      keys.push(name);
    }
    return keys;
  }
}

export function levelSections(): string[] {
  const result: string[] = [];
  for (let i = 1; i <= 9; i++) {
    result.push(`${i} уровень`);
  }
  return result;
}

export function allSections(): string[] {
  return [CURSE_FILTER, ...levelSections()];
}

export function getSectionSortKey(section: string): [number, number] {
  if (section === CURSE_FILTER) {
    return [0, 0];
  }
  return [1, parseInt(section.split(" ")[0], 10) || 0];
}

export function sortedSections(sections: Iterable<string>): string[] {
  return Array.from(new Set(sections)).sort((a, b) => {
    const [aa, ab] = getSectionSortKey(a);
    const [ba, bb] = getSectionSortKey(b);
    if (aa !== ba) {
      return aa - ba;
    }
    return ab - bb;
  });
}

/** Поиск по всем словам названия (регистр и порядок слов не важны). */
export function searchSpells<T extends { name: string }>(
  spells: T[],
  query: unknown,
): T[] {
  const tokens = String(query ?? "")
    .toLowerCase()
    .split(/\s+/)
    .filter(Boolean)
    .map((t) => t.replace(/ё/g, "е"));
  if (tokens.length === 0) {
    return [];
  }
  const found = spells.filter((spell) => {
    const name = (spell.name ?? "").toLowerCase().replace(/ё/g, "е");
    return tokens.every((t) => name.includes(t));
  });
  return found.sort((a, b) =>
    String(a.name).toLowerCase().localeCompare(String(b.name).toLowerCase()),
  );
}

/** Фильтрует список заклинаний по выбранным разделам. */
export function filterSpells<T extends { section: string }>(
  spells: T[],
  selected: Iterable<string>,
): T[] {
  const set = new Set(selected);
  if (set.size === 0) {
    return [...spells];
  }
  return spells.filter((s) => set.has(s.section));
}
