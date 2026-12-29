/** IndexedDB-адаптер хранилища (порт файлового хранилища characters.json).
 *
 * Хранит один документ — весь объект characters.json формата version 2 —
 * плюс резервную копию. Запись (резервная копия + основной документ)
 * выполняется в одной транзакции, поэтому прерывание не оставляет базу
 * наполовину записанной.
 */

import type { StorageAdapter } from "../core/store";

const DB_NAME = "magicbook";
const DB_VERSION = 1;
const STORE_NAME = "data";
const MAIN_KEY = "characters";
const BACKUP_KEY = "characters.backup";

export class IndexedDBAdapter implements StorageAdapter {
  private db: IDBDatabase | null = null;

  private open(): Promise<IDBDatabase> {
    if (this.db) {
      return Promise.resolve(this.db);
    }
    return new Promise<IDBDatabase>((resolve, reject) => {
      const request = indexedDB.open(DB_NAME, DB_VERSION);
      request.onupgradeneeded = () => {
        const db = request.result;
        if (!db.objectStoreNames.contains(STORE_NAME)) {
          db.createObjectStore(STORE_NAME);
        }
      };
      request.onsuccess = () => {
        this.db = request.result;
        resolve(this.db as IDBDatabase);
      };
      request.onerror = () => reject(request.error ?? new Error("open failed"));
      request.onblocked = () => reject(new Error("open blocked"));
    });
  }

  private get(key: string): Promise<unknown | null> {
    return this.open().then(
      (db) =>
        new Promise<unknown | null>((resolve, reject) => {
          const tx = db.transaction(STORE_NAME, "readonly");
          const request = tx.objectStore(STORE_NAME).get(key);
          request.onsuccess = () => resolve(request.result ?? null);
          request.onerror = () => reject(request.error);
        }),
    );
  }

  /** Читает основной документ; при отсутствии — резервную копию. */
  async read(): Promise<unknown | null> {
    const main = await this.get(MAIN_KEY);
    if (main != null) {
      return main;
    }
    return this.get(BACKUP_KEY);
  }

  /** Атомарно сохраняет резервную копию текущих данных и записывает новые. */
  async write(data: unknown): Promise<void> {
    const db = await this.open();
    return new Promise<void>((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, "readwrite");
      const store = tx.objectStore(STORE_NAME);
      const getRequest = store.get(MAIN_KEY);
      getRequest.onsuccess = () => {
        const current = getRequest.result;
        if (current != null) {
          store.put(current, BACKUP_KEY);
        }
        store.put(data, MAIN_KEY);
      };
      getRequest.onerror = () => reject(getRequest.error);
      tx.oncomplete = () => resolve();
      tx.onerror = () => reject(tx.error);
      tx.onabort = () => reject(tx.error);
    });
  }
}

/** Запрашивает постоянное хранилище (не является гарантией сохранности). */
export async function requestPersistentStorage(): Promise<boolean> {
  try {
    if (navigator.storage && navigator.storage.persist) {
      return await navigator.storage.persist();
    }
  } catch {
    // ignore
  }
  return false;
}
