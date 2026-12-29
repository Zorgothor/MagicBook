import { describe, expect, it } from "vitest";

import { blocksFromStored, blocksToText, type Block } from "../../src/core/description";
import { Spell } from "../../src/core/spells";
import { Store, SAVE_VERSION } from "../../src/core/store";

const LINK = "/spells/22-control-weather/";

const BLOCKS: Block[] = [
  { type: "head", runs: [{ text: "8 уровень, преобразование" }] },
  {
    type: "param",
    label: [{ text: "Время накладывания:", bold: true }],
    value: [{ text: "10 минут" }],
  },
  { type: "p", runs: [{ text: "Вы получаете контроль над погодой." }] },
  { type: "h", text: "Осадки" },
  {
    type: "table",
    header: true,
    rows: [
      ["Сила", "Состояние"],
      ["1", "Чистое небо"],
      ["2", "Дождь"],
    ],
  },
];

describe("Store (порт characters.py)", () => {
  it("сериализует в формат version 2 с обёрткой описаний", () => {
    const store = new Store();
    store.createCharacter("А");
    store.createCharacter("Б");
    const spell = new Spell(8, "Власть над погодой", 8, false, LINK);
    store.addSpell("А", spell);
    store.addSpell("Б", spell);
    store.setDescription(spell, BLOCKS);

    const data = store.serialize();
    expect(data.version).toBe(SAVE_VERSION);
    expect(data.version).toBe(2);

    const wrapped = data.descriptions[LINK];
    expect(wrapped).toBeTruthy();
    expect("blocks" in wrapped).toBe(true);
    expect(wrapped.blocks.some((b) => b.type === "table")).toBe(true);
  });

  it("сохраняет и читает описание, общее для владельцев", () => {
    const store = new Store();
    store.createCharacter("А");
    store.createCharacter("Б");
    const spell = new Spell(8, "Власть над погодой", 8, false, LINK);
    store.addSpell("А", spell);
    store.addSpell("Б", spell);
    store.setDescription(spell, BLOCKS);

    const loaded = new Store();
    loaded.deserialize(store.serialize());

    expect(loaded.getDescription(spell)).toHaveLength(BLOCKS.length);
    const table = loaded
      .getDescription(spell)
      .find((b) => b.type === "table");
    expect(table).toBeTruthy();
    if (table && table.type === "table") {
      expect(table.rows[1]).toEqual(["1", "Чистое небо"]);
    }
    expect(blocksToText(loaded.getDescription(spell))).toContain(
      "контроль над погодой",
    );
  });

  it("удаляет описание только после удаления последнего владельца", () => {
    const store = new Store();
    store.createCharacter("А");
    store.createCharacter("Б");
    const spell = new Spell(8, "Власть над погодой", 8, false, LINK);
    store.addSpell("А", spell);
    store.addSpell("Б", spell);
    store.setDescription(spell, BLOCKS);

    store.deleteSpell("А", spell);
    const afterFirst = new Store();
    afterFirst.deserialize(store.serialize());
    expect(afterFirst.getDescription(spell)).toHaveLength(BLOCKS.length);

    afterFirst.deleteSpell("Б", spell);
    const afterLast = new Store();
    afterLast.deserialize(afterFirst.serialize());
    expect(afterLast.getDescription(spell)).toHaveLength(0);
  });

  it("мигрирует старый текстовый кэш описаний в блоки", () => {
    const legacyText =
      "3 уровень, воплощение\n" +
      "Время накладывания: 1 действие\n" +
      "Дистанция: 150 футов\n" +
      "Компоненты: В, С, М\n" +
      "Длительность: Мгновенная\n\n" +
      "Яркий луч устремляется к цели.\n\n" +
      "На больших уровнях. Урон растёт.";
    const legacyLink = "/spells/205-fireball/";
    const doc = {
      version: 2,
      characters: [
        {
          name: "Старый",
          spells: [
            {
              name: "Огненный шар",
              level: 3,
              ritual: false,
              link: legacyLink,
              curse: false,
            },
          ],
        },
      ],
      descriptions: {
        [legacyLink]: legacyText,
        "/spells/999-ghost/": "Призрачное описание без владельца",
      },
    };

    const migrated = new Store();
    migrated.deserialize(doc);
    expect(migrated.getCharacter("Старый")).not.toBeNull();

    const fireball = new Spell(3, "Огненный шар", 3, false, legacyLink);
    const blocks = migrated.getDescription(fireball);
    expect(blocks.length).toBeGreaterThan(0);
    expect(blocks[0].type).toBe("head");
    expect(blocks.filter((b) => b.type === "param")).toHaveLength(4);
    expect(blocks.filter((b) => b.type === "p")).toHaveLength(2);
    expect(blocksToText(blocks)).toContain("Яркий луч");
    expect(migrated.descriptions["/spells/999-ghost/"]).toBeUndefined();
  });

  it("не добавляет дубли заклинаний и находит по ссылке/названию", () => {
    const store = new Store();
    store.createCharacter("Дубли");
    const light = new Spell(0, "Свет", 0, false, "/spells/307-light/");
    store.addSpell("Дубли", light);
    store.addSpell("Дубли", new Spell(0, "Свет", 0, false, "/spells/307-light/"));
    expect(store.getSpells("Дубли")).toHaveLength(1);
    expect(store.hasSpell("Дубли", light)).toBe(true);
    expect(
      store.hasSpell("Дубли", new Spell(0, "свет", 0, false, "")),
    ).toBe(true);
    expect(
      store.hasSpell("Дубли", new Spell(1, "Щит", 1, false, "/spells/309-shield/")),
    ).toBe(false);
  });

  it("схлопывает дубли из старых сохранений при загрузке", () => {
    const doc = {
      version: 2,
      characters: [
        {
          name: "Старые дубли",
          spells: [
            { name: "Свет", level: 0, link: "/spells/307-light/" },
            { name: "Свет", level: 0, link: "/spells/307-light/" },
          ],
        },
      ],
      descriptions: {},
    };
    const store = new Store();
    store.deserialize(doc);
    expect(store.getSpells("Старые дубли")).toHaveLength(1);
  });

  it("сохраняет заряды и ручные настройки экземпляров предметов", () => {
    const store = new Store();
    store.createCharacter("Герой");
    const instance = store.addCharacterItem(
      "Герой",
      "/items/2337-abracadabrus/",
      "Абракадабрус",
      "/items/2337-abracadabrus/",
      ["Чудесный предмет"],
      ["Редкий"],
      [],
      [
        { type: "p", runs: [{ text: "Предмет имеет 7 зарядов." }] },
      ],
    );
    expect(instance).not.toBeNull();
    if (!instance) return;

    expect(instance.itemId).toBe("2337");
    expect(instance.chargesEnabled).toBe(true);
    expect(instance.chargesMax).toBe(7);

    store.setCharacterItemChargesCurrent("Герой", instance.id, 3);
    const reloaded = new Store();
    reloaded.deserialize(store.serialize());
    const items = reloaded.getCharacterItems("Герой");
    expect(items).toHaveLength(1);
    expect(items[0].chargesCurrent).toBe(3);
    expect(items[0].chargesMax).toBe(7);
    expect(reloaded.characterItemChargesText(items[0])).toBe("3/7");
  });

  it("сохраняет и восстанавливает боевые сцены", () => {
    const store = new Store();
    const scene = store.createScene("Бой");
    store.addSceneCreature(scene.id, "/bestiary/70-manes/", "Манес");
    store.addScenePlayer(scene.id, "Игрок", 30);

    const current = store.getScene(scene.id);
    expect(current).not.toBeNull();
    if (!current) return;
    const player = current.creatures.find((c) => c.type === "player");
    const creature = current.creatures.find((c) => c.type === "creature");
    expect(player).toBeTruthy();
    expect(creature).toBeTruthy();
    if (!player || !creature) return;
    store.setSceneCreatureInitiativeById(scene.id, player.id, 20);
    store.setSceneCreatureInitiativeById(scene.id, creature.id, 15);

    const reloaded = new Store();
    reloaded.deserialize(store.serialize());
    const loadedScene = reloaded.getScene(scene.id);
    expect(loadedScene).not.toBeNull();
    if (!loadedScene) return;
    expect(loadedScene.creatures).toHaveLength(2);
    // Сортировка по инициативе: игрок (20) выше существа (15).
    expect(loadedScene.creatures[0].name).toBe("Игрок");
    expect(loadedScene.creatures[0].initiative).toBe(20);
  });

  it("fillSceneHealth заполняет HP существам без максимума", () => {
    const store = new Store();
    const scene = store.createScene("Бой");
    store.addSceneCreature(scene.id, "/bestiary/70-manes/", "Манес");

    // Существо добавлено без HP (max_hp = -1).
    let creature = store.getScene(scene.id)!.creatures.find((c) => c.type === "creature")!;
    expect(creature.max_hp).toBe(-1);

    const changed = store.fillSceneHealth(scene.id, { "/bestiary/70-manes/": 9 });
    expect(changed).toBe(1);

    creature = store.getScene(scene.id)!.creatures.find((c) => c.type === "creature")!;
    expect(creature.max_hp).toBe(9);
    expect(creature.hp).toBe(9);
    expect(creature.dead).toBe(false);
  });

  it("normalizeCharItems не теряет уникальные id экземпляров", () => {
    const store = new Store();
    store.createCharacter("Герой");
    const a = store.addCharacterItem("Герой", "1", "Предмет");
    const b = store.addCharacterItem("Герой", "1", "Предмет");
    expect(a).not.toBeNull();
    expect(b).not.toBeNull();
    if (!a || !b) return;
    expect(a.id).not.toBe(b.id);

    const reloaded = new Store();
    reloaded.deserialize(store.serialize());
    const items = reloaded.getCharacterItems("Герой");
    expect(items).toHaveLength(2);
    expect(new Set(items.map((i) => i.id)).size).toBe(2);
    // Одинаковые предметы получают номера №1 и №2.
    const numbers = items.map((i) => i.number).sort();
    expect(numbers).toEqual([1, 2]);
  });

  it("round-trip через blocksFromStored не теряет блоки", () => {
    const store = new Store();
    store.createCharacter("Герой");
    const spell = new Spell(8, "Власть над погодой", 8, false, LINK);
    store.addSpell("Герой", spell);
    store.setDescription(spell, BLOCKS);
    const data = store.serialize();
    const stored = blocksFromStored(data.descriptions[LINK]);
    expect(stored).toHaveLength(BLOCKS.length);
  });

  it("переключает наличие зарядов и сохраняет состояние после перезагрузки", () => {
    const store = new Store();
    store.createCharacter("Герой");
    const instance = store.addCharacterItem(
      "Герой",
      "999921",
      "Обычное кольцо",
      "/items/999921-ring/",
      ["Кольцо"],
      ["Обычный"],
      [],
      [{ type: "p", runs: [{ text: "Простое кольцо без зарядов." }] }],
    );
    expect(instance).not.toBeNull();
    if (!instance) return;
    expect(instance.chargesEnabled).toBe(false);
    expect(instance.chargesMax).toBe(0);

    store.setCharacterItemChargesEnabled("Герой", instance.id, true);
    expect(instance.chargesEnabled).toBe(true);
    expect(instance.chargesManual).toBe(true);
    expect(instance.chargesCurrent).toBe(0);
    expect(instance.chargesMax).toBe(0);

    const reloaded = new Store();
    reloaded.deserialize(store.serialize());
    const loaded = reloaded.getCharacterItems("Герой")[0];
    expect(loaded.chargesEnabled).toBe(true);
    expect(loaded.chargesManual).toBe(true);
    expect(reloaded.characterItemChargesText(loaded)).toBe("0");

    reloaded.setCharacterItemChargesEnabled("Герой", loaded.id, false);
    expect(reloaded.getCharacterItem("Герой", loaded.id)?.chargesEnabled).toBe(false);
    expect(reloaded.characterItemChargesText(loaded)).toBe("");

    const again = new Store();
    again.deserialize(reloaded.serialize());
    const reloadedAgain = again.getCharacterItems("Герой")[0];
    expect(reloadedAgain.chargesEnabled).toBe(false);
    expect(reloadedAgain.chargesManual).toBe(true);
  });

  it("сохраняет ручной максимум и текущее количество зарядов, в том числе без максимума", () => {
    const store = new Store();
    store.createCharacter("Герой");
    const instance = store.addCharacterItem(
      "Герой",
      "999920",
      "Волшебная палочка",
      "/items/999920-wand/",
      ["Палочка"],
      ["Необычный"],
      [],
      [{ type: "p", runs: [{ text: "У этого предмета 7 зарядов." }] }],
    );
    expect(instance).not.toBeNull();
    if (!instance) return;
    expect(instance.chargesEnabled).toBe(true);
    expect(instance.chargesMax).toBe(7);

    store.setCharacterItemChargesCurrent("Герой", instance.id, 3);
    store.setCharacterItemChargesMax("Герой", instance.id, 5);
    expect(instance.chargesMax).toBe(5);
    expect(instance.chargesMaxManual).toBe(true);
    expect(instance.chargesCurrent).toBe(3);
    store.setCharacterItemChargesMax("Герой", instance.id, 0);
    expect(instance.chargesMax).toBe(0);
    expect(instance.chargesCurrent).toBe(3);
    expect(store.characterItemChargesText(instance)).toBe("3");

    const reloaded = new Store();
    reloaded.deserialize(store.serialize());
    const loaded = reloaded.getCharacterItems("Герой")[0];
    expect(loaded.chargesMax).toBe(0);
    expect(loaded.chargesMaxManual).toBe(true);
    expect(loaded.chargesCurrent).toBe(3);
    expect(reloaded.characterItemChargesText(loaded)).toBe("3");
  });
});
