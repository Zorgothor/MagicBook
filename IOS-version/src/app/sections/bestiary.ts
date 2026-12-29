/** Раздел «Бестиарий». */

import type { App } from "../app";
import {
  getBestiary,
  fetchFilteredLinks,
  type Bestiary,
  type Creature,
} from "../../net/bestiaryApi";
import {
  describeUnsupported,
  filteredBestiaryPageUrl,
  parseBestiaryLink,
} from "../../core/links";
import { matchesName, normalizeName, searchRank } from "../../core/textSearch";
import { h, eyebrow, sectionTitle } from "../../ui/dom";
import { icon } from "../../ui/icons";
import { filterMeta, multiFilterBar } from "../../ui/filter";
import {
  addCreatureToSceneWithHealth,
  openDmScene,
  showSceneChooser,
} from "./dmTools";

interface BestiaryUiState {
  search: string;
  cr: Set<string>;
  size: Set<string>;
  type: Set<string>;
  letter: Set<string>;
  allowedLinks: Set<string> | null;
  allowedNames: Set<string>;
  notice: string;
  filtersCollapsed: boolean;
}

const bestiaryState: BestiaryUiState = {
  search: "",
  cr: new Set(),
  size: new Set(),
  type: new Set(),
  letter: new Set(),
  allowedLinks: null,
  allowedNames: new Set(),
  notice: "",
  filtersCollapsed: true,
};

export interface BestiaryStateSnapshot {
  search: string;
  cr: string[];
  size: string[];
  type: string[];
  letter: string[];
  allowedLinks: string[] | null;
  allowedNames: string[];
  notice: string;
  filtersCollapsed: boolean;
}

export function captureBestiaryState(): BestiaryStateSnapshot {
  return {
    search: bestiaryState.search,
    cr: [...bestiaryState.cr],
    size: [...bestiaryState.size],
    type: [...bestiaryState.type],
    letter: [...bestiaryState.letter],
    allowedLinks:
      bestiaryState.allowedLinks === null
        ? null
        : [...bestiaryState.allowedLinks],
    allowedNames: [...bestiaryState.allowedNames],
    notice: bestiaryState.notice,
    filtersCollapsed: bestiaryState.filtersCollapsed,
  };
}

export function restoreBestiaryState(
  state: BestiaryStateSnapshot | null | undefined,
): void {
  if (!state) return;
  bestiaryState.search = state.search;
  bestiaryState.cr = new Set(state.cr);
  bestiaryState.size = new Set(state.size);
  bestiaryState.type = new Set(state.type);
  bestiaryState.letter = new Set(state.letter);
  bestiaryState.allowedLinks =
    state.allowedLinks === null ? null : new Set(state.allowedLinks);
  bestiaryState.allowedNames = new Set(state.allowedNames);
  bestiaryState.notice = state.notice;
  bestiaryState.filtersCollapsed = state.filtersCollapsed;
}

function resetFilters(): void {
  bestiaryState.search = "";
  bestiaryState.cr.clear();
  bestiaryState.size.clear();
  bestiaryState.type.clear();
  bestiaryState.letter.clear();
  bestiaryState.allowedLinks = null;
  bestiaryState.allowedNames = new Set();
  bestiaryState.notice = "";
}

