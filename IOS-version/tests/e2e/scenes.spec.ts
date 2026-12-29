import { expect, test } from "@playwright/test";
import { clearData, mockDnd, navigateTo, openApp } from "./helpers";

test.beforeEach(async ({ page }) => {
  await clearData(page);
  await mockDnd(page);
  await openApp(page);
});

test("создание сцены, участники, HP, инициатива, переименование и удаление", async ({ page }) => {
  await navigateTo(page, "Инструменты Мастера");
  await expect(page.getByRole("heading", { name: "Инструменты Мастера" })).toBeVisible();

  // Открыть список боевых сцен
  await page.locator(".btn", { hasText: "Боевые сцены" }).click();

  // Создать сцену
  await page.getByRole("button", { name: "Создать боевую сцену" }).click();
  await page.locator(".modal input").fill("Бой");
  await page.locator(".modal").getByRole("button", { name: "Создать" }).click();
  await expect(page.locator(".content").getByRole("heading", { name: "Бой" })).toBeVisible();

  // Добавить игрока (имя + HP) одной формой
  await page.getByRole("button", { name: "Добавить игрока" }).click();
  await page.locator(".modal").getByLabel("Имя игрока").fill("Арагорн");
  await page.locator(".modal").getByLabel("Максимальное HP").fill("45");
  await page.locator(".modal").getByRole("button", { name: "Добавить" }).click();
  await expect(page.getByText("45/45 HP")).toBeVisible();

  // Добавить существо из бестиария (режим выбора, как в Android)
  await page.getByRole("button", { name: "Добавить существо" }).click();
  await expect(page.getByRole("heading", { name: "Бестиарий" })).toBeVisible();
  await expect(page.getByText("Выберите существо для боевой сцены")).toBeVisible();
  await page.locator(".content").getByRole("button", { name: /Манес/ }).first().click();
  await expect(page.locator(".content").getByRole("heading", { name: "Бой" })).toBeVisible();

  // Участников теперь двое
  await expect(page.getByText("Манес")).toBeVisible();

  // Нанести урон игроку через HP-диалог
  await page.locator(".participant", { hasText: "Арагорн" }).getByRole("button", { name: /HP/ }).click();
  await page.locator(".modal").getByLabel("Количество HP").fill("1");
  await page.locator(".modal").getByRole("button", { name: "Урон" }).click();
  await expect(page.locator(".content")).toContainText("44/45 HP");

  // Установить инициативу игроку через поле участника
  const initInput = page.locator(".participant", { hasText: "Арагорн" }).locator(".participant__init");
  await initInput.fill("20");
  await initInput.press("Tab");

  // Переименование сцены
  await page.locator('[aria-label="Изменить название сцены"]').click();
  await page.locator(".modal input").fill("Засада");
  await page.locator(".modal").getByRole("button", { name: "Сохранить" }).click();
  await expect(page.locator(".content").getByRole("heading", { name: "Засада" })).toBeVisible();

  // Удаление сцены с подтверждением
  await page.locator(".content").getByRole("button", { name: "Удалить сцену" }).click();
  await page.locator(".modal").getByRole("button", { name: "Удалить" }).click();
  await expect(page.getByText("Сцен пока нет.")).toBeVisible();
});
