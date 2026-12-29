import { describe, expect, it } from "vitest";

import {
  chargesDisplay,
  clampCharges,
  parseChargeText,
  parseMaxValue,
} from "../../src/core/itemCharges";

describe("parseChargeText", () => {
  it("находит заряды по глаголам", () => {
    expect(parseChargeText("Предмет имеет 5 зарядов")).toEqual([true, 5]);
    expect(parseChargeText("Содержит 10 зарядов")).toEqual([true, 10]);
    expect(parseChargeText("Обладает 3 зарядами")).toEqual([true, 3]);
  });
  it("находит заряды по конструкции «в палочке 7 зарядов»", () => {
    expect(parseChargeText("В палочке 7 зарядов")).toEqual([true, 7]);
  });
  it("находит максимум из «Заряды: 7»", () => {
    expect(parseChargeText("Заряды: 7")).toEqual([true, 7]);
  });
  it("находит максимум из «Максимальное количество зарядов: 7»", () => {
    expect(parseChargeText("Максимальное количество зарядов: 7")).toEqual([
      true,
      7,
    ]);
  });
  it("не находит заряды при отрицании", () => {
    expect(parseChargeText("Предмет не имеет зарядов")).toEqual([false, 0]);
    expect(parseChargeText("Без зарядов")).toEqual([false, 0]);
  });
  it("пустой текст без зарядов", () => {
    expect(parseChargeText("")).toEqual([false, 0]);
    expect(parseChargeText("Просто описание предмета")).toEqual([false, 0]);
  });
});

describe("clampCharges / chargesDisplay", () => {
  it("ограничивает диапазон", () => {
    expect(clampCharges(150)).toBe(99);
    expect(clampCharges(3, 7)).toBe(3);
    expect(clampCharges(10, 7)).toBe(7);
    expect(clampCharges(-1, 7)).toBe(0);
  });
  it("форматирует счётчик", () => {
    expect(chargesDisplay(3, 7)).toBe("3/7");
    expect(chargesDisplay(3, 0)).toBe("3");
  });
});

describe("parseMaxValue", () => {
  it("разбирает значения", () => {
    expect(parseMaxValue("")).toBe(0);
    expect(parseMaxValue("0")).toBe(0);
    expect(parseMaxValue("7")).toBe(7);
    expect(parseMaxValue("99")).toBe(99);
    expect(parseMaxValue("100")).toBeNull();
    expect(parseMaxValue("abc")).toBeNull();
  });
});
