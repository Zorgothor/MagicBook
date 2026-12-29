import { describe, expect, it } from "vitest";

import {
  blocksFromCreatureHtml,
  blocksFromHtml,
  blocksFromStored,
  creaturePath,
  itemId,
  itemPath,
  parseDice,
  rollDice,
  sanitizeBlocks,
  spellPath,
  splitDiceRuns,
  type Block,
} from "../../src/core/description";

describe("parseDice", () => {
  it("разбирает 2к6+3", () => {
    expect(parseDice("2к6+3")).toEqual({
      count: 2,
      sides: 6,
      bonus: 3,
      multiplier: 1,
    });
  });
  it("разбирает к20", () => {
    expect(parseDice("к20")).toEqual({
      count: 1,
      sides: 20,
      bonus: 0,
      multiplier: 1,
    });
  });
  it("разбирает 12к6", () => {
    expect(parseDice("12к6")).toEqual({
      count: 12,
      sides: 6,
      bonus: 0,
      multiplier: 1,
    });
  });
  it("разбирает 1к4 × 2", () => {
    expect(parseDice("1к4 × 2")).toEqual({
      count: 1,
      sides: 4,
      bonus: 0,
      multiplier: 2,
    });
  });
  it("отклоняет не-кости", () => {
    expect(parseDice("привет")).toBeNull();
    expect(parseDice("1d6")).toBeNull();
  });
});

describe("rollDice", () => {
  it("бросает с детерминированным rng", () => {
    // rng=0.5 → каждая грань 4 (floor(3)+1)
    expect(rollDice({ count: 2, sides: 6, bonus: 3, multiplier: 1 }, () => 0.5)).toBe(11);
  });
});

describe("splitDiceRuns", () => {
  it("выделяет интерактивные кости из текста", () => {
    const runs = splitDiceRuns([
      { text: "Требуется 1к4 × 10 минут, чтобы условия вступили в силу." },
    ]);
    const dice = runs.filter((r) => r.dice);
    expect(dice).toHaveLength(1);
    expect(dice[0].dice).toEqual({
      count: 1,
      sides: 4,
      bonus: 0,
      multiplier: 10,
    });
  });
});

describe("пути dnd.su", () => {
  it("нормализует путь существа", () => {
    expect(creaturePath("/bestiary/70-manes/")).toBe("/bestiary/70-manes/");
    expect(creaturePath("/bestiary/70-manes")).toBe("/bestiary/70-manes/");
    expect(creaturePath("/bestiary/?search=x")).toBe("");
    expect(creaturePath("/spells/1-fireball/")).toBe("");
  });
  it("нормализует путь заклинания", () => {
    expect(spellPath("/spells/22-control-weather/")).toBe(
      "/spells/22-control-weather/",
    );
  });
  it("нормализует путь предмета и извлекает id", () => {
    expect(itemPath("/items/2337-abracadabrus/")).toBe(
      "/items/2337-abracadabrus/",
    );
    expect(itemId("/items/2337-abracadabrus/")).toBe("2337");
    expect(itemId("2337")).toBe("2337");
    expect(itemId("")).toBe("");
  });
});

describe("sanitizeBlocks / blocksFromStored", () => {
  it("сохраняет структуру блоков", () => {
    const blocks: Block[] = [
      { type: "head", runs: [{ text: "8 уровень, преобразование" }] },
      {
        type: "param",
        label: [{ text: "Время:", bold: true }],
        value: [{ text: "10 минут" }],
      },
      { type: "h", text: "Осадки" },
      {
        type: "table",
        header: true,
        rows: [
          ["Сила", "Состояние"],
          ["1", "Дождь"],
        ],
      },
    ];
    const stored = sanitizeBlocks(blocks);
    expect(stored).toHaveLength(4);
    const roundtrip = blocksFromStored({ blocks: stored });
    expect(roundtrip).toEqual(stored);
  });

  it("удаляет пустые и повреждённые блоки", () => {
    const cleaned = sanitizeBlocks([
      { type: "p", runs: [] },
      { type: "unknown", runs: [{ text: "x" }] },
      { type: "h", text: "" },
    ] as unknown as Block[]);
    expect(cleaned).toHaveLength(0);
  });
});

