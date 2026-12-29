import { beforeEach, describe, expect, it } from "vitest";

import { App } from "../../src/app/app";
import { Store } from "../../src/core/store";

beforeEach(() => {
  document.body.innerHTML = '<div id="app"></div>';
});

describe("Оболочка приложения", () => {
  it("отрисовывает шапку и раздел, меню содержит 4 раздела", () => {
    const store = new Store();
    store.createCharacter("Герой");
    new App(store);

    const appRoot = document.querySelector("#app");
    expect(appRoot).not.toBeNull();
    expect(appRoot!.querySelector(".header")).not.toBeNull();
    expect(appRoot!.querySelector(".content")).not.toBeNull();

    // Меню разделов открывается по кнопке «Разделы».
    const menuButton = appRoot!.querySelector<HTMLButtonElement>('[aria-label="Разделы"]');
    expect(menuButton).not.toBeNull();
    menuButton!.click();
    const chips = document.querySelectorAll(".nav-chip");
    expect(chips).toHaveLength(4);
  });

  it("переключает разделы через меню", () => {
    const app = new App(new Store());
    const menuButton = document.querySelector<HTMLButtonElement>('[aria-label="Разделы"]');
    menuButton!.click();
    const chips = Array.from(document.querySelectorAll<HTMLButtonElement>(".nav-chip"));
    const dmChip = chips.find((c) => c.textContent?.includes("Инструменты"));
    dmChip!.click();
    expect(app.current).toBe("dm-tools");
  });

  it("открывает модальное окно настроек с кнопками резервного копирования", () => {
    const app = new App(new Store());
    app.openSettings();
    const modal = document.querySelector(".modal");
    expect(modal).not.toBeNull();
    const text = modal!.textContent ?? "";
    expect(text).toContain("Резервное копирование");
    expect(text).toContain("Экспорт резервной копии");
    expect(text).toContain("Импорт резервной копии");
  });
});
