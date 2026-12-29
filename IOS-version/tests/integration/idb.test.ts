import { beforeEach, describe, expect, it } from "vitest";
import { IDBFactory } from "fake-indexeddb";

import { IndexedDBAdapter } from "../../src/storage/idb";
import { Spell } from "../../src/core/spells";
import { Store } from "../../src/core/store";

const DB_NAME = "magicbook";
const STORE_NAME = "data";
const MAIN_KEY = "characters";
const BACKUP_KEY = "characters.backup";

function rawGet(key: string): Promise<unknown> {
  return new Promise((resolve, reject) => {
    const request = indexedDB.open(DB_NAME, 1);
    request.onupgradeneeded = () => {
      const db = request.result;
      if (!db.objectStoreNames.contains(STORE_NAME)) {
        db.createObjectStore(STORE_NAME);
      }
    };
    request.onsuccess = () => {
      const db = request.result;
      const tx = db.transaction(STORE_NAME, "readonly");
      const get = tx.objectStore(STORE_NAME).get(key);
      get.onsuccess = () => {
        resolve(get.result ?? null);
        db.close();
      };
      get.onerror = () => reject(get.error);
    };
    request.onerror = () => reject(request.error);
  });
}

beforeEach(() => {
  // Свежая in-memory база на каждый тест, чтобы соединения не пересекались.
  (globalThis as { indexedDB: IDBFactory }).indexedDB = new IDBFactory();
});

describe("IndexedDBAdapter", () => {
  it("сохраняет и читает данные", async () => {
    const adapter = new IndexedDBAdapter();
    const store = new Store(adapter);
    store.createCharacter("Герой");
    await store.save();

    const loaded = new Store(adapter);
    await loaded.load();
    expect(loaded.listCharacters()).toEqual(["Герой"]);
  });

  it("хранит резервную копию предыдущих данных", async () => {
    const adapter = new IndexedDBAdapter();
    // Прямая проверка адаптера: запись делает копию предыдущего состояния.
    await adapter.write({ version: 2, characters: [{ name: "Первый" }] });
    await adapter.write({
      version: 2,
      characters: [{ name: "Первый" }, { name: "Второй" }],
    });

    const main = (await rawGet(MAIN_KEY)) as { characters: { name: string }[] };
    const backup = (await rawGet(BACKUP_KEY)) as {
      characters: { name: string }[];
    };
    expect(main.characters).toHaveLength(2);
    expect(backup.characters).toHaveLength(1);
    expect(backup.characters[0].name).toBe("Первый");
  });

  it("читает из резервной копии при отсутствии основной", async () => {
    const adapter = new IndexedDBAdapter();
    const store = new Store(adapter);
    store.createCharacter("Герой");
    await store.save();

    // Удаляем только основной документ — резервная копия остаётся.
    await new Promise<void>((resolve, reject) => {
      const request = indexedDB.open(DB_NAME, 1);
      request.onupgradeneeded = () => {
        const db = request.result;
        if (!db.objectStoreNames.contains(STORE_NAME)) {
          db.createObjectStore(STORE_NAME);
        }
      };
      request.onsuccess = () => {
        const db = request.result;
        const tx = db.transaction(STORE_NAME, "readwrite");
        tx.objectStore(STORE_NAME).delete(MAIN_KEY);
        tx.oncomplete = () => {
          db.close();
          resolve();
        };
        tx.onerror = () => reject(tx.error);
      };
      request.onerror = () => reject(request.error);
    });

    const loaded = new Store(adapter);
    await loaded.load();
    expect(loaded.listCharacters()).toEqual(["Герой"]);
  });

  it("сохраняет данные между загрузками после обновления", async () => {
    const adapter = new IndexedDBAdapter();
    const first = new Store(adapter);
    first.createCharacter("Герой");
    first.addSpell("Герой", new Spell(0, "Свет", 0, false, "/spells/307-light/"));
    await first.save();

    // Имитируем обновление приложения: новый экземпляр, та же база.
    const second = new Store(adapter);
    await second.load();
    expect(second.listCharacters()).toEqual(["Герой"]);
  });
});
