import { describe, expect, it } from "vitest";

import { restoreBackup, parseBackupText } from "../../src/backup/import";
import { backupFilename, createBackup } from "../../src/backup/export";
import { validateBackup } from "../../src/backup/validate";
import { BACKUP_FORMAT, BACKUP_FORMAT_VERSION } from "../../src/backup/format";
import { Spell } from "../../src/core/spells";
import { Store } from "../../src/core/store";

function sampleStore(): Store {
  const store = new Store();
  store.createCharacter("Герой");
  store.addSpell("Герой", new Spell(0, "Свет", 0, false, "/spells/307-light/"));
  return store;
}

describe("createBackup", () => {
  it("собирает файл с метаданными", () => {
    const store = sampleStore();
    const backup = createBackup(store.serialize(), new Date("2026-12-29T12:00:00.000Z"));
    expect(backup.format).toBe(BACKUP_FORMAT);
    expect(backup.formatVersion).toBe(BACKUP_FORMAT_VERSION);
    expect(backup.createdAt).toBe("2026-12-29T12:00:00.000Z");
    expect(backup.appVersion).toBe("3.5.5");
    expect(backup.data.characters).toHaveLength(1);
  });

  it("формирует имя файла с датой", () => {
    expect(backupFilename(new Date(2026, 11, 29))).toBe(
      "MagicBook_Backup_2026-12-29.json",
    );
  });
});

describe("validateBackup", () => {
  it("принимает корректную обёртку", () => {
    const store = sampleStore();
    const backup = createBackup(store.serialize());
    const result = validateBackup(backup);
    expect(result.ok).toBe(true);
  });

  it("принимает сырой characters.json", () => {
    const store = sampleStore();
    const result = validateBackup(store.serialize());
    expect(result.ok).toBe(true);
  });

  it("отклоняет некорректный формат", () => {
    expect(validateBackup({ format: "Другое", data: {} }).ok).toBe(false);
    expect(validateBackup(null).ok).toBe(false);
    expect(validateBackup("текст").ok).toBe(false);
  });

  it("отклоняет слишком новую версию формата", () => {
    const result = validateBackup({
      format: BACKUP_FORMAT,
      formatVersion: 999,
      data: {},
    });
    expect(result.ok).toBe(false);
  });

  it("отклоняет повреждённую структуру", () => {
    const result = validateBackup({
      format: BACKUP_FORMAT,
      formatVersion: 1,
      data: { version: 2, characters: [{ name: 123 }] },
    });
    expect(result.ok).toBe(false);
  });
});

describe("parseBackupText", () => {
  it("разбирает JSON и отклоняет мусор", () => {
    expect(parseBackupText('{"a":1}')).toEqual({ a: 1 });
    expect(() => parseBackupText("не json")).toThrow();
  });
});

describe("restoreBackup", () => {
  it("восстанавливает данные без потери сущностей", async () => {
    const source = new Store();
    source.createCharacter("А");
    source.createCharacter("Б");
    const backup = createBackup(source.serialize());

    const target = new Store();
    await restoreBackup(target, backup);

    expect(target.listCharacters()).toEqual(["А", "Б"]);
    const canonical = target.serialize();
    expect(canonical.characters).toHaveLength(2);
  });

  it("не изменяет данные при некорректной копии", async () => {
    const target = new Store();
    target.createCharacter("Существующий");

    await expect(
      restoreBackup(target, { format: BACKUP_FORMAT, formatVersion: 1, data: { version: 2, characters: "мусор" } }),
    ).rejects.toThrow();

    expect(target.listCharacters()).toEqual(["Существующий"]);
  });
});
