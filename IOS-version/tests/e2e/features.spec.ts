import { expect, test, type Page } from "@playwright/test";
import { clearData, mockDnd, navigateTo, openApp } from "./helpers";

async function createCharacter(page: Page, name: string): Promise<void> {
  await page.getByRole("button", { name: "Добавить персонажа" }).click();
  await page.locator(".modal input").fill(name);
  await page.locator(".modal").getByRole("button", { name: "Добавить" }).click();
  await expect(page.locator(".content").getByRole("heading", { name })).toBeVisible();
}

async function backToShelf(page: Page): Promise<void> {
  await page.locator(".content").getByRole("button", { name: "Назад" }).click();
  await expect(page.getByRole("button", { name: "Добавить персонажа" })).toBeVisible();
}

async function addSpellToCharacter(page: Page, displayName: string): Promise<void> {
  await page.getByRole("button", { name: "Заклинание" }).click();
  await page.locator(".modal").getByRole("button", { name: displayName }).click();
  await page.locator(".modal").getByRole("button", { name: "Добавить в книгу" }).click();
  await expect(page.locator(".content").getByRole("button", { name: displayName })).toBeVisible();
}

async function openCatalogItem(page: Page, name: string): Promise<void> {
  await navigateTo(page, "Магические предметы");
  await expect(page.locator(".content").getByText(name).first()).toBeVisible();
  await page.locator(".content").getByRole("button", { name: new RegExp(name) }).first().click();
  await expect(page.locator(".modal")).toBeVisible();
}

async function closeModal(page: Page): Promise<void> {
  await page.locator(".modal .modal__close").last().click();
  await page.waitForTimeout(60);
}

test.beforeEach(async ({ page }) => {
  await clearData(page);
  await mockDnd(page);
  await openApp(page);
});

test("общий поиск сохраняет позицию при уменьшении результатов и клавиатуре", async ({ page }) => {
  await createCharacter(page, "Гэндальф");

  // Поиск на странице бестиария.
  await navigateTo(page, "Бестиарий");
  const bestiarySearch = page.getByPlaceholder("Поиск существа…");
  await expect(page.getByText("Манес")).toBeVisible();
  const bestiaryTop = (await bestiarySearch.boundingBox())!.y;
  await bestiarySearch.fill("Манес");
  await expect(page.getByText("Гоблин")).toHaveCount(0);
  expect(Math.abs((await bestiarySearch.boundingBox())!.y - bestiaryTop)).toBeLessThan(1);

  // Поиск на странице магических предметов.
  await navigateTo(page, "Магические предметы");
  const itemSearch = page.locator(".content").getByPlaceholder("Поиск по названию");
  await expect(page.getByText("Абракадабрус")).toBeVisible();
  const itemTop = (await itemSearch.boundingBox())!.y;
  await itemSearch.fill("Абракадабрус");
  await expect(page.getByText("Обычное кольцо")).toHaveCount(0);
  expect(Math.abs((await itemSearch.boundingBox())!.y - itemTop)).toBeLessThan(1);

  // Поиск заклинаний в модальном окне — та же общая шторка с фиксированным верхом.
  await navigateTo(page, "Книга заклинаний");
  await page.getByRole("button", { name: "Заклинание" }).click();
  const modal = page.locator(".modal");
  await expect(modal.getByText("Огненный шар · 3 уровень")).toBeVisible();
  const spellSearch = modal.getByPlaceholder("Поиск заклинания…");
  const spellTop = (await spellSearch.boundingBox())!.y;
  await spellSearch.fill("Огненный");
  await expect(modal.getByText("Огненный шар · 3 уровень")).toBeVisible();
  await expect(modal.getByText("Свет · заговор")).toHaveCount(0);
  const reducedTop = (await spellSearch.boundingBox())!.y;
  expect(Math.abs(reducedTop - spellTop)).toBeLessThan(1);

  // Имитируем открытие экранной клавиатуры: visual viewport становится ниже.
  await page.setViewportSize({ width: 390, height: 500 });
  await page.waitForTimeout(80);
  const afterKeyboard = (await spellSearch.boundingBox())!.y;
  expect(Math.abs(afterKeyboard - spellTop)).toBeLessThan(2);
  const modalBox = (await modal.boundingBox())!;
  expect(modalBox.y).toBeGreaterThanOrEqual(0);
  expect(modalBox.height).toBeLessThanOrEqual(500);

  // Возврат исходного запроса не должен сдвигать поиск.
  await spellSearch.fill("");
  await expect(modal.getByText("Свет · заговор")).toBeVisible();
  expect(Math.abs((await spellSearch.boundingBox())!.y - spellTop)).toBeLessThan(2);
});

