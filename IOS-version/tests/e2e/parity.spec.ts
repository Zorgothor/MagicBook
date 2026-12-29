import { expect, test, type Page } from "@playwright/test";
import { clearData, mockDnd, navigateTo, openApp } from "./helpers";

async function createCharacter(page: Page, name: string): Promise<void> {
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

test("поиск заклинаний: фильтры по уровню, предпросмотр и отметка о добавлении", async ({ page }) => {
  await createCharacter(page, "Гэндальф");
  await page.getByRole("button", { name: "Заклинание" }).click();
  const modal = page.locator(".modal").last();
  await expect(modal).toContainText("Загружено заклинаний: 3");
  await expect(modal.getByRole("button", { name: "Огненный шар · 3 уровень" })).toBeVisible();

  await modal.getByRole("button", { name: "Фильтры" }).click();
  await modal.getByRole("button", { name: "5 уровень", exact: true }).click();
  await expect(modal).toContainText("Показано заклинаний: 1");
  await expect(modal.getByRole("button", { name: "Свет · заговор" })).toHaveCount(0);

  await modal.getByRole("button", { name: "Призыв высшего демона · 5 уровень" }).click();
  const preview = page.locator(".modal").last();
  await expect(preview).toContainText("Подходят");
  await preview.getByRole("button", { name: "Добавить в книгу" }).click();
  await expect(page.locator(".content").getByRole("button", { name: "Призыв высшего демона · 5 уровень" })).toBeVisible();

  // Повторное открытие: заклинание уже добавлено.
  await page.getByRole("button", { name: "Заклинание", exact: true }).click();
  const reopened = page.locator(".modal").last();
  await expect(reopened).toContainText("Показано заклинаний: 1");
  await reopened.getByRole("button", { name: "Призыв высшего демона · 5 уровень" }).click();
  const duplicate = page.locator(".modal").last();
  await expect(duplicate).toContainText("Заклинание уже добавлено");
  await expect(duplicate.getByRole("button", { name: "Добавить в книгу" })).toHaveCount(0);
  await duplicate.locator(".modal__close").click();
  await reopened.getByRole("button", { name: "Сбросить", exact: true }).click();
  await reopened.getByRole("searchbox").fill("огненный");
  await expect(reopened).toContainText("Найдено: 1");
  await reopened.locator(".modal__close").click();
});

test("ссылка на фильтр бестиария из предпросмотра заклинания открывает бестиарий", async ({ page }) => {
  await createCharacter(page, "Гэндальф");
  await page.getByRole("button", { name: "Заклинание", exact: true }).click();
  const searchModal = page.locator(".modal").last();
  await searchModal.getByRole("button", { name: "Призыв высшего демона · 5 уровень" }).click();
  const preview = page.locator(".modal").last();
  await expect(preview).toContainText("5 или ниже");
  await preview.getByRole("link", { name: "5 или ниже" }).click();

  await expect(page.locator(".modal")).toHaveCount(0);
  await expect(page.getByRole("heading", { name: "Бестиарий" })).toBeVisible();
  await expect(page.locator(".content").getByText("Манес")).toBeVisible();
  await expect(page.locator(".content").getByText("Высший демон")).toBeVisible();
  await expect(page.locator(".content").getByText("Гоблин")).toHaveCount(0);
});

test("бестиарий: мультивыбор фильтров, сброс, обновление и кэш при офлайне", async ({ page }) => {
  await navigateTo(page, "Бестиарий");
  await expect(page.locator(".content").getByText("Манес")).toBeVisible();
  await expect(page.locator(".content")).toContainText("Существ: 3");

  await page.locator(".content").getByRole("button", { name: "Фильтры" }).click();
  await page.locator(".content").getByRole("button", { name: "CR", exact: true }).click();
  const crModal = page.locator(".modal").last();
  await crModal.getByRole("button", { name: "CR 1/4", exact: true }).click();
  await expect(crModal).toBeVisible();
  await crModal.getByRole("button", { name: "Готово" }).click();
  await expect(page.locator(".content")).toContainText("Найдено: 2 из 3");
  await expect(page.locator(".content").getByText("Высший демон")).toHaveCount(0);

  await page.locator(".content").getByRole("button", { name: "Вид", exact: true }).click();
  await page.locator(".modal").last().getByRole("button", { name: "Исчадие", exact: true }).click();
  await page.locator(".modal").last().getByRole("button", { name: "Готово" }).click();
  await expect(page.locator(".content")).toContainText("Найдено: 1 из 3");

  await page.locator(".filter-meta").getByRole("button", { name: "Сбросить" }).click();
  await expect(page.locator(".content")).toContainText("Существ: 3");

  // Офлайн-обновление сохраняет кэшированный список.
  await page.unrouteAll();
  await page.context().setOffline(true);
  await page.locator(".filter-meta").getByRole("button", { name: "Обновить" }).click();
  await expect(page.locator(".content")).toContainText("Не удалось подключиться к dnd.su");
  await expect(page.locator(".content").getByText("Манес")).toBeVisible();
  await page.context().setOffline(false);
});

test("каталог предметов: мультифильтры, счётчик, быстрая выдача и баннер персонажа", async ({ page }) => {
  await createCharacter(page, "Гэндальф");
  await navigateTo(page, "Магические предметы");
  await expect(page.locator(".content")).toContainText("Предметов: 4");
  await page.locator(".content").getByRole("button", { name: "Фильтры" }).click();
  await page.locator(".content").getByRole("button", { name: "Тип", exact: true }).click();
  const typeModal = page.locator(".modal").last();
  await typeModal.getByRole("button", { name: "Кольцо", exact: true }).click();
  await expect(typeModal).toBeVisible();
  await typeModal.getByRole("button", { name: "Готово" }).click();
  await expect(page.locator(".content")).toContainText("Найдено: 2 из 4");
  await expect(page.locator(".content").getByText("Абракадабрус")).toHaveCount(0);

  await page.locator(".content").getByRole("button", { name: "Редкость", exact: true }).click();
  const rarityModal = page.locator(".modal").last();
  await rarityModal.getByRole("button", { name: "Обычный", exact: true }).click();
  await rarityModal.getByRole("button", { name: "Готово" }).click();
  await expect(page.locator(".content")).toContainText("Найдено: 1 из 4");
  await expect(page.locator(".content").getByText("Обычное кольцо")).toBeVisible();

  await page.locator(".filter-meta").getByRole("button", { name: "Сбросить" }).click();
  await expect(page.locator(".content")).toContainText("Предметов: 4");

  // Быстрая кнопка «+» в строке каталога выдаёт предмет.
  const row = page.locator(".content li.row", { hasText: "Абракадабрус" });
  await row.getByRole("button", { name: "Добавить предмет" }).click();
  await navigateTo(page, "Книга заклинаний");
  await page.getByRole("button", { name: "Магические предметы" }).click();
  await expect(page.locator(".content").getByText("Абракадабрус")).toBeVisible();

  // Переход из персонажа в каталог показывает баннер возврата.
  await page.getByRole("button", { name: "Добавить предмет" }).click();
  await expect(page.locator(".content")).toContainText("Выбор предмета для персонажа «Гэндальф»");
  await page.locator(".content").getByRole("button", { name: "Вернуться к предметам персонажа" }).click();
  await expect(page.locator(".content").getByRole("heading", { name: "Гэндальф" })).toBeVisible();
});

test("тип «Зелье» отображается в фильтре предметов персонажа", async ({ page }) => {
  await createCharacter(page, "Гэндальф");
  await navigateTo(page, "Магические предметы");
  await expect(page.locator(".content").getByText("Зелье лечения")).toBeVisible();
  const potionRow = page.locator(".content li.row", { hasText: "Зелье лечения" });
  await potionRow.getByRole("button", { name: "Добавить предмет" }).click();

  await navigateTo(page, "Книга заклинаний");
  await page.getByRole("button", { name: "Магические предметы" }).click();
  await expect(page.locator(".content").getByText("Зелье лечения")).toBeVisible();
  await page.locator(".content").getByRole("button", { name: "Тип", exact: true }).click();
  const modal = page.locator(".modal").last();
  await expect(modal.getByRole("button", { name: "Зелье", exact: true })).toBeVisible();
  await modal.getByRole("button", { name: "Зелье", exact: true }).click();
  await modal.getByRole("button", { name: "Готово" }).click();
  await expect(page.locator(".content").getByText("Зелье лечения")).toBeVisible();
});

test("предметы персонажа: сворачивание фильтров, сброс и пустое состояние", async ({ page }) => {
  await createCharacter(page, "Гэндальф");
  await page.getByRole("button", { name: "Магические предметы" }).click();
  await expect(page.locator(".content")).toContainText("У персонажа пока нет магических предметов");

  await page.getByRole("button", { name: "Добавить предмет" }).click();
  const row = page.locator(".content li.row", { hasText: "Абракадабрус" });
  await row.getByRole("button", { name: "Добавить предмет" }).click();
  await expect(page.locator(".content").getByText("Абракадабрус")).toBeVisible();

  const panel = page.locator(".content .filter-bar--columns");
  await expect(panel).toBeVisible();
  await page.locator(".content").getByRole("button", { name: "Фильтры", exact: true }).click();
  await expect(panel).toBeHidden();
  await page.locator(".content").getByRole("button", { name: "Фильтры", exact: true }).click();
  await expect(panel).toBeVisible();
});

test("инструменты мастера: валидация игрока, урон/лечение и инициатива", async ({ page }) => {
  await navigateTo(page, "Инструменты Мастера");
  await expect(page.locator(".content")).toContainText("Подсказка Мастера");
  await page.locator(".btn", { hasText: "Боевые сцены" }).click();
  await page.getByRole("button", { name: "Создать боевую сцену" }).click();
  await page.locator(".modal input").fill("Бой");
  await page.locator(".modal").getByRole("button", { name: "Создать" }).click();

  await page.getByRole("button", { name: "Добавить игрока" }).click();
  await page.locator(".modal").getByRole("button", { name: "Добавить" }).click();
  await expect(page.locator(".modal")).toContainText("Введите имя игрока");
  await page.locator(".modal").getByLabel("Имя игрока").fill("Арагорн");
  await page.locator(".modal").getByLabel("Максимальное HP").fill("0");
  await page.locator(".modal").getByRole("button", { name: "Добавить" }).click();
  await expect(page.locator(".modal")).toContainText("Введите положительное целое HP");
  await page.locator(".modal").getByLabel("Максимальное HP").fill("45");
  await page.locator(".modal").getByRole("button", { name: "Добавить" }).click();
  await expect(page.locator(".content")).toContainText("45/45 HP");

  await page.locator(".participant", { hasText: "Арагорн" }).getByRole("button", { name: /HP/ }).click();
  await page.locator(".modal").getByLabel("Количество HP").fill("5");
  await page.locator(".modal").getByRole("button", { name: "Урон" }).click();
  await expect(page.locator(".content")).toContainText("40/45 HP");

  await page.locator(".participant", { hasText: "Арагорн" }).getByRole("button", { name: /HP/ }).click();
  await page.locator(".modal").getByLabel("Количество HP").fill("3");
  await page.locator(".modal").getByRole("button", { name: "Лечение" }).click();
  await expect(page.locator(".content")).toContainText("43/45 HP");

  await page.getByRole("button", { name: "Показать порядок инициативы" }).click();
  const initInput = page.locator(".participant", { hasText: "Арагорн" }).locator(".participant__init");
  await initInput.fill("10");
  await initInput.press("Tab");
  await expect(page.locator(".initiative-block")).toContainText("Арагорн");
  await page.locator(".initiative-block").click();
  const combined = page.locator(".modal").last();
  await expect(combined.locator(".modal__title")).toHaveText("Здоровье и инициатива");
  await combined.getByLabel("Инициатива").fill("25");
  await combined.getByRole("button", { name: "Применить инициативу" }).click();
  await expect(initInput).toHaveValue("25");
});

test("системная кнопка Назад закрывает карточку и возвращает по разделам", async ({ page }) => {
  await createCharacter(page, "Гэндальф");
  await page.getByRole("button", { name: "Заклинание" }).click();
  await page.locator(".modal").last().getByRole("button", { name: "Огненный шар · 3 уровень" }).click();
  await page.locator(".modal").last().getByRole("button", { name: "Добавить в книгу" }).click();
  await page.locator(".content").getByRole("button", { name: "Огненный шар · 3 уровень" }).click();
  await expect(page.locator(".modal")).toContainText("Яркий луч");

  await page.goBack();
  await expect(page.locator(".modal")).toHaveCount(0);
  await expect(page.locator(".content").getByRole("heading", { name: "Гэндальф" })).toBeVisible();

  await page.goBack();
  await expect(page.getByRole("button", { name: "Добавить персонажа" })).toBeVisible();
});

test("проверка обновлений показывает диалог новой версии", async ({ page }) => {
  await page.route(
    "https://api.github.com/repos/Zorgothor/MagicBook/releases/latest",
    (route) =>
      route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          tag_name: "v9.9.9",
          name: "9.9.9",
          body: "Новые возможности",
          html_url: "https://github.com/Zorgothor/MagicBook/releases/tag/v9.9.9",
          assets: [],
        }),
      }),
  );
  await openApp(page);
  await expect(page.locator(".modal")).toContainText("Доступна версия 9.9.9");
  await page.locator(".modal").getByRole("button", { name: "Позже" }).click();
  await expect(page.locator(".modal")).toHaveCount(0);

  await page.locator('[aria-label="Настройки"]').click();
  await page.getByRole("button", { name: "Проверить обновления" }).click();
  await expect(page.locator(".modal")).toContainText("Доступна версия 9.9.9");
});
