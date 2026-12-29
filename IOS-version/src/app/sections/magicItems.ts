/** Раздел «Магические предметы». */

import type { App } from "../app";
import { getCatalog } from "../../net/magicItemsApi";
import { matchesName, normalizeName, searchRank } from "../../core/textSearch";
import { h, eyebrow, sectionTitle } from "../../ui/dom";
import { icon } from "../../ui/icons";
import { filterMeta, multiFilterBar } from "../../ui/filter";
import { assignItemToCharacter } from "../descriptionCards";

interface MagicItemsUiState {
  search: string;
  type: Set<string>;
  rarity: Set<string>;
  attunement: Set<string>;
  filtersCollapsed: boolean;
}

const magicItemsState: MagicItemsUiState = {
  search: "",
  type: new Set(),
  rarity: new Set(),
  attunement: new Set(),
  filtersCollapsed: true,
};

export interface MagicItemsStateSnapshot {
  search: string;
  type: string[];
  rarity: string[];
  attunement: string[];
  filtersCollapsed: boolean;
}

export function captureMagicItemsState(): MagicItemsStateSnapshot {
  return {
    search: magicItemsState.search,
    type: [...magicItemsState.type],
    rarity: [...magicItemsState.rarity],
    attunement: [...magicItemsState.attunement],
    filtersCollapsed: magicItemsState.filtersCollapsed,
  };
}

export function restoreMagicItemsState(
  state: MagicItemsStateSnapshot | null | undefined,
): void {
  if (!state) return;
  magicItemsState.search = state.search;
  magicItemsState.type = new Set(state.type);
  magicItemsState.rarity = new Set(state.rarity);
  magicItemsState.attunement = new Set(state.attunement);
  magicItemsState.filtersCollapsed = state.filtersCollapsed;
}

