import { expect, test } from "@playwright/test";
import { clearData, navigateTo, openApp } from "./helpers";

test.beforeEach(async ({ page }) => {
  await clearData(page);
  await openApp(page);
});

test("запуск приложения и навигация между разделами", async ({ page }) => {
  await expect(page.getByText("MagicBook")).toBeVisible();

  await navigateTo(page, "Бестиарий");
  await expect(page.getByRole("heading", { name: "Бестиарий" })).toBeVisible();

  await navigateTo(page, "Магические предметы");
  await expect(page.getByRole("heading", { name: "Магические предметы" })).toBeVisible();

  await navigateTo(page, "Инструменты Мастера");
  await expect(page.getByRole("heading", { name: "Инструменты Мастера" })).toBeVisible();
});

test("создание, переименование и удаление персонажа", async ({ page }) => {
  // Создание
  await page.getByRole("button", { name: "Добавить персонажа" }).click();
  await page.locator(".modal input").fill("Гэндальф");
  await page.locator(".modal").getByRole("button", { name: "Добавить" }).click();
  await expect(page.locator(".content").getByRole("heading", { name: "Гэндальф" })).toBeVisible();

  // Назад на полку — персонаж в списке
  await page.locator(".content").getByRole("button", { name: "Назад" }).click();
  await expect(page.getByText("Гэндальф")).toBeVisible();

  // Открыть и переименовать
  await page.locator(".content").getByRole("button", { name: /Гэндальф/ }).first().click();
  await page.locator('[aria-label="Изменить имя персонажа"]').click();
  await page.locator(".modal input").fill("Митрандир");
  await page.locator(".modal").getByRole("button", { name: "Сохранить" }).click();
  await expect(page.locator(".content").getByRole("heading", { name: "Митрандир" })).toBeVisible();

  // Удаление с подтверждением
  await page.locator(".content").getByRole("button", { name: "Удалить персонажа" }).click();
  await page.locator(".modal").getByRole("button", { name: "Удалить" }).click();
  await expect(page.getByText("Полка пока пуста.")).toBeVisible();
});
