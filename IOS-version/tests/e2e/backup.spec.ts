import { readFileSync } from "node:fs";
import { expect, test } from "@playwright/test";
import { clearData, openApp } from "./helpers";

test.beforeEach(async ({ page }) => {
  await clearData(page);
  await openApp(page);
});

test("экспорт резервной копии создаёт валидный JSON-файл", async ({ page }) => {
  // Создать персонажа, чтобы было что экспортировать.
  await page.getByRole("button", { name: "Добавить персонажа" }).click();
  await page.locator(".modal input").fill("Гэндальф");
  await page.locator(".modal").getByRole("button", { name: "Добавить" }).click();
  await expect(page.locator(".content").getByRole("heading", { name: "Гэндальф" })).toBeVisible();

  await page.locator('[aria-label="Настройки"]').click();
  await expect(page.getByText("Резервное копирование")).toBeVisible();

  const [download] = await Promise.all([
    page.waitForEvent("download"),
    page.getByRole("button", { name: "Экспорт резервной копии" }).click(),
  ]);

  expect(download.suggestedFilename()).toMatch(
    /^MagicBook_Backup_\d{4}-\d{2}-\d{2}\.json$/,
  );
  const content = JSON.parse(readFileSync(await download.path(), "utf-8"));
  expect(content.format).toBe("MagicBookBackup");
  expect(content.formatVersion).toBe(1);
  expect(content.data.characters).toHaveLength(1);
  expect(content.data.characters[0].name).toBe("Гэндальф");
});

test("импорт резервной копии восстанавливает данные после подтверждения", async ({ page }) => {
  const backup = {
    format: "MagicBookBackup",
    formatVersion: 1,
    appVersion: "3.5.0",
    createdAt: "2026-12-29T12:00:00.000Z",
    data: {
      version: 2,
      characters: [{ name: "Импортированный", spells: [], items: [] }],
      scenes: [],
    },
  };

  await page.locator('[aria-label="Настройки"]').click();
  const [chooser] = await Promise.all([
    page.waitForEvent("filechooser"),
    page.getByRole("button", { name: "Импорт резервной копии" }).click(),
  ]);
  await chooser.setFiles({
    name: "MagicBook_Backup.json",
    mimeType: "application/json",
    buffer: Buffer.from(JSON.stringify(backup)),
  });

  // Предупреждение о замене данных.
  await expect(page.locator(".modal")).toContainText("заменит текущие данные");
  await page.locator(".modal").getByRole("button", { name: "Восстановить" }).click();

  await expect(page.getByText("Импортированный")).toBeVisible();
});

test("отклонение импорта не меняет данные", async ({ page }) => {
  await page.getByRole("button", { name: "Добавить персонажа" }).click();
  await page.locator(".modal input").fill("Существующий");
  await page.locator(".modal").getByRole("button", { name: "Добавить" }).click();
  await page.locator(".content").getByRole("button", { name: "Назад" }).click();

  const backup = {
    format: "MagicBookBackup",
    formatVersion: 1,
    appVersion: "3.5.0",
    createdAt: "2026-12-29T12:00:00.000Z",
    data: { version: 2, characters: [{ name: "Другой", spells: [], items: [] }], scenes: [] },
  };

  await page.locator('[aria-label="Настройки"]').click();
  const [chooser] = await Promise.all([
    page.waitForEvent("filechooser"),
    page.getByRole("button", { name: "Импорт резервной копии" }).click(),
  ]);
  await chooser.setFiles({
    name: "b.json",
    mimeType: "application/json",
    buffer: Buffer.from(JSON.stringify(backup)),
  });
  // Отмена вместо восстановления.
  await page.locator(".modal").getByRole("button", { name: "Отмена" }).click();

  await expect(page.getByText("Существующий")).toBeVisible();
  await expect(page.getByText("Другой")).toHaveCount(0);
});
