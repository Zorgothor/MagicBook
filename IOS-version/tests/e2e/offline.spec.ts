import { expect, test } from "@playwright/test";
import { clearData, mockDnd, navigateTo, openApp } from "./helpers";

test("данные сохраняются после перезагрузки приложения", async ({ page }) => {
  await clearData(page);
  await openApp(page);

  await page.getByRole("button", { name: "Добавить персонажа" }).click();
  await page.locator(".modal input").fill("Гэндальф");
  await page.locator(".modal").getByRole("button", { name: "Добавить" }).click();
  await expect(page.locator(".content").getByRole("heading", { name: "Гэндальф" })).toBeVisible();
  await page.locator(".content").getByRole("button", { name: "Назад" }).click();

  // Перезагрузка — данные остаются в IndexedDB.
  await page.reload();
  await expect(page.getByText("Гэндальф")).toBeVisible();
});

test("локальные данные доступны без сети, новый каталог — нет", async ({ page }) => {
  await clearData(page);
  await mockDnd(page);
  await openApp(page);

  // Онлайн: создаём персонажа и добавляем заклинание.
  await page.getByRole("button", { name: "Добавить персонажа" }).click();
  await page.locator(".modal input").fill("Гэндальф");
  await page.locator(".modal").getByRole("button", { name: "Добавить" }).click();
  await page.getByRole("button", { name: "Заклинание" }).click();
  await page.locator(".modal").getByRole("button", { name: "Свет · заговор" }).click();
  await page.locator(".modal").getByRole("button", { name: "Добавить в книгу" }).click();
  await expect(page.locator(".content").getByRole("button", { name: "Свет · заговор" })).toBeVisible();
  await page.locator(".content").getByRole("button", { name: "Назад" }).click();

  // Отключаем сеть и снимаем мок каталога.
  await page.unrouteAll();
  await page.context().setOffline(true);

  // Персонаж и заклинание доступны из локального хранилища.
  await page.locator(".content").getByRole("button", { name: /Гэндальф/ }).first().click();
  await expect(page.getByText("Свет · заговор")).toBeVisible();

  // Каталог dnd.su недоступен — показываем ошибку, не блокируя приложение.
  await page.locator(".content").getByRole("button", { name: "Назад" }).click();
  await navigateTo(page, "Бестиарий");
  await expect(page.getByText(/Не удалось загрузить каталог/)).toBeVisible();

  // Возвращаемся — локальные данные на месте.
  await navigateTo(page, "Книга заклинаний");
  await expect(page.getByText("Гэндальф")).toBeVisible();
});
