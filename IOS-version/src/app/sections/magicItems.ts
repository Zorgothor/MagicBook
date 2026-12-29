/** Раздел «Магические предметы». */

import type { App } from "../app";
import { getCatalog, getItem, getItemDetails } from "../../net/magicItemsApi";
import { matchesName } from "../../core/textSearch";
import { h, eyebrow, sectionTitle } from "../../ui/dom";
import { filterBar } from "../../ui/filter";
import { openModal, promptModal } from "../../ui/modal";
import { renderBlocks } from "../../ui/render";

export function renderMagicItems(app: App): HTMLElement {
  const root = h("div");

  root.append(eyebrow("Магические предметы — D&D 5E"), sectionTitle("Магические предметы"));

  const pending = app.pendingItem;
  app.pendingItem = null;

  const search = h("input", {
    class: "input",
    type: "search",
    placeholder: "Поиск предмета…",
  });
  const list = h("div", { class: "list", style: { marginTop: "10px" } });
  const status = h("p", { class: "muted", textContent: "Загрузка каталога…" });
  const filtersBox = h("div");
  root.append(search, filtersBox, status, list);

  void (async () => {
    const [ok, catalog] = await getCatalog();
    if (!ok || !catalog) {
      status.textContent = "";
      list.append(
        h("p", { class: "error-text", textContent: "Не удалось загрузить каталог dnd.su. Проверьте подключение." }),
      );
      return;
    }
    status.textContent = "";

    const state = { rarity: "" };
    filtersBox.append(
      filterBar([
        { options: [...catalog.rarityOrder], placeholder: "Редкость", onChange: (v) => { state.rarity = v; render(); } },
      ]),
    );

    const render = (): void => {
      const found = catalog.items
        .filter((i) => {
          if (!matchesName(i.name, search.value)) return false;
          if (state.rarity && !i.rarities.includes(state.rarity)) return false;
          return true;
        })
        .slice(0, 80);
      list.replaceChildren();
      if (!found.length) {
        list.append(h("p", { class: "empty", textContent: "Ничего не найдено." }));
        return;
      }
      for (const item of found) {
        const card = h("button", { class: "card" });
        const main = h("div", { class: "card__main" });
        main.append(
          h("div", { class: "card__title", textContent: item.name }),
          h("div", {
            class: "card__sub",
            textContent: [...item.rarities, ...item.types].filter(Boolean).join(" · "),
          }),
        );
        card.append(main);
        card.addEventListener("click", () => void openItem(app, item.id));
        list.append(card);
      }
    };
    search.addEventListener("input", render);
    render();
    if (pending) {
      void openItem(app, pending);
    }
  })();

  return root;
}

async function openItem(app: App, id: string): Promise<void> {
  const modal = openModal("Предмет");
  modal.body.append(h("p", { class: "muted", textContent: "Загрузка…" }));

  const [ok, details] = await getItemDetails(id);
  modal.body.replaceChildren();
  if (!ok || !details) {
    modal.body.append(
      h("p", { class: "empty", textContent: "Не удалось загрузить предмет. Проверьте подключение." }),
    );
    return;
  }

  modal.body.append(
    renderBlocks(details.blocks, {
      onItem: (next) => {
        modal.close();
        void openItem(app, next);
      },
      onCreature: (path) => {
        modal.close();
        app.openCreature(path);
      },
    }),
  );

  const assignButton = h("button", { class: "btn btn--block", textContent: "Выдать персонажу" });
  assignButton.addEventListener("click", () => {
    modal.close();
    void assignItem(app, details.id, details);
  });
  modal.body.append(assignButton);
}

async function assignItem(
  app: App,
  itemId: string,
  details: { id: string; name: string; link: string; blocks: unknown[] },
): Promise<void> {
  const catalogItem = await getItem(itemId);

  const fromCharacter = app.pendingAssignCharacter;
  app.pendingAssignCharacter = null;
  let target = fromCharacter;
  if (!target) {
    const names = app.store.listCharacters();
    if (names.length === 1) {
      target = names[0];
    } else if (names.length > 1) {
      target = await promptModal("Кому выдать предмет?", { placeholder: "Имя персонажа" });
    } else {
      target = await promptModal("Новый персонаж", { placeholder: "Имя персонажа", submitLabel: "Создать и выдать" });
    }
  }
  if (!target) return;

  app.store.addCharacterItem(
    target,
    itemId,
    details.name,
    details.link,
    catalogItem?.types ?? null,
    catalogItem?.rarities ?? null,
    catalogItem?.attunements ?? null,
    details.blocks as never[],
  );
  if (fromCharacter) {
    app.openCharacterItems(fromCharacter);
  } else {
    app.refresh();
  }
}
