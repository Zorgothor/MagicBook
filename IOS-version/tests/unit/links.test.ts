import { describe, expect, it } from "vitest";

import {
  bestiaryCreaturePath,
  describeUnsupported,
  filteredBestiaryPageUrl,
  isBestiaryFilterHref,
  parseBestiaryLink,
} from "../../src/core/links";

const DATA = {
  crByCode: { "18": "5", "10": "0", "11": "1/8" },
  typeByCode: { "31": "Исчадие", "1": "Зверь" },
  sizeByCode: { "2": "Средний", M: "Маленький" },
};

describe("isBestiaryFilterHref", () => {
  it("распознаёт ссылки фильтра бестиария dnd.su", () => {
    expect(isBestiaryFilterHref("/bestiary/?search=x")).toBe(true);
    expect(isBestiaryFilterHref("https://dnd.su/bestiary/?type=1")).toBe(true);
    expect(isBestiaryFilterHref("https://www.dnd.su/bestiary?a=1")).toBe(true);
  });
  it("отклоняет чужие и не-фильтровые ссылки", () => {
    expect(isBestiaryFilterHref("https://5e14.dnd.su/bestiary/?a=1")).toBe(false);
    expect(isBestiaryFilterHref("/bestiary/")).toBe(false);
    expect(isBestiaryFilterHref("/spells/?a=1")).toBe(false);
    expect(isBestiaryFilterHref("https://example.com/bestiary/?a=1")).toBe(false);
  });
});

describe("parseBestiaryLink", () => {
  it("разбирает сочетание фильтров и множественные значения", () => {
    const target = parseBestiaryLink(
      "https://dnd.su/bestiary/?type=31&danger=18%7C10%7C11&size=2&letter=А&kind=демон&page=2",
      DATA,
    );
    expect(target.filters).toEqual({
      letter: ["а"],
      cr: ["5", "0", "1/8"],
      size: ["Средний"],
      type: ["Исчадие"],
    });
    expect(target.unsupported).toEqual({ kind: ["демон"], page: ["2"] });
    expect(describeUnsupported(target.unsupported)).toContain("kind=демон");
    expect(describeUnsupported(target.unsupported)).toContain("page=2");
  });

  it("распознаёт ссылку на существо и неизвестные коды", () => {
    expect(
      parseBestiaryLink("https://dnd.su/bestiary/70-manes/", DATA).creature,
    ).toBe("/bestiary/70-manes/");
    const unknown = parseBestiaryLink(
      "https://dnd.su/bestiary/?danger=999&type=1",
      DATA,
    );
    expect(unknown.unsupported.danger).toEqual(["999"]);
    expect(unknown.filters.type).toEqual(["Зверь"]);
  });

  it("игнорирует ссылки других разделов и строит URL исходной страницы", () => {
    const foreign = parseBestiaryLink("https://dnd.su/spells/?type=31", DATA);
    expect(foreign.filters).toEqual({});
    expect(foreign.unsupported).toEqual({});
    expect(filteredBestiaryPageUrl("https://dnd.su/bestiary/?kind=демон&type=31")).toContain(
      "type=31",
    );
    expect(filteredBestiaryPageUrl("https://dnd.su/bestiary/")).toBe(
      "https://dnd.su/bestiary/",
    );
  });

  it("нормализует путь существа, включая homebrew и 5e14", () => {
    expect(
      bestiaryCreaturePath(
        "https://5e14.dnd.su/homebrew/bestiary/8401-reaper_spirit/",
      ),
    ).toBe("/homebrew/bestiary/8401-reaper_spirit/");
    expect(bestiaryCreaturePath("https://example.com/bestiary/70-manes/")).toBe("");
    expect(bestiaryCreaturePath("/bestiary/70-manes")).toBe("/bestiary/70-manes/");
  });
});
