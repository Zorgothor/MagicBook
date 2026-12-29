/** Импорт и безопасное восстановление резервной копии. */

import { Store } from "../core/store";
import { validateBackup } from "./validate";

/** Разбирает текст файла в объект (бросает понятную ошибку при некорректном JSON). */
export function parseBackupText(text: string): unknown {
  try {
    return JSON.parse(text);
  } catch {
    throw new Error("Файл не является корректным JSON.");
  }
}

/**
 * Полностью проверяет резервную копию, канонизирует её через временный
 * экземпляр хранилища и безопасно (атомарно) заменяет текущие данные.
 * При любой ошибке текущие данные не изменяются.
 */
export async function restoreBackup(store: Store, raw: unknown): Promise<void> {
  const result = validateBackup(raw);
  if (!result.ok) {
    throw new Error(result.error);
  }
  // Сухая проверка: полностью разбираем и заново сериализуем в чистом
  // хранилище — это выявляет ошибки структуры, идентификаторов и связей.
  const temp = new Store();
  temp.deserialize(result.data);
  const canonical = temp.serialize();
  await store.restore(canonical);
}
