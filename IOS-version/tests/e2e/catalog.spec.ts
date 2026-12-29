import { expect, test } from "@playwright/test";
import { clearData, mockDnd, navigateTo, openApp } from "./helpers";

async function createCharacter(page: import("@playwright/test").Page, name: string) {
  await page.getByRole("button", { name: "Добавить персонажа" }).click();
  await page.locator(".modal input").fill(name);
  await page.locator(".modal").getByRole("button", { name: "Добавить" }).click();
  await expect(page.locator(".content").getByRole("heading", { name })).toBeVisible();
}

test.beforeEach(async ({ page }) => {
  await clearData(page);
  await mockDnd(page);
  await openApp(page);
});

test("добавление, просмотр и удаление заклинания", async ({ page }) => {
  await createCharacter(page, "Гэндальф");

  await page.getByRole("button", { name: "Заклинание" }).click();
  await expect(page.getByText("Огненный шар · 3 уровень")).toBeVisible();
  await expect(page.getByText("Свет · заговор")).toBeVisible();

  await page.locator(".modal").getByRole("button", { name: "Огненный шар · 3 уровень" }).click();
  await page.locator(".modal").getByRole("button", { name: "Добавить в книгу" }).click();
  // Заклинание появилось в списке персонажа.
  await expect(page.locator(".content").getByRole("button", { name: "Огненный шар · 3 уровень" })).toBeVisible();

  // Открыть описание — в нём есть интерактивные кости «8к6».
  await page.locator(".content").getByRole("button", { name: "Огненный шар · 3 уровень" }).click();
  await expect(page.locator(".modal")).toContainText("Яркий луч");
  const dice = page.locator(".modal .dice", { hasText: "8к6" });
  await expect(dice).toBeVisible();
  await dice.click();
  await expect(dice).toContainText("→");

  // Закрыть описание и удалить заклинание.
  await page.locator(".modal").getByRole("button", { name: "Закрыть" }).click();
  await page.locator(".content").getByRole("button", { name: "Удалить заклинание" }).click();
  await page.locator(".modal").getByRole("button", { name: "Удалить" }).click();
  await expect(page.getByText("Ничего не найдено")).toBeVisible();
});

test("добавление магического предмета персонажу и изменение зарядов", async ({ page }) => {
  await createCharacter(page, "Гэндальф");

  await navigateTo(page, "Магические предметы");
  await expect(page.getByText("Абракадабрус")).toBeVisible();

  await page.locator(".content").getByRole("button", { name: /Абракадабрус/ }).first().click();
  await expect(page.locator(".modal")).toContainText("Палочка имеет 7 зарядов");

  // Выдать персонажу (один персонаж — выдаётся сразу).
  await page.locator(".modal").getByRole("button", { name: "Выдать персонажу" }).click();

  // Вернуться к персонажу и открыть предметы.
  await navigateTo(page, "Книга заклинаний");
  await page.getByRole("button", { name: "Магические предметы" }).click();
  await expect(page.getByText("Абракадабрус")).toBeVisible();
  await expect(page.getByText("0/7")).toBeVisible();

  // Открыть заряды и увеличить.
  await page.getByRole("button", { name: "Заряды" }).click();
  await page.locator(".modal").getByRole("button", { name: "+" }).click();
  await expect(page.locator(".modal")).toContainText("1/7");
});
