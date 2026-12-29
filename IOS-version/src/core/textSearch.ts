/** Общие функции поиска по названиям каталогов MagicBook (порт text_search.py). */

/** Ключ русской алфавитной сортировки (ё стоит рядом с е). */
export function normalizeName(name: unknown): string {
  const value = String(name ?? "").toLowerCase().replace(/ё/g, "е");
  return value.replace(/^[^0-9a-zа-я]+/, "");
}

/** Проверяет, что в названии есть все слова запроса (порядок и регистр не важны). */
export function matchesName(name: unknown, query: unknown): boolean {
  const value = String(name ?? "").toLowerCase().replace(/ё/g, "е");
  const tokens = String(query ?? "")
    .toLowerCase()
    .split(/\s+/)
    .filter(Boolean)
    .map((t) => t.replace(/ё/g, "е"));
  if (tokens.length === 0) {
    return true;
  }
  return tokens.every((t) => value.includes(t));
}

/** Ранг совпадения названия с запросом (0 — точное, 3 — прочее). */
export function searchRank(name: unknown, query: unknown): number {
  const wanted = normalizeName(query);
  if (!wanted) {
    return 0;
  }
  const value = normalizeName(name);
  if (value === wanted) {
    return 0;
  }
  if (value.startsWith(wanted)) {
    return 1;
  }
  if (value.includes(wanted)) {
    return 2;
  }
  return 3;
}