export function renderBestiary(app: App): HTMLElement {
  const root = h("div");

  const headingRow = h("div", { class: "row row--between" });
  const headingColumn = h("div");
  headingColumn.append(
    eyebrow("Бестиарий — D&D 5E"),
    sectionTitle("Бестиарий"),
  );
  const countPill = h("span", { class: "btn--chip", textContent: "—" });
  headingRow.append(headingColumn, countPill);
  root.append(headingRow);

  let pendingLink = app.pendingBestiaryLink;
  app.pendingBestiaryLink = null;
  let pendingFocus = app.pendingBestiaryFocus;
  app.pendingBestiaryFocus = null;

  if (app.pendingScene) {
    root.append(
      h("p", {
        class: "pick-banner",
        textContent: "Выберите существо для боевой сцены",
      }),
    );
  }

  const searchCard = h("div", { class: "search-card" });
  const searchRow = h("div", { class: "row" });
  const search = h("input", {
    class: "input",
    type: "search",
    placeholder: "Поиск существа…",
    style: { flex: "1" },
  });
  search.value = bestiaryState.search;
  const filtersToggle = h("button", {
    class: "btn btn--secondary btn--sm",
    textContent: "Фильтры",
  });
  searchRow.append(search, filtersToggle);
  searchCard.append(searchRow);
  const filterPanel = h("div", { style: { marginTop: "8px" } });
  filterPanel.style.display = bestiaryState.filtersCollapsed ? "none" : "block";
  filtersToggle.addEventListener("click", () => {
    bestiaryState.filtersCollapsed = !bestiaryState.filtersCollapsed;
    filterPanel.style.display = bestiaryState.filtersCollapsed ? "none" : "block";
  });
  searchCard.append(filterPanel);
  root.append(searchCard);

  const notice = h("p", {
    class: "hint",
    textContent: bestiaryState.notice,
    style: { display: bestiaryState.notice ? "" : "none" },
  });
  const list = h("div", { class: "list", style: { marginTop: "10px" } });
  const status = h("p", { class: "status", textContent: "Загрузка каталога…" });
  root.append(notice, list, status);

  let currentBestiary: Bestiary | null = null;
  let draw: (() => void) | null = null;
  let renderFilters: ((data: Bestiary) => void) | null = null;

  search.addEventListener("input", () => {
    bestiaryState.search = search.value;
    draw?.();
  });

  const applyExtraFilters = (href: string, data: Bestiary): void => {
    void fetchFilteredLinks(filteredBestiaryPageUrl(href)).then(
      ([loaded, links, names]) => {
        if (!currentBestiary) return;
        if (loaded) {
          bestiaryState.allowedLinks = links;
          bestiaryState.allowedNames = names;
          bestiaryState.notice =
            "Учтены дополнительные условия сайта. Показаны существа, подходящие под ссылку.";
        } else {
          bestiaryState.allowedLinks = null;
          bestiaryState.allowedNames = new Set();
          bestiaryState.notice =
            "Не удалось применить дополнительные условия сайта; показаны результаты только по нашим фильтрам.";
        }
        notice.textContent = bestiaryState.notice;
        notice.style.display = bestiaryState.notice ? "" : "none";
        if (root.isConnected) {
          draw?.();
          void data;
        }
      },
    );
  };

  const applyPendingLink = (data: Bestiary, href: string): void => {
    const target = parseBestiaryLink(href, data);
    if (
      target.creature &&
      Object.keys(target.filters).length === 0 &&
      Object.keys(target.unsupported).length === 0
    ) {
      app.openCreature(target.creature);
      return;
    }
    resetFilters();
    bestiaryState.cr = new Set(target.filters.cr ?? []);
    bestiaryState.size = new Set(target.filters.size ?? []);
    bestiaryState.type = new Set(target.filters.type ?? []);
    bestiaryState.letter = new Set(target.filters.letter ?? []);
    if (Object.keys(target.unsupported).length > 0) {
      bestiaryState.notice =
        "Дополнительные условия сайта: " +
        describeUnsupported(target.unsupported) +
        ". Применяем их через исходную страницу dnd.su…";
      applyExtraFilters(href, data);
    }
    search.value = bestiaryState.search;
  };

  const setup = (data: Bestiary, online: boolean): void => {
    currentBestiary = data;
    status.textContent = online ? "● Онлайн" : "Не удалось подключиться к dnd.su";
    status.classList.toggle("is-error", !online);

    if (pendingLink) {
      applyPendingLink(data, pendingLink);
      pendingLink = null;
    }

    notice.textContent = bestiaryState.notice;
    notice.style.display = bestiaryState.notice ? "" : "none";

    draw = (): void => {
      const normalizedQuery = normalizeName(bestiaryState.search);
      const found = data.creatures
        .filter((creature) => {
          if (!matchesName(creature.name, bestiaryState.search)) return false;
          if (
            bestiaryState.letter.size &&
            !bestiaryState.letter.has(creature.letter)
          ) {
            return false;
          }
          if (bestiaryState.cr.size && !bestiaryState.cr.has(creature.cr)) {
            return false;
          }
          if (
            bestiaryState.size.size &&
            !creature.sizes.some((value) => bestiaryState.size.has(value))
          ) {
            return false;
          }
          if (
            bestiaryState.type.size &&
            !creature.types.some((value) => bestiaryState.type.has(value))
          ) {
            return false;
          }
          if (bestiaryState.allowedLinks !== null) {
            if (
              !bestiaryState.allowedLinks.has(creature.link) &&
              !bestiaryState.allowedNames.has(normalizeName(creature.name))
            ) {
              return false;
            }
          }
          return true;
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
        list.append(h("p", { class: "empty", textContent: "Ничего не найдено." }));
      } else {
        for (const creature of found) {
          list.append(h("li", {}, creatureCard(app, creature)));
        }
      }
      if (found.length === data.creatures.length) {
        countPill.textContent = `Существ: ${found.length}`;
      } else {
        countPill.textContent = `Найдено: ${found.length} из ${data.creatures.length}`;
      }
      if (pendingFocus) {
        const focusPath = pendingFocus;
        pendingFocus = null;
        const target = list.querySelector<HTMLElement>(
          `[data-creature-path="${focusPath.replace(/"/g, '\\"')}"]`,
        );
        target?.scrollIntoView({ block: "center" });
      }
    };

    renderFilters = (source: Bestiary): void => {
      filterPanel.replaceChildren(
        multiFilterBar([
          {
            label: "Буква",
            options: [...source.letters],
            selected: bestiaryState.letter,
            display: (value) => value.toUpperCase(),
            onChange: () => draw?.(),
          },
          {
            label: "CR",
            options: [...source.crValues],
            selected: bestiaryState.cr,
            display: (value) => `CR ${value}`,
            onChange: () => draw?.(),
          },
          {
            label: "Вид",
            options: [...source.typeOrder],
            selected: bestiaryState.type,
            onChange: () => draw?.(),
          },
          {
            label: "Размер",
            options: [...source.sizeOrder],
            selected: bestiaryState.size,
            onChange: () => draw?.(),
          },
        ]),
        filterMeta(
          () => {
            resetFilters();
            search.value = "";
            app.refresh({ preserveScroll: true });
          },
          () => {
            void load(true);
          },
        ),
      );
    };

    renderFilters(data);
    draw();
  };

  const load = async (force: boolean): Promise<void> => {
    status.textContent = "Загрузка каталога…";
    status.classList.remove("is-error");
    const [ok, data] = await getBestiary(force);
    if (!data) {
      status.textContent = "";
      list.replaceChildren();
      list.append(
        h("p", {
          class: "error-text",
          textContent: "Не удалось загрузить каталог dnd.su. Проверьте подключение.",
        }),
      );
      return;
    }
    setup(data, ok);
  };

  void load(false);
  return root;
}

function creatureCard(app: App, creature: Creature): HTMLElement {
  const li = h("li", { class: "row", style: { alignItems: "stretch" } });

  const card = h("button", {
    class: "card",
    style: { flex: 1, width: "auto" },
    "data-creature-path": creature.link,
  });
  const main = h("div", { class: "card__main" });
  main.append(
    h("div", { class: "card__title", textContent: creature.name }),
    h("div", {
      class: "card__sub",
      textContent: [creature.sizes.join(", "), creature.types.join(", ")]
        .filter(Boolean)
        .join(" · "),
    }),
  );
  card.append(main);
  if (creature.cr) {
    card.append(h("span", { class: "card__meta", textContent: `CR ${creature.cr}` }));
  }
  card.addEventListener("click", () => {
    if (app.pendingScene) {
      const sceneId = app.pendingScene;
      app.pendingScene = null;
      void addCreatureToSceneWithHealth(
        app,
        sceneId,
        creature.link,
        creature.name,
        () => {
          openDmScene(app, sceneId);
          app.showToast("Существо добавлено в сцену");
        },
      );
      return;
    }
    app.openCreature(creature.link, creature.name);
  });

  li.append(card);
  if (!app.pendingScene) {
    const addScene = h("button", {
      class: "btn--icon",
      "aria-label": "Добавить в боевую сцену",
    });
    addScene.append(icon("map", 15));
    addScene.addEventListener("click", (e) => {
      e.stopPropagation();
      showSceneChooser(app, creature.link, creature.name);
    });
    li.append(addScene);
  }
  return li;
}

export type { Bestiary };