export function renderMagicItems(app: App): HTMLElement {
  const root = h("div");

  const headingRow = h("div", { class: "row row--between" });
  const headingColumn = h("div");
  headingColumn.append(
    eyebrow("Магические предметы — D&D 5E"),
    sectionTitle("Магические предметы"),
  );
  const countPill = h("span", { class: "btn--chip", textContent: "—" });
  headingRow.append(headingColumn, countPill);
  root.append(headingRow);

  if (app.pendingAssignCharacter) {
    const characterName = app.pendingAssignCharacter;
    const banner = h("div", { class: "assign-banner" });
    banner.append(
      h("p", {
        class: "small",
        textContent: `Выбор предмета для персонажа «${characterName}»`,
      }),
    );
    const back = h("button", {
      class: "btn btn--secondary btn--sm btn--block",
      textContent: "Вернуться к предметам персонажа",
    });
    back.addEventListener("click", () => {
      app.pendingAssignCharacter = null;
      app.openCharacterItems(characterName);
    });
    banner.append(back);
    root.append(banner);
  }

  const searchCard = h("div", { class: "search-card" });
  const searchRow = h("div", { class: "row" });
  const search = h("input", {
    class: "input",
    type: "search",
    placeholder: "Поиск по названию",
    style: { flex: "1" },
  });
  search.value = magicItemsState.search;
  const filtersToggle = h("button", {
    class: "btn btn--secondary btn--sm",
    textContent: "Фильтры",
  });
  searchRow.append(search, filtersToggle);
  searchCard.append(searchRow);
  const filterPanel = h("div", { style: { marginTop: "8px" } });
  filterPanel.style.display = magicItemsState.filtersCollapsed ? "none" : "block";
  filtersToggle.addEventListener("click", () => {
    magicItemsState.filtersCollapsed = !magicItemsState.filtersCollapsed;
    filterPanel.style.display = magicItemsState.filtersCollapsed ? "none" : "block";
  });
  searchCard.append(filterPanel);
  root.append(searchCard);

  const status = h("p", {
    class: "muted small",
    textContent: "Загрузка магических предметов с dnd.su…",
  });
  const list = h("div", { class: "list", style: { marginTop: "10px" } });
  root.append(status, list);

  let currentCatalog: Awaited<ReturnType<typeof getCatalog>>[1] = null;
  let draw: (() => void) | null = null;

  search.addEventListener("input", () => {
    magicItemsState.search = search.value;
    draw?.();
  });

  const setup = (
    catalog: NonNullable<Awaited<ReturnType<typeof getCatalog>>[1]>,
    online: boolean,
  ): void => {
    currentCatalog = catalog;
    status.textContent = online ? "● Онлайн" : "Не удалось подключиться к dnd.su";
    status.classList.toggle("error-text", !online);

    draw = (): void => {
      const query = magicItemsState.search;
      const normalizedQuery = normalizeName(query);
      const found = catalog.items
        .filter((item) => {
          if (
            magicItemsState.type.size &&
            !item.types.some((v) => magicItemsState.type.has(v))
          ) {
            return false;
          }
          if (
            magicItemsState.rarity.size &&
            !item.rarities.some((v) => magicItemsState.rarity.has(v))
          ) {
            return false;
          }
          if (
            magicItemsState.attunement.size &&
            !item.attunements.some((v) => magicItemsState.attunement.has(v))
          ) {
            return false;
          }
          return matchesName(item.name, query);
        })
        .sort((a, b) => {
          const rankA = searchRank(a.name, normalizedQuery);
          const rankB = searchRank(b.name, normalizedQuery);
          if (rankA !== rankB) return rankA - rankB;
          const nameA = normalizeName(a.name);
          const nameB = normalizeName(b.name);
          if (nameA !== nameB) return nameA < nameB ? -1 : 1;
          return a.name.toLowerCase() < b.name.toLowerCase() ? -1 : 1;
        });
      list.replaceChildren();
      if (!found.length) {
        list.append(h("p", { class: "empty", textContent: "Ничего не найдено" }));
      } else {
        for (const item of found) {
          const li = h("li", {
            class: "row",
            style: { alignItems: "stretch" },
          });
          const card = h("button", {
            class: "card",
            style: { flex: "1", width: "auto" },
          });
          const ic = h("div", { class: "card__icon" });
          ic.append(icon("diamond", 18));
          const main = h("div", { class: "card__main" });
          main.append(
            h("div", { class: "card__title", textContent: item.name }),
            h("div", {
              class: "card__sub",
              textContent: [
                ...item.types,
                ...item.rarities,
                ...item.attunements.map((v) => v.toLowerCase()),
              ]
                .filter(Boolean)
                .join(" · "),
            }),
          );
          card.append(ic, main);
          card.addEventListener("click", () =>
            app.openCard({ kind: "item", id: item.id, title: item.name }),
          );
          const plus = h("button", {
            class: "btn--icon",
            "aria-label": "Добавить предмет",
          });
          plus.append(icon("plus", 18));
          plus.addEventListener("click", () => {
            const record = app.store.getMagicItem(item.id);
            void assignItemToCharacter(app, {
              id: item.id,
              name: item.name,
              link: item.link,
              blocks: record?.blocks ?? [],
            });
          });
          li.append(card, plus);
          list.append(li);
        }
      }
      if (found.length === catalog.items.length) {
        countPill.textContent = `Предметов: ${found.length}`;
      } else {
        countPill.textContent = `Найдено: ${found.length} из ${catalog.items.length}`;
      }
    };

    filterPanel.replaceChildren(
      multiFilterBar([
        {
          label: "Тип",
          options: [...catalog.typeOrder],
          selected: magicItemsState.type,
          onChange: () => draw?.(),
        },
        {
          label: "Редкость",
          options: [...catalog.rarityOrder],
          selected: magicItemsState.rarity,
          onChange: () => draw?.(),
        },
        {
          label: "Настройка",
          options: [...catalog.attunementOrder],
          selected: magicItemsState.attunement,
          onChange: () => draw?.(),
        },
      ]),
      filterMeta(
        () => {
          magicItemsState.search = "";
          magicItemsState.type.clear();
          magicItemsState.rarity.clear();
          magicItemsState.attunement.clear();
          search.value = "";
          app.refresh({ preserveScroll: true });
        },
        () => {
          void load(true);
        },
      ),
    );
    draw();
  };

  const load = async (force: boolean): Promise<void> => {
    status.textContent = "Загрузка магических предметов с dnd.su…";
    status.classList.remove("error-text");
    const [ok, catalog] = await getCatalog(force);
    if (!catalog) {
      if (force && currentCatalog) {
        // Старый снимок остаётся в памяти.
        setup(currentCatalog, false);
        return;
      }
      status.textContent = "";
      list.replaceChildren();
      list.append(
        h("p", {
          class: "error-text",
          textContent:
            "Не удалось загрузить магические предметы.\nПроверьте соединение и нажмите «Обновить».",
          style: { whiteSpace: "pre-line" },
        }),
      );
      return;
    }
    setup(catalog, ok);
  };

  void load(false);
  return root;
}
