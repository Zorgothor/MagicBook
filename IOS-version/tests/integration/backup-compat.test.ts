import { describe, expect, it } from "vitest";

import { Store } from "../../src/core/store";
import { Spell } from "../../src/core/spells";
import fixture from "../fixtures/characters_v2_windows.json";

/**
 * Проверка совместимости резервных копий: реальный characters.json версии 2,
 * сгенерированный оригинальным Windows/Android-кодом (Python CharacterManager),
 * импортируется в PWA и сохраняет все сущности, связи, id, экземпляры, заряды
 * и боевые сцены.
 */
describe("Совместимость резервных копий (Windows/Android → PWA)", () => {
  it("импортирует персонажей и заклинания", () => {
    const store = new Store();
    store.deserialize(fixture);

    expect(store.listCharacters().sort()).toEqual(["Арагорн", "Гэндальф"]);

    const gandalf = store.getCharacter("Гэндальф");
    expect(gandalf).not.toBeNull();
    const names = gandalf!.getSpells().map((s) => s.name).sort();
    expect(names).toEqual(["Огненный шар", "Свет"]);
  });

  it("сохраняет описания заклинаний (блоки)", () => {
    const store = new Store();
    store.deserialize(fixture);
    const fireball = new Spell(3, "Огненный шар", 3, false, "/spells/205-fireball/");
    const blocks = store.getDescription(fireball);
    expect(blocks.length).toBeGreaterThan(0);
    expect(blocks.some((b) => b.type === "table")).toBe(true);
  });

  it("сохраняет экземпляры магических предметов с зарядами", () => {
    const store = new Store();
    store.deserialize(fixture);

    const items = store.getCharacterItems("Арагорн");
    expect(items).toHaveLength(2);

    // Оба экземпляра — один и тот же предмет 2337, но разные id и номера.
    expect(items[0].itemId).toBe("2337");
    expect(items[1].itemId).toBe("2337");
    expect(items[0].id).not.toBe(items[1].id);
    expect(new Set(items.map((i) => i.number)).size).toBe(2);

    const byNumber = new Map(items.map((i) => [i.number, i]));
    const first = byNumber.get(1)!;
    const second = byNumber.get(2)!;

    // Экземпляр №1: 3/7 без ручной настройки.
    expect(first.chargesCurrent).toBe(3);
    expect(first.chargesMax).toBe(7);
    expect(first.chargesMaxManual).toBe(false);
    // Экземпляр №2: 5/10 с ручным максимумом.
    expect(second.chargesCurrent).toBe(5);
    expect(second.chargesMax).toBe(10);
    expect(second.chargesMaxManual).toBe(true);
  });

  it("сохраняет статблок существа", () => {
    const store = new Store();
    store.deserialize(fixture);
    const creature = store.getCreature("/bestiary/70-manes/");
    expect(creature).not.toBeNull();
    expect(creature!.name).toBe("Манес");
    expect(creature!.blocks.length).toBeGreaterThan(0);
  });

  it("сохраняет боевую сцену с инициативой", () => {
    const store = new Store();
    store.deserialize(fixture);
    const scenes = store.listScenes();
    expect(scenes).toHaveLength(1);
    expect(scenes[0].name).toBe("Схватка у моста");
    expect(scenes[0].creatures).toHaveLength(3);

    // Инициатива отсортирована по убыванию.
    const initiatives = scenes[0].creatures.map((c) => c.initiative);
    expect(initiatives).toEqual([20, 15, 0]);
  });

  it("пересериализует в тот же формат версии 2", () => {
    const store = new Store();
    store.deserialize(fixture);
    const data = store.serialize();

    expect(data.version).toBe(2);
    expect(data.characters).toHaveLength(2);

    // Описания обёрнуты в { blocks: [...] }.
    const desc = data.descriptions["/spells/205-fireball/"];
    expect(Array.isArray(desc.blocks)).toBe(true);

    // Блоки существ и предметов обёрнуты дважды: { blocks: { blocks: [...] } }.
    const creature = data.creatures["/bestiary/70-manes/"];
    expect(Array.isArray(creature.blocks.blocks)).toBe(true);
    const item = data.magic_items["2337"];
    expect(Array.isArray(item.blocks.blocks)).toBe(true);
  });

  it("round-trip сохраняет все сущности без потерь", () => {
    const store = new Store();
    store.deserialize(fixture);
    const canonical = store.serialize();

    const reloaded = new Store();
    reloaded.deserialize(canonical);

    expect(reloaded.listCharacters().sort()).toEqual(["Арагорн", "Гэндальф"]);
    const items = reloaded.getCharacterItems("Арагорн");
    expect(items).toHaveLength(2);
    const charges = items.map((i) => i.chargesCurrent).sort();
    expect(charges).toEqual([3, 5]);
    expect(reloaded.listScenes()).toHaveLength(1);
    expect(reloaded.getCreature("/bestiary/70-manes/")).not.toBeNull();
  });
});
