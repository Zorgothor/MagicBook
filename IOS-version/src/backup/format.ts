/** Формат резервной копии MagicBook. */

import type { StoreData } from "../core/store";

export const BACKUP_FORMAT = "MagicBookBackup";
export const BACKUP_FORMAT_VERSION = 1;

export interface BackupFile {
  format: string;
  formatVersion: number;
  appVersion: string;
  createdAt: string;
  data: StoreData;
}
