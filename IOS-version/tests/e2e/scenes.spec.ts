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

  // Добавить игрока (имя + HP)
  await page.getByRole("button", { name: "Добавить игрока" }).click();
  await page.locator(".modal input").fill("Арагорн");
  await page.locator(".modal").getByRole("button", { name: "ОК" }).click();
  await page.locator(".modal input").fill("45");
  await page.locator(".modal").getByRole("button", { name: "Добавить" }).click();
  await expect(page.getByText("45/45 HP")).toBeVisible();

  // Добавить существо из бестиария
  await page.getByRole("button", { name: "Добавить существо" }).click();
  await expect(page.getByText("Манес")).toBeVisible();
  await page.locator(".modal").getByRole("button", { name: "Манес" }).click();

  // Участников теперь двое
  await expect(page.getByText("Манес")).toBeVisible();

  // Нанести урон игроку через HP-диалог
  await page.locator(".participant", { hasText: "Арагорн" }).getByRole("button", { name: /HP/ }).click();
  await page.locator(".modal").getByRole("button", { name: "−1" }).click();
  await expect(page.locator(".modal")).toContainText("44/45 HP");
  await page.locator(".modal").getByRole("button", { name: "Закрыть" }).click();

  // Установить инициативу игроку через HP-диалог
  await page.locator(".participant", { hasText: "Арагорн" }).getByRole("button", { name: /HP/ }).click();
  await page.locator(".modal").getByRole("button", { name: "Инициатива" }).click();
  await page.locator(".modal input").fill("20");
  await page.locator(".modal").getByRole("button", { name: "ОК" }).click();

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
