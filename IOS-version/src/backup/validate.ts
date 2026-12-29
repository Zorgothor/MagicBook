/** Валидация резервных копий перед импортом. */

import { BACKUP_FORMAT, BACKUP_FORMAT_VERSION } from "./format";

export type ValidateResult =
  | { ok: true; data: unknown }
  | { ok: false; error: string };

/**
 * Проверяет резервную копию: обёртку формата, версию и базовую структуру.
 * Принимает как файл MagicBookBackup, так и «сырой» characters.json (version 2),
 * экспортированный настольной или Android-версией.
 */
export function validateBackup(input: unknown): ValidateResult {
  if (!input || typeof input !== "object" || Array.isArray(input)) {
    return { ok: false, error: "Файл не является JSON-объектом." };
  }
  const obj = input as Record<string, unknown>;

  let data: unknown;
  if (obj.format === BACKUP_FORMAT) {
    const fv = obj.formatVersion;
    if (typeof fv !== "number" || !Number.isInteger(fv) || fv < 1) {
      return { ok: false, error: "Неверная версия формата резервной копии." };
    }
    if (fv > BACKUP_FORMAT_VERSION) {
      return {
        ok: false,
        error:
          `Формат резервной копии (v${fv}) несовместим с текущей версией ` +
          `приложения (v${BACKUP_FORMAT_VERSION}).`,
      };
    }
    if (!("data" in obj)) {
      return { ok: false, error: "В резервной копии отсутствуют данные." };
    }
    data = obj.data;
  } else if (typeof obj.version === "number" && Array.isArray(obj.characters)) {
    data = obj;
  } else {
    return { ok: false, error: "Файл не похож на резервную копию MagicBook." };
  }

  const error = validateStoreData(data);
  if (error) {
    return { ok: false, error };
  }
  return { ok: true, data };
}

function validateStoreData(data: unknown): string | null {
  if (!data || typeof data !== "object" || Array.isArray(data)) {
    return "Отсутствуют данные приложения.";
  }
  const obj = data as Record<string, unknown>;
  if (typeof obj.version !== "number") {
    return "Отсутствует версия структуры данных.";
  }
  if (!Array.isArray(obj.characters)) {
    return "Отсутствует список персонажей.";
  }
  for (const c of obj.characters) {
    if (!c || typeof c !== "object") {
      return "Повреждённая запись персонажа.";
    }
    const ch = c as Record<string, unknown>;
    if (typeof ch.name !== "string") {
      return "У персонажа отсутствует имя.";
    }
    if (!Array.isArray(ch.spells)) {
      return "Некорректный список заклинаний персонажа.";
    }
    if (!Array.isArray(ch.items)) {
      return "Некорректный список магических предметов персонажа.";
    }
    for (const it of ch.items) {
      if (!it || typeof it !== "object") {
        return "Повреждённая запись магического предмета.";
      }
      const item = it as Record<string, unknown>;
      if (!item.item_id) {
        return "У магического предмета отсутствует идентификатор.";
      }
    }
  }
  if ("scenes" in obj && !Array.isArray(obj.scenes)) {
    return "Некорректный список боевых сцен.";
  }
  return null;
}
