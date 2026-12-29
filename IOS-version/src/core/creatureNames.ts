/** Общая нормализация имён существ боевых сцен (порт creature_names.py). */

const NUMBER_SUFFIX = /\s+№\s*\d+\s*$/;

/** Имя существа без порядкового номера «№ 2» на конце. */
export function baseCreatureName(value: unknown): string {
  return String(value ?? "").trim().replace(NUMBER_SUFFIX, "").trim();
}
