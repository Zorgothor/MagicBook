/** Экспорт резервной копии. */

import type { StoreData } from "../core/store";
import { APP_VERSION } from "../version";
import {
  BACKUP_FORMAT,
  BACKUP_FORMAT_VERSION,
  type BackupFile,
} from "./format";

/** Собирает файл резервной копии из данных хранилища. */
export function createBackup(data: StoreData, now = new Date()): BackupFile {
  return {
    format: BACKUP_FORMAT,
    formatVersion: BACKUP_FORMAT_VERSION,
    appVersion: APP_VERSION,
    createdAt: now.toISOString(),
    data,
  };
}

/** Имя файла резервной копии с автоматической датой. */
export function backupFilename(date = new Date()): string {
  const y = date.getFullYear();
  const m = String(date.getMonth() + 1).padStart(2, "0");
  const d = String(date.getDate()).padStart(2, "0");
  return `MagicBook_Backup_${y}-${m}-${d}.json`;
}

export function serializeBackup(backup: BackupFile): string {
  return JSON.stringify(backup, null, 2);
}

/**
 * Сохраняет резервную копию через системный интерфейс. На iOS используется
 * Web Share API (меню «Файлы» / iCloud Drive), при недоступности — обычное
 * скачивание через браузер.
 */
export async function saveBackupFile(backup: BackupFile): Promise<void> {
  const text = serializeBackup(backup);
  const filename = backupFilename();
  const blob = new Blob([text], { type: "application/json" });
  const file = new File([blob], filename, { type: "application/json" });

  const navigatorShare = navigator as Navigator & {
    share?: (data: ShareData) => Promise<void>;
    canShare?: (data: ShareData) => boolean;
  };
  if (navigatorShare.canShare && navigatorShare.share) {
    if (navigatorShare.canShare({ files: [file] })) {
      try {
        await navigatorShare.share({
          files: [file],
          title: "Резервная копия MagicBook",
        });
        return;
      } catch (error) {
        if ((error as Error)?.name === "AbortError") {
          return; // пользователь отменил
        }
        // иначе переходим к скачиванию
      }
    }
  }

  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);
}