describe("blocksFromHtml", () => {
  it("разбирает страницу заклинания", () => {
    const html =
      '<ul class="params">' +
      "<li><strong>Уровень:</strong> 8 уровень</li>" +
      "<li><strong>Школа:</strong> Преобразование</li>" +
      "</ul>" +
      '<div itemprop="description">' +
      "<p>Вы получаете контроль над погодой.</p>" +
      "<h2>Осадки</h2>" +
      "<table><tbody>" +
      "<tr><th>Сила</th><th>Состояние</th></tr>" +
      "<tr><td>1</td><td>Дождь</td></tr>" +
      "</tbody></table>" +
      "</div>";
    const blocks = blocksFromHtml(html);

    const params = blocks.filter((b) => b.type === "param");
    expect(params).toHaveLength(2);
    if (params[0].type === "param") {
      expect(params[0].label[0].text).toBe("Уровень:");
      expect(params[0].label[0].bold).toBe(true);
      expect(params[0].value[0].text).toBe("8 уровень");
    }

    const paragraphs = blocks.filter((b) => b.type === "p");
    expect(paragraphs).toHaveLength(1);

    const headings = blocks.filter((b) => b.type === "h");
    expect(headings).toHaveLength(1);

    const tables = blocks.filter((b) => b.type === "table");
    expect(tables).toHaveLength(1);
    if (tables[0].type === "table") {
      expect(tables[0].header).toBe(true);
      expect(tables[0].rows[0]).toEqual(["Сила", "Состояние"]);
      expect(tables[0].rows[1]).toEqual(["1", "Дождь"]);
    }
  });

  it("распознаёт ссылки на существ в описании", () => {
    const html =
      '<div itemprop="description">' +
      '<p>См. <a href="/bestiary/70-manes/">манес</a>.</p>' +
      "</div>";
    const blocks = blocksFromHtml(html);
    const paragraph = blocks.find((b) => b.type === "p");
    expect(paragraph).toBeTruthy();
    if (paragraph && paragraph.type === "p") {
      const creatureRun = paragraph.runs.find((r) => r.creature);
      expect(creatureRun?.creature).toBe("/bestiary/70-manes/");
    }
  });

  it("распознаёт ссылки на заклинания, предметы и фильтр бестиария", () => {
    const html =
      '<div itemprop="description">' +
      '<p>См. <a href="/spells/205-fireball/">Огненный шар</a>, ' +
      '<a href="/items/2337-abracadabrus/">Абракадабрус</a> и ' +
      '<a href="/bestiary/?type=31&amp;danger=18">фильтр</a>.</p>' +
      "</div>";
    const blocks = blocksFromHtml(html);
    const paragraph = blocks.find((b) => b.type === "p");
    expect(paragraph).toBeTruthy();
    if (paragraph && paragraph.type === "p") {
      expect(paragraph.runs.find((r) => r.spell)?.spell).toBe(
        "/spells/205-fireball/",
      );
      expect(paragraph.runs.find((r) => r.item)?.item).toBe(
        "/items/2337-abracadabrus/",
      );
      expect(paragraph.runs.find((r) => r.bestiary)?.bestiary).toBe(
        "/bestiary/?type=31&danger=18",
      );
    }
    const sanitized = sanitizeBlocks(blocks);
    const sanitizedParagraph = sanitized.find((b) => b.type === "p");
    if (sanitizedParagraph && sanitizedParagraph.type === "p") {
      expect(sanitizedParagraph.runs.find((r) => r.bestiary)?.bestiary).toContain(
        "danger=18",
      );
    }
  });
});

describe("blocksFromCreatureHtml", () => {
  it("разбирает статблок существа", () => {
    const html =
      '<ul class="params">' +
      '<li class="size-type-alignment">Большой зверь, хаотично-злой</li>' +
      '<li class="abilities">' +
      '<div class="stat"><div>Сила</div><div>10 (+0)</div></div>' +
      '<div class="stat"><div>Ловкость</div><div>14 (+2)</div></div>' +
      "</li>" +
      "<li><strong>Хиты:</strong> 13 (2к10+2)</li>" +
      '<li class="subsection"><div><p>Описание существа.</p></div></li>' +
      "</ul>";
    const blocks = blocksFromCreatureHtml(html);

    const head = blocks.find((b) => b.type === "head");
    expect(head).toBeTruthy();

    const table = blocks.find((b) => b.type === "table");
    expect(table).toBeTruthy();
    if (table && table.type === "table") {
      expect(table.rows[0]).toEqual(["Сила", "Ловкость"]);
      expect(table.rows[1]).toEqual(["10 (+0)", "14 (+2)"]);
    }

    const param = blocks.find((b) => b.type === "param");
    expect(param).toBeTruthy();
    if (param && param.type === "param") {
      expect(param.label[0].text).toBe("Хиты:");
      expect(param.value[0].text).toBe("13 (2к10+2)");
    }

    const paragraph = blocks.find((b) => b.type === "p");
    expect(paragraph).toBeTruthy();
  });

  it("разбирает реальную структуру dnd.su (одинарные кавычки, stat-блоки)", () => {
    // Реальный фрагмент страницы существа dnd.su: одинарные кавычки,
    // label в <div>Сил</div>, модификатор в <strong>.
    const html =
      "<li class='abilities'>" +
      "<div class='stat' title='Сила'><div>Сил</div><div>10 (<strong>+0</strong>)</div></div>" +
      "<div class='stat' title='Ловкость'><div>Лов</div><div>9 (<strong>-1</strong>)</div></div>" +
      "</li>";
    const blocks = blocksFromCreatureHtml(html);
    const table = blocks.find((b) => b.type === "table");
    expect(table).toBeTruthy();
    if (table && table.type === "table") {
      expect(table.header).toBe(true);
      expect(table.rows[0]).toEqual(["Сил", "Лов"]);
      expect(table.rows[1]).toEqual(["10 (+0)", "9 (-1)"]);
    }
  });
});