test("ссылки из описаний и цепочка переходов восстанавливают контекст", async ({ page }) => {
  await createCharacter(page, "Гэндальф");
  await addSpellToCharacter(page, "Призыв высшего демона · 5 уровень");

  // Персонаж → Заклинание.
  await page
    .locator(".content")
    .getByRole("button", { name: "Призыв высшего демона · 5 уровень" })
    .click();
  const modal = page.locator(".modal");
  await expect(modal).toContainText("Подходят");

  // Заклинание → Существо.
  await modal.getByRole("link", { name: "существо" }).click();
  await expect(page.locator(".modal")).toContainText("Демон Манес атакует");
  expect(await page.locator(".modal__title").textContent()).toBe("Манес");

  // Существо → Заклинание.
  await page.locator(".modal").getByRole("link", { name: "Свет" }).click();
  await expect(page.locator(".modal")).toContainText("Предмет светится");
  expect(await page.locator(".modal__title").textContent()).toBe("Свет");

  // Закрытие заклинания возвращает карточку существа.
  await closeModal(page);
  await expect(page.locator(".modal")).toContainText("Демон Манес атакует");
  expect(await page.locator(".modal__title").textContent()).toBe("Манес");

  // Закрытие существа возвращает исходное заклинание на листе персонажа.
  await closeModal(page);
  await expect(page.locator(".modal")).toContainText("Подходят");
  expect(await page.locator(".modal__title").textContent()).toBe("Призыв высшего демона");
  await expect(page.locator(".content").getByRole("heading", { name: "Гэндальф" })).toBeVisible();

  // Закрытие заклинания оставляет пользователя в разделе персонажа.
  await closeModal(page);
  await expect(page.locator(".modal")).toHaveCount(0);
  await expect(page.locator(".content").getByRole("heading", { name: "Гэндальф" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Призыв высшего демона · 5 уровень" })).toBeVisible();
});

test("ссылки из магических предметов открывают заклинания и существ", async ({ page }) => {
  await createCharacter(page, "Гэндальф");
  await openCatalogItem(page, "Абракадабрус");
  const modal = page.locator(".modal");
  await expect(modal).toContainText("Палочка имеет 7 зарядов");

  // Предмет → Заклинание.
  await modal.getByRole("link", { name: "Огненный шар" }).click();
  await expect(page.locator(".modal")).toContainText("Яркий луч");
  await closeModal(page);
  await expect(page.locator(".modal")).toContainText("Палочка имеет 7 зарядов");

  // Предмет → Существо.
  await page.locator(".modal").getByRole("link", { name: "Манес" }).click();
  await expect(page.locator(".modal")).toContainText("Демон Манес атакует");

  // Существо → Предмет.
  await page.locator(".modal").getByRole("link", { name: "Абракадабрус" }).click();
  await expect(page.locator(".modal")).toContainText("Палочка имеет 7 зарядов");
  await closeModal(page);
  await expect(page.locator(".modal")).toContainText("Демон Манес атакует");

  await closeModal(page);
  await expect(page.locator(".modal")).toContainText("Палочка имеет 7 зарядов");
  await closeModal(page);
  await expect(page.locator(".modal")).toHaveCount(0);
});

test("ссылка на фильтр бестиария применяет фильтры и восстанавливает заклинание", async ({ page }) => {
  await createCharacter(page, "Гэндальф");
  await addSpellToCharacter(page, "Призыв высшего демона · 5 уровень");
  await page
    .locator(".content")
    .getByRole("button", { name: "Призыв высшего демона · 5 уровень" })
    .click();
  await expect(page.locator(".modal")).toContainText("Подходят");

  await page
    .locator(".modal")
    .getByRole("link", { name: "демоны 5 или ниже" })
    .click();

  await expect(page.getByRole("heading", { name: "Бестиарий" })).toBeVisible();
  await expect(page.locator(".content").getByText("Манес")).toBeVisible();
  await expect(page.locator(".content").getByText("Высший демон")).toBeVisible();
  await expect(page.locator(".content").getByText("Гоблин")).toHaveCount(0);
  await page.locator(".content").getByRole("button", { name: "Фильтры" }).click();
  await expect(page.getByRole("button", { name: "Вид" })).toHaveText("Исчадие");
  await expect(page.getByRole("button", { name: "Размер" })).toHaveText("Средний");
  await expect(page.getByRole("button", { name: "CR", exact: true })).toHaveText("Выбрано: 2");
  await expect(page.locator(".content")).toContainText("Учтены дополнительные условия сайта");

  // Существо из отфильтрованного списка → закрытие возвращает открытое заклинание.
  await page.locator(".content").getByRole("button", { name: /Высший демон/ }).click();
  await expect(page.locator(".modal")).toContainText("Высший демон атакует");
  await closeModal(page);
  await expect(page.locator(".modal")).toContainText("Подходят");
  await expect(page.locator(".content").getByRole("heading", { name: "Гэндальф" })).toBeVisible();
});

test("изменение редкости не открывает одновременно описание предмета", async ({ page }) => {
  await createCharacter(page, "Гэндальф");
  await openCatalogItem(page, "Кольцо переменной редкости");
  await expect(page.locator(".modal")).toContainText("Варианты");
  await page.locator(".modal").getByRole("button", { name: "Выдать персонажу" }).click();

  await navigateTo(page, "Книга заклинаний");
  await page.getByRole("button", { name: "Магические предметы" }).click();
  const picker = page.getByRole("button", { name: "Редкость: выберите" });
  await expect(picker).toBeVisible();
  await picker.click();

  await expect(page.locator(".modal")).toHaveCount(1);
  await expect(page.locator(".modal .modal__title")).toHaveText("Редкость предмета");
  await expect(page.locator(".modal")).not.toContainText("Варианты");
  await page.locator(".modal").getByRole("button", { name: "Редкий" }).click();
  await expect(page.locator(".modal")).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Редкость: Редкий" })).toBeVisible();
  await expect(page.locator(".modal")).toHaveCount(0);

  // Обычный клик по карточке по-прежнему открывает описание.
  await page.locator(".content").getByRole("button", { name: /Кольцо переменной редкости/ }).click();
  await expect(page.locator(".modal")).toContainText("Варианты");
});

test("заряды: модальное окно, максимум/текущее, переключатель и сохранение", async ({ page }) => {
  await createCharacter(page, "Гэндальф");
  await openCatalogItem(page, "Абракадабрус");
  await page.locator(".modal").getByRole("button", { name: "Выдать персонажу" }).click();
  await openCatalogItem(page, "Обычное кольцо");
  await page.locator(".modal").getByRole("button", { name: "Выдать персонажу" }).click();

  await navigateTo(page, "Книга заклинаний");
  await page.getByRole("button", { name: "Магические предметы" }).click();
  await expect(page.getByText("0/7")).toBeVisible();

  // Кнопка управления наличием зарядов находится в описании экземпляра.
  await page.locator(".content").getByRole("button", { name: /Абракадабрус/ }).click();
  await expect(page.locator(".modal").getByRole("button", { name: "Удалить заряды" })).toBeVisible();
  await closeModal(page);

  // Модалка зарядов редактирует максимум и текущее, без удаления блока зарядов.
  await page.getByRole("button", { name: "Заряды" }).click();
  const modal = page.locator(".modal");
  await expect(modal).toContainText("Максимум зарядов: 7");
  await expect(modal.getByRole("button", { name: "Удалить заряды" })).toHaveCount(0);
  await expect(modal.getByRole("button", { name: "Добавить заряды" })).toHaveCount(0);
  const maxInput = modal.getByLabel("Максимум зарядов");
  const currentInput = modal.getByLabel("Текущее количество зарядов");
  await expect(maxInput).toHaveValue("7");
  await expect(currentInput).toHaveValue("0");
  await modal.getByRole("button", { name: "+" }).click();
  await modal.getByRole("button", { name: "+" }).click();
  await expect(currentInput).toHaveValue("2");
  await expect(modal).toContainText("2/7");

  await maxInput.fill("5");
  await expect(modal).toContainText("Максимум зарядов: 5");
  await currentInput.fill("7");
  await expect(modal).toContainText("Не более 5 зарядов");
  await currentInput.fill("5");
  await expect(modal).toContainText("5/5");
  await modal.getByRole("button", { name: "Сохранить" }).click();
  await expect(page.locator(".modal")).toHaveCount(0);
  await expect(page.getByText("5/5")).toBeVisible();

  // Повторное открытие показывает актуальные значения.
  await page.getByRole("button", { name: "Заряды" }).click();
  await expect(page.locator(".modal").getByLabel("Максимум зарядов")).toHaveValue("5");
  await expect(page.locator(".modal").getByLabel("Текущее количество зарядов")).toHaveValue("5");
  await expect(page.locator(".modal")).toContainText("Максимум зарядов: 5");
  await page.locator(".modal").getByRole("button", { name: "Сохранить" }).click();

  // Перезагрузка сохраняет максимум и текущее.
  await page.reload();
  await page.getByRole("button", { name: /Гэндальф/ }).first().click();
  await page.getByRole("button", { name: "Магические предметы" }).click();
  await expect(page.getByText("5/5")).toBeVisible();

  // Отключаем наличие зарядов у палочки — счётчик исчезает.
  await page.locator(".content").getByRole("button", { name: /Абракадабрус/ }).click();
  await page.locator(".modal").getByRole("button", { name: "Удалить заряды" }).click();
  await expect(page.locator(".modal").getByRole("button", { name: "Добавить заряды" })).toBeVisible();
  await closeModal(page);
  await expect(page.getByRole("button", { name: "Заряды" })).toHaveCount(0);

  // Включаем заряды у обычного кольца — появляется счётчик 0.
  await page.locator(".content").getByRole("button", { name: /Обычное кольцо/ }).click();
  await page.locator(".modal").getByRole("button", { name: "Добавить заряды" }).click();
  await expect(page.locator(".modal").getByRole("button", { name: "Удалить заряды" })).toBeVisible();
  await closeModal(page);
  await expect(page.getByRole("button", { name: "Заряды" })).toHaveText("0");

  // Неизвестный максимум: окно зарядов позволяет его задать.
  await page.getByRole("button", { name: "Заряды" }).click();
  await expect(page.locator(".modal")).toContainText("Максимум зарядов не указан");
  await page.locator(".modal").getByRole("button", { name: "+" }).click();
  await page.locator(".modal").getByLabel("Максимум зарядов").fill("4");
  await expect(page.locator(".modal")).toContainText("Максимум зарядов: 4");
  await page.locator(".modal").getByRole("button", { name: "Сохранить" }).click();
  await expect(page.getByRole("button", { name: "Заряды" })).toHaveText("1/4");
});

test("выдача предмета даёт выбрать персонажа и объясняет отсутствие персонажей", async ({ page }) => {
  // Нет персонажей — понятное объяснение.
  await openCatalogItem(page, "Абракадабрус");
  await page.locator(".modal").getByRole("button", { name: "Выдать персонажу" }).click();
  await expect(page.locator(".modal")).toContainText("Сначала создайте персонажа");
  await page.locator(".modal").getByRole("button", { name: "Понятно" }).click();

  // Два персонажа — выбор, а не автоматическая выдача первому.
  await navigateTo(page, "Книга заклинаний");
  await createCharacter(page, "Арагорн");
  await backToShelf(page);
  await createCharacter(page, "Гэндальф");
  await backToShelf(page);

  await openCatalogItem(page, "Абракадабрус");
  await page.locator(".modal").getByRole("button", { name: "Выдать персонажу" }).click();
  const chooser = page.locator(".modal");
  await expect(chooser).toContainText("Кому выдать предмет?");
  await expect(chooser.getByRole("button", { name: "Арагорн" })).toBeVisible();
  await chooser.getByRole("button", { name: "Гэндальф" }).click();

  await navigateTo(page, "Книга заклинаний");
  await page.locator(".content").getByRole("button", { name: /Гэндальф/ }).click();
  await page.getByRole("button", { name: "Магические предметы" }).click();
  await expect(page.getByText("Абракадабрус")).toBeVisible();

  await page.getByRole("button", { name: "Назад" }).click();
  await page.locator(".content").getByRole("button", { name: /Арагорн/ }).click();
  await page.getByRole("button", { name: "Магические предметы" }).click();
  await expect(page.getByText("Абракадабрус")).toHaveCount(0);
});
