/** Раздел «Книга заклинаний»: полка героев, заклинания, магические предметы. */

import type { App } from "../app";
import type { CharacterItem, MagicItemRecord } from "../../core/store";
import {
  Spell,
  allSections,
  filterSpells,
  searchSpells,
} from "../../core/spells";
import {
  fetchSpellDescription,
  getSpellsCatalog,
  linkForSpellName,
} from "../../net/spellsApi";
import { getCatalog } from "../../net/magicItemsApi";
import { creatureLinks } from "../../core/description";
import * as itemRarity from "../../core/itemRarity";
import {
  chargesDisplay,
  chargesLimit,
  parseCurrentValue,
  parseMaxValue,
} from "../../core/itemCharges";
import { matchesName } from "../../core/textSearch";
import { h, eyebrow, ornament, sectionTitle } from "../../ui/dom";
import { icon } from "../../ui/icons";
import { filterMeta, multiFilterBar } from "../../ui/filter";
import { confirmModal, openModal, promptModal } from "../../ui/modal";
import { renderBlocks } from "../../ui/render";
import {
  ensureCreatureLinks,
  ensureItemDetailsCached,
} from "../descriptionCards";

let selectedCharacter: string | null = null;
let characterTab: "spells" | "items" = "spells";
let spellAllSelected = true;
let spellSelectedSections = new Set<string>();
let spellFiltersCollapsed = false;
let collapsedSpellSections = new Set<string>();
let itemsFilterCharacter = "";
let itemsSearchQuery = "";
let itemsFiltersCollapsed = false;
let itemsTypeSelected = new Set<string>();
let itemsRaritySelected = new Set<string>();
let itemsAttunementSelected = new Set<string>();
let searchAllSelected = true;
let searchSelectedSections = new Set<string>();
let searchFiltersCollapsed = true;

export interface MagicBookState {
  selectedCharacter: string | null;
  characterTab: "spells" | "items";
  spellAllSelected: boolean;
  spellSelectedSections: string[];
  spellFiltersCollapsed: boolean;
  collapsedSpellSections: string[];
  itemsFilterCharacter: string;
  itemsSearchQuery: string;
  itemsFiltersCollapsed: boolean;
  itemsTypeSelected: string[];
  itemsRaritySelected: string[];
  itemsAttunementSelected: string[];
  searchAllSelected: boolean;
  searchSelectedSections: string[];
  searchFiltersCollapsed: boolean;
}

export function captureMagicBookState(): MagicBookState {
  return {
    selectedCharacter,
    characterTab,
    spellAllSelected,
    spellSelectedSections: [...spellSelectedSections],
    spellFiltersCollapsed,
    collapsedSpellSections: [...collapsedSpellSections],
    itemsFilterCharacter,
    itemsSearchQuery,
    itemsFiltersCollapsed,
    itemsTypeSelected: [...itemsTypeSelected],
    itemsRaritySelected: [...itemsRaritySelected],
    itemsAttunementSelected: [...itemsAttunementSelected],
    searchAllSelected,
    searchSelectedSections: [...searchSelectedSections],
    searchFiltersCollapsed,
  };
}

export function restoreMagicBookState(state: MagicBookState | null | undefined): void {
  if (!state) return;
  selectedCharacter = state.selectedCharacter;
  characterTab = state.characterTab;
  spellAllSelected = state.spellAllSelected;
  spellSelectedSections = new Set(state.spellSelectedSections);
  spellFiltersCollapsed = state.spellFiltersCollapsed;
  collapsedSpellSections = new Set(state.collapsedSpellSections);
  itemsFilterCharacter = state.itemsFilterCharacter;
  itemsSearchQuery = state.itemsSearchQuery;
  itemsFiltersCollapsed = state.itemsFiltersCollapsed;
  itemsTypeSelected = new Set(state.itemsTypeSelected);
  itemsRaritySelected = new Set(state.itemsRaritySelected);
  itemsAttunementSelected = new Set(state.itemsAttunementSelected);
  searchAllSelected = state.searchAllSelected;
  searchSelectedSections = new Set(state.searchSelectedSections);
  searchFiltersCollapsed = state.searchFiltersCollapsed;
}

export function backToShelf(app: App): boolean {
  if (selectedCharacter) {
    selectedCharacter = null;
    app.refresh();
    return true;
  }
  return false;
}

function statusLine(app: App): HTMLElement {
  return h("p", {
    class: `status${app.statusError ? " is-error" : ""}`,
    textContent: app.statusText,
  });
}

export function renderMagicBook(app: App): HTMLElement {
  if (app.pendingCharacterItems) {
    selectedCharacter = app.pendingCharacterItems;
    app.pendingCharacterItems = null;
    characterTab = "items";
  }
  if (selectedCharacter && app.store.getCharacter(selectedCharacter)) {
    return renderCharacter(app, selectedCharacter);
  }
  selectedCharacter = null;
  return renderShelf(app);
}

// ---------- Полка героев ----------

function renderShelf(app: App): HTMLElement {
  const root = h("div");

  root.append(eyebrow("Полка героев"));
  root.append(sectionTitle("Герои вашей книги", "lg"));
  root.append(
    h("p", {
      class: "muted small",
      style: { margin: "2px 0 0" },
      textContent: "Выберите персонажа, чтобы открыть его заклинания.",
    }),
  );
  root.append(ornament());

  const list = h("ul", { class: "list" });
  const names = app.store.listCharacters();
  if (!names.length) {
    const empty = h("div", { class: "card", style: { justifyContent: "center", textAlign: "center" } });
    const emptyInner = h("div", { class: "empty", style: { padding: "24px 8px" } });
    const emptyIcon = h("div", { class: "card__icon", style: { color: "var(--gold-dark)" } });
    emptyIcon.append(icon("book", 34));
    emptyInner.append(
      emptyIcon,
      h("p", {
        textContent: "Полка пока пуста.\n\nДобавьте первого персонажа — и он займёт здесь своё место.",
        style: { whiteSpace: "pre-line" },
      }),
    );
    empty.append(emptyInner);
    list.append(h("li", {}, empty));
  } else {
    for (const name of names) {
      list.append(h("li", {}, characterCard(app, name)));
    }
  }
  root.append(list);

  const addButton = h("button", { class: "btn btn--block" });
  addButton.append(icon("plus", 17), document.createTextNode("Добавить персонажа"));
  addButton.addEventListener("click", async () => {
    const name = await promptModal("Добавить персонажа", {
      placeholder: "Имя персонажа",
      submitLabel: "Добавить",
    });
    if (name) {
      app.store.createCharacter(name);
      selectedCharacter = name;
      characterTab = "spells";
      app.refresh();
    }
  });

  root.append(h("div", { style: { height: "10px" } }), addButton);
  root.append(statusLine(app));
  return root;
}

function characterCard(app: App, name: string): HTMLElement {
  const card = h("button", { class: "card card--bar" });
  const bookIcon = h("div", { class: "card__icon" });
  bookIcon.append(icon("book", 25));
  const main = h("div", { class: "card__main" });
  main.append(
    h("div", { class: "card__title", textContent: name }),
    h("div", { class: "card__hint", textContent: "Открыть книгу" }),
  );
  const chevron = h("div", { class: "card__chevron" });
  chevron.append(icon("arrow-right", 18));
  card.append(bookIcon, main, chevron);
  card.addEventListener("click", () => {
    selectedCharacter = name;
    characterTab = "spells";
    app.refresh();
  });
  return card;
}

// ---------- Экран персонажа ----------

function renderCharacter(app: App, name: string): HTMLElement {
  const root = h("div");

  root.append(
    h("p", { class: "eyebrow", style: { textAlign: "center" }, textContent: "Лист персонажа" }),
  );

  const topBar = h("div", { class: "row row--between", style: { marginBottom: "4px" } });
  const backButton = h("button", { class: "btn btn--secondary btn--sm", textContent: "Назад" });
  backButton.prepend(icon("back", 15));
  backButton.addEventListener("click", () => {
    selectedCharacter = null;
    app.refresh();
  });

  const nameRow = h("div", { class: "row" });
  const renameButton = h("button", { class: "btn--icon", "aria-label": "Изменить имя персонажа" });
  renameButton.append(icon("pencil", 16));
  renameButton.addEventListener("click", async () => {
    const newName = await promptModal("Изменить имя персонажа", {
      initial: name,
      submitLabel: "Сохранить",
    });
    if (newName && newName !== name) {
      if (app.store.renameCharacter(name, newName)) {
        selectedCharacter = newName;
        app.refresh();
      }
    }
  });
  nameRow.append(renameButton, h("h1", { class: "title title--md", textContent: name }));

  topBar.append(backButton, nameRow);
  root.append(topBar);

  root.append(
    h("p", {
      class: "small faint",
      style: { textAlign: "center", margin: "2px 0 6px" },
      textContent: characterTab === "items" ? "магические предметы персонажа" : "заклинания персонажа",
    }),
  );

  const addButton = h("button", {
    class: "btn btn--block btn--sm",
    textContent: characterTab === "items" ? "Добавить предмет" : "Заклинание",
  });
  addButton.addEventListener("click", () => {
    if (characterTab === "items") {
      app.pendingAssignCharacter = name;
      app.show("magic-items");
    } else {
      void addSpell(app, name);
    }
  });
  root.append(addButton);

  const toggleButton = h("button", {
    class: "btn btn--secondary btn--block btn--sm",
    textContent: characterTab === "items" ? "Книга заклинаний" : "Магические предметы",
  });
  toggleButton.addEventListener("click", () => {
    characterTab = characterTab === "items" ? "spells" : "items";
    app.refresh();
  });
  root.append(h("div", { style: { height: "6px" } }), toggleButton);
  root.append(h("div", { class: "divider" }));

  if (characterTab === "spells") {
    root.append(renderSpells(app, name));
  } else {
    root.append(renderItems(app, name));
  }

  const bottom = h("div", { class: "row row--between", style: { marginTop: "10px" } });
  const deleteButton = h("button", { class: "btn btn--danger btn--sm", textContent: "Удалить персонажа" });
  deleteButton.prepend(icon("trash", 15));
  deleteButton.addEventListener("click", () => {
    confirmModal(
      "Удалить персонажа",
      `Удалить персонажа «${name}»?\n\nВсе его заклинания тоже будут удалены.`,
      "Удалить",
      () => {
        app.store.deleteCharacter(name);
        selectedCharacter = null;
        app.refresh();
      },
      { danger: true },
    );
  });
  bottom.append(deleteButton);
  root.append(bottom);
  root.append(statusLine(app));

  return root;
}

// ---------- Заклинания ----------

function renderSpells(app: App, characterName: string): HTMLElement {
  const box = h("div");

  const spells = app.store.getSpells(characterName);

  // Панель фильтров
  const filterToggleRow = h("div", { class: "row row--between", style: { margin: "4px 0" } });
  filterToggleRow.append(
    h("p", { class: "eyebrow", textContent: "Фильтр по уровню" }),
    h("button", { class: "btn btn--secondary btn--sm", textContent: "Фильтры" }),
  );
  const filterToggle = filterToggleRow.lastChild as HTMLButtonElement;
  const filterPanel = h("div", { class: "chips" });
  filterPanel.style.display = spellFiltersCollapsed ? "none" : "flex";
  filterToggle.addEventListener("click", () => {
    spellFiltersCollapsed = !spellFiltersCollapsed;
    filterPanel.style.display = spellFiltersCollapsed ? "none" : "flex";
  });

  const rebuildChips = (): void => {
    filterPanel.replaceChildren();
    const allChip = filterChip("Все", spellAllSelected, () => {
      spellAllSelected = true;
      spellSelectedSections.clear();
      rebuildChips();
      rebuildList();
    });
    const resetChip = filterChip("Сброс", false, () => {
      spellAllSelected = true;
      spellSelectedSections.clear();
      rebuildChips();
      rebuildList();
    });
    filterPanel.append(allChip, resetChip);
    for (const section of allSections()) {
      const chip = filterChip(section, spellSelectedSections.has(section), () => {
        spellAllSelected = false;
        if (spellSelectedSections.has(section)) {
          spellSelectedSections.delete(section);
        } else {
          spellSelectedSections.add(section);
        }
        if (spellSelectedSections.size === 0) {
          spellAllSelected = true;
        }
        rebuildChips();
        rebuildList();
      });
      filterPanel.append(chip);
    }
  };

  const listBox = h("div", { class: "list" });

  const rebuildList = (): void => {
    listBox.replaceChildren();
    const visible = (
      spellAllSelected ? [...spells] : filterSpells(spells, spellSelectedSections)
    ).sort((a, b) => {
      const rankA = a.isCurse ? 0 : a.level;
      const rankB = b.isCurse ? 0 : b.level;
      if (rankA !== rankB) return rankA - rankB;
      return a.name.toLowerCase().localeCompare(b.name.toLowerCase());
    });
    if (!visible.length) {
      listBox.append(
        h("p", {
          class: "empty",
          textContent:
            "Ничего не найдено.\nЗаклинаний нет.\nНажмите «+ Заклинание».",
          style: { whiteSpace: "pre-line" },
        }),
      );
      return;
    }
    const groups = new Map<string, Spell[]>();
    for (const spell of visible) {
      const key = spell.section;
      const group = groups.get(key) ?? [];
      group.push(spell);
      groups.set(key, group);
    }
    const orderedSections = [...groups.keys()].sort((a, b) => {
      const [aa, ab] = sectionSortKey(a);
      const [ba, bb] = sectionSortKey(b);
      if (aa !== ba) return aa - ba;
      return ab - bb;
    });
    for (const sectionName of orderedSections) {
      const collapsed = collapsedSpellSections.has(sectionName);
      const header = h("button", {
        class: "spell-section-header",
        type: "button",
      });
      header.append(
        icon(collapsed ? "arrow-right" : "down", 14),
        document.createTextNode(`◆  ${sectionName}`),
      );
      header.addEventListener("click", () => {
        if (collapsedSpellSections.has(sectionName)) {
          collapsedSpellSections.delete(sectionName);
        } else {
          collapsedSpellSections.add(sectionName);
        }
        rebuildList();
      });
      listBox.append(header);
      if (collapsed) continue;
      for (const spell of groups.get(sectionName)!) {
        listBox.append(spellRow(app, characterName, spell));
      }
    }
  };

  box.append(filterToggleRow, filterPanel, listBox);
  rebuildChips();
  rebuildList();
  return box;
}

function sectionSortKey(section: string): [number, number] {
  if (section === "Заговоры") return [0, 0];
  return [1, parseInt(section.split(" ")[0], 10) || 0];
}

function filterChip(
  label: string,
  active: boolean,
  onClick: () => void,
): HTMLElement {
  const chip = h("button", {
    class: `btn--chip${active ? " is-active" : ""}`,
    textContent: label,
  });
  chip.addEventListener("click", onClick);
  return chip;
}

function spellRow(app: App, characterName: string, spell: Spell): HTMLElement {
  const li = h("li", { class: "row" });
  const card = h("button", { class: "card", style: { flex: 1, width: "auto" } });
  const main = h("div", { class: "card__main" });
  main.append(h("div", { class: "card__title", textContent: spell.displayText }));
  card.append(main);
  card.addEventListener("click", () =>
    app.openCard({
      kind: "spell",
      path: spell.link || spell.key(),
      name: spell.name,
      characterName,
    }),
  );

  const deleteButton = h("button", {
    class: "btn--icon",
    "aria-label": "Удалить заклинание",
    style: { color: "var(--danger)" },
  });
  deleteButton.append(icon("trash", 16));
  deleteButton.addEventListener("click", () => {
    confirmModal(
      "Удалить заклинание",
      `Удалить «${spell.name}» у персонажа?`,
      "Удалить",
      () => {
        app.store.deleteSpell(characterName, spell);
        app.refresh();
      },
      { danger: true },
    );
  });

  li.append(card, deleteButton);
  return li;
}

// ---------- Магические предметы персонажа ----------

function renderItems(app: App, characterName: string): HTMLElement {
  const box = h("div");
  const items = app.store.getCharacterItems(characterName);
  if (itemsFilterCharacter !== characterName) {
    itemsFilterCharacter = characterName;
    itemsSearchQuery = "";
    itemsFiltersCollapsed = false;
    itemsTypeSelected = new Set();
    itemsRaritySelected = new Set();
    itemsAttunementSelected = new Set();
  }

  const listBox = h("div", { class: "list", style: { marginTop: "8px" } });

  const searchCard = h("div", { class: "search-card" });
  const searchRow = h("div", { class: "row" });
  const searchInput = h("input", {
    class: "input input--sm",
    type: "search",
    placeholder: "Поиск по названию",
    style: { flex: "1" },
  });
  searchInput.value = itemsSearchQuery;
  const filtersToggle = h("button", {
    class: "btn btn--secondary btn--sm",
    textContent: "Фильтры",
  });
  searchRow.append(searchInput, filtersToggle);
  searchCard.append(searchRow);

  const filterOptions = collectItemFilterOptions(app, items);
  const filterPanel = h("div", { style: { marginTop: "8px" } });
  filterPanel.style.display = itemsFiltersCollapsed ? "none" : "block";
  filtersToggle.addEventListener("click", () => {
    itemsFiltersCollapsed = !itemsFiltersCollapsed;
    filterPanel.style.display = itemsFiltersCollapsed ? "none" : "block";
  });

  const rebuildList = (): void => {
    listBox.replaceChildren();
    if (!items.length) {
      const emptyCard = h("div", {
        class: "card",
        style: { justifyContent: "center" },
      });
      const inner = h("div", { class: "empty" });
      const ic = h("div", {
        class: "card__icon",
        style: { color: "var(--gold-dark)" },
      });
      ic.append(icon("diamond", 34));
      inner.append(
        ic,
        h("p", {
          textContent:
            "У персонажа пока нет магических предметов.\n\nНажмите «Добавить предмет», чтобы выдать первый.",
          style: { whiteSpace: "pre-line" },
        }),
      );
      emptyCard.append(inner);
      listBox.append(emptyCard);
      return;
    }
    const visible = items
      .filter((instance) => {
        const info = app.store.getMagicItem(instance.itemId);
        if (itemsTypeSelected.size && !containsAny(info?.types ?? [], itemsTypeSelected)) return false;
        if (itemsRaritySelected.size && !containsAny(effectiveRarities(instance, info), itemsRaritySelected)) return false;
        if (itemsAttunementSelected.size && !containsAny(info?.attunements ?? [], itemsAttunementSelected)) return false;
        const baseName = info?.name || instance.itemId;
        if (!matchesName(baseName, itemsSearchQuery)) return false;
        return true;
      })
      .sort((a, b) => {
        const ai = app.store.getMagicItem(a.itemId)?.name || a.itemId;
        const bi = app.store.getMagicItem(b.itemId)?.name || b.itemId;
        const ra = rank(ai, itemsSearchQuery);
        const rb = rank(bi, itemsSearchQuery);
        if (ra !== rb) return ra - rb;
        const nameCmp = ai.toLowerCase().localeCompare(bi.toLowerCase());
        if (nameCmp !== 0) return nameCmp;
        return a.number - b.number;
      });

    if (!visible.length) {
      listBox.append(h("p", { class: "empty", textContent: "Ничего не найдено" }));
      return;
    }
    for (const instance of visible) {
      listBox.append(itemRow(app, characterName, instance));
    }
  };

  if (filterOptions.type.length || filterOptions.rarity.length || filterOptions.attunement.length) {
    filterPanel.append(
      multiFilterBar([
        {
          label: "Тип",
          options: filterOptions.type,
          selected: itemsTypeSelected,
          onChange: () => rebuildList(),
        },
        {
          label: "Редкость",
          options: filterOptions.rarity,
          selected: itemsRaritySelected,
          onChange: () => rebuildList(),
        },
        {
          label: "Настройка",
          options: filterOptions.attunement,
          selected: itemsAttunementSelected,
          onChange: () => rebuildList(),
        },
      ]),
      filterMeta(
        () => {
          itemsTypeSelected.clear();
          itemsRaritySelected.clear();
          itemsAttunementSelected.clear();
          itemsSearchQuery = "";
          searchInput.value = "";
          app.refresh({ preserveScroll: true });
        },
        () => {
          void ensureCharacterItemDetails(app, characterName).then(() => {
            app.refresh({ preserveScroll: true });
          });
        },
      ),
    );
  }
  searchCard.append(filterPanel);
  box.append(searchCard);

  searchInput.addEventListener("input", () => {
    itemsSearchQuery = searchInput.value.trim();
    rebuildList();
  });

  box.append(listBox);
  rebuildList();
  void ensureCharacterItemDetails(app, characterName).then((changed) => {
    if (
      changed &&
      selectedCharacter === characterName &&
      characterTab === "items"
    ) {
      app.refresh({ preserveScroll: true });
    }
  });
  return box;
}

async function ensureCharacterItemDetails(
  app: App,
  characterName: string,
): Promise<boolean> {
  const items = app.store.getCharacterItems(characterName);
  let metadataChanged = false;
  const [ok, catalog] = await getCatalog();
  if (ok && catalog) {
    const byId = new Map(catalog.items.map((item) => [item.id, item]));
    for (const instance of items) {
      const item = byId.get(instance.itemId);
      if (!item) continue;
      const record = app.store.getMagicItem(instance.itemId);
      const before = JSON.stringify([
        record?.name ?? "",
        record?.link ?? "",
        record?.types ?? [],
        record?.rarities ?? [],
        record?.attunements ?? [],
      ]);
      app.store.cacheMagicItem(
        instance.itemId,
        item.name,
        item.link,
        item.types,
        item.rarities,
        item.attunements,
        null,
      );
      const after = app.store.getMagicItem(instance.itemId);
      const afterKey = JSON.stringify([
        after?.name ?? "",
        after?.link ?? "",
        after?.types ?? [],
        after?.rarities ?? [],
        after?.attunements ?? [],
      ]);
      if (before !== afterKey) metadataChanged = true;
    }
    if (metadataChanged) await app.store.save();
  }
  const results = await Promise.all(
    items.map((instance) => ensureItemDetailsCached(app, instance.itemId)),
  );
  return metadataChanged || results.some(Boolean);
}

function rank(name: string, query: string): number {
  if (!query) return 0;
  const value = name.toLowerCase();
  const wanted = query.toLowerCase();
  if (value === wanted) return 0;
  if (value.startsWith(wanted)) return 1;
  if (value.includes(wanted)) return 2;
  return 3;
}

function containsAny(values: string[], selected: Set<string>): boolean {
  return values.some((v) => selected.has(v));
}

function effectiveRarities(
  instance: CharacterItem,
  info: MagicItemRecord | null,
): string[] {
  if (instance.rarity && instance.rarity.trim()) {
    return [instance.rarity.trim()];
  }
  return info?.rarities ?? [];
}

function collectItemFilterOptions(
  app: App,
  items: CharacterItem[],
): { type: string[]; rarity: string[]; attunement: string[] } {
  const type = new Set<string>();
  const rarity = new Set<string>();
  const attunement = new Set<string>();
  for (const instance of items) {
    const info = app.store.getMagicItem(instance.itemId);
    if (!info) continue;
    for (const v of info.types) if (v) type.add(v);
    for (const v of effectiveRarities(instance, info)) if (v) rarity.add(v);
    for (const v of info.attunements) if (v) attunement.add(v);
  }
  return {
    type: [...type],
    rarity: [...rarity],
    attunement: [...attunement],
  };
}

function itemRow(
  app: App,
  characterName: string,
  instance: CharacterItem,
): HTMLElement {
  const info = app.store.getMagicItem(instance.itemId);
  const li = h("li", { class: "row", style: { alignItems: "stretch" } });

  const body = h("div", {
    style: {
      flex: "1",
      minWidth: "0",
      display: "flex",
      flexDirection: "column",
      gap: "4px",
    },
  });
  const card = h("button", { class: "card", style: { width: "auto" } });
  const diamond = h("div", { class: "card__icon" });
  diamond.append(icon("diamond", 18));
  const main = h("div", { class: "card__main" });
  main.append(
    h("div", { class: "card__title", textContent: app.store.characterItemDisplayName(characterName, instance) }),
  );

  const metaParts: string[] = [];
  if (info) {
    if (info.types.length) metaParts.push(info.types.join(", "));
    const varying = itemRarity.isVarying(info.rarities, info.blocks);
    if (!varying && info.rarities.length) metaParts.push(info.rarities.join(", "));
    if (info.attunements.length) metaParts.push(info.attunements.join(", ").toLowerCase());
  }
  if (metaParts.length) {
    main.append(h("div", { class: "card__sub", textContent: metaParts.join(" · ") }));
  }

  card.append(diamond, main);
  card.addEventListener("click", () =>
    app.openCard({
      kind: "character-item",
      characterName,
      instanceId: instance.id,
      itemId: instance.itemId,
    }),
  );
  body.append(card);

  // Выбор редкости для «редкость варьируется» — отдельная кнопка-сосед,
  // а не вложенная кнопка внутри карточки (иначе клик открывал два окна).
  if (info && itemRarity.isVarying(info.rarities, info.blocks)) {
    const variants = itemRarity.variants(info.blocks);
    if (variants.length) {
      const picker = h("button", {
        class: "btn--chip",
        textContent: instance.rarity ? `Редкость: ${instance.rarity}` : "Редкость: выберите",
      });
      picker.addEventListener("click", () => showRarityDialog(app, characterName, instance, variants));
      body.append(picker);
    }
  }

  const actions = h("div", { class: "row", style: { flexDirection: "column", justifyContent: "center", gap: "4px" } });
  if (instance.chargesEnabled) {
    const chargeBtn = h("button", {
      class: "btn--chip",
      textContent: app.store.characterItemChargesText(instance),
      "aria-label": "Заряды",
    });
    chargeBtn.addEventListener("click", () =>
      showChargesDialog(app, characterName, instance, () => {
        const current = app.store.getCharacterItem(characterName, instance.id);
        if (current && current.chargesEnabled) {
          chargeBtn.textContent = app.store.characterItemChargesText(current);
        }
      }),
    );
    actions.append(chargeBtn);
  }
  const deleteBtn = h("button", { class: "btn--icon", "aria-label": "Удалить предмет", style: { color: "var(--danger)" } });
  deleteBtn.append(icon("trash", 16));
  deleteBtn.addEventListener("click", () => {
    confirmModal(
      "Удалить магический предмет",
      "Удалить этот магический предмет у персонажа?",
      "Удалить",
      () => {
        app.store.deleteCharacterItem(characterName, instance.id);
        app.refresh();
      },
      { danger: true },
    );
  });
  actions.append(deleteBtn);

  li.append(body, actions);
  return li;
}

function showRarityDialog(
  app: App,
  characterName: string,
  instance: CharacterItem,
  options: string[],
): void {
  const modal = openModal("Редкость предмета");
  for (const option of options) {
    const active = option === instance.rarity;
    const row = h("button", { class: "card" });
    const main = h("div", { class: "card__main" });
    main.append(h("div", { class: "card__title", textContent: option }));
    row.append(main);
    if (active) {
      const mark = h("div", { class: "card__meta" });
      mark.append(icon("check", 16));
      row.append(mark);
    }
    row.addEventListener("click", () => {
      app.store.setCharacterItemRarity(characterName, instance.id, option);
      modal.close();
      app.refresh();
    });
    modal.body.append(row);
  }
}

function showChargesDialog(
  app: App,
  characterName: string,
  instance: CharacterItem,
  onChanged?: () => void,
): void {
  const fresh = app.store.getCharacterItem(characterName, instance.id) ?? instance;
  let lastValidMax = fresh.chargesMax;
  let lastValidCurrent = fresh.chargesCurrent;

  const maxInfo = h("p", { class: "muted" });
  const maxInput = h("input", {
    class: "input",
    type: "text",
    inputMode: "numeric",
    "aria-label": "Максимум зарядов",
    style: { width: "72px", textAlign: "center", flex: "0 0 auto" },
  });
  maxInput.value = lastValidMax > 0 ? String(lastValidMax) : "";
  maxInput.placeholder = "—";

  const errorText = h("p", { class: "error-text", style: { minHeight: "1em" } });
  const maxRow = h("div", { class: "row row--between" });
  maxRow.append(maxInfo, maxInput);

  const currentDisplay = h("p", {
    class: "title title--md",
    style: { textAlign: "center", margin: "4px 0 8px" },
  });
  const controls = h("div", { class: "row", style: { justifyContent: "center" } });
  const minus = h("button", { class: "btn btn--secondary btn--sm", textContent: "−" });
  const currentInput = h("input", {
    class: "input",
    type: "text",
    inputMode: "numeric",
    "aria-label": "Текущее количество зарядов",
    style: { width: "72px", textAlign: "center", flex: "0 0 auto" },
  });
  const plus = h("button", { class: "btn btn--sm", textContent: "+" });
  controls.append(minus, currentInput, plus);

  const modal = openModal("Заряды предмета", {
    footer: [h("button", { class: "btn btn--block", textContent: "Сохранить" })],
    onClose: () => {
      app.refresh({ preserveScroll: true });
    },
  });
  const saveButton = modal.body.parentElement!.querySelector<HTMLButtonElement>(
    ".modal__footer .btn",
  );
  saveButton?.addEventListener("click", () => modal.close("user"));

  const updateInfo = (): void => {
    maxInfo.textContent =
      lastValidMax > 0
        ? `Максимум зарядов: ${lastValidMax}`
        : "Максимум зарядов не указан";
  };
  const updateDisplay = (): void => {
    currentDisplay.textContent = chargesDisplay(lastValidCurrent, lastValidMax);
    currentInput.value = String(lastValidCurrent);
  };
  const notify = (): void => {
    onChanged?.();
  };

  const commitCurrent = (raw: string): boolean => {
    const parsed = parseCurrentValue(raw, lastValidMax);
    if (parsed === null) {
      const limit = chargesLimit(lastValidMax);
      const text = raw.trim();
      errorText.textContent =
        !text || !/^\d+$/.test(text)
          ? `Введите целое число от 0 до ${limit}`
          : `Не более ${limit} зарядов`;
      return false;
    }
    lastValidCurrent = parsed;
    errorText.textContent = "";
    app.store.setCharacterItemChargesCurrent(
      characterName,
      instance.id,
      parsed,
    );
    currentDisplay.textContent = chargesDisplay(lastValidCurrent, lastValidMax);
    notify();
    return true;
  };

  currentInput.value = String(lastValidCurrent);

  maxInput.addEventListener("input", () => {
    const parsed = parseMaxValue(maxInput.value);
    if (parsed === null) {
      errorText.textContent = "Максимум: целое число от 1 до 99 или пусто";
      return;
    }
    errorText.textContent = "";
    lastValidMax = parsed;
    updateInfo();
    app.store.setCharacterItemChargesMax(characterName, instance.id, parsed);
    const updated = app.store.getCharacterItem(characterName, instance.id);
    lastValidCurrent = updated ? updated.chargesCurrent : Math.min(lastValidCurrent, chargesLimit(parsed));
    const raw = currentInput.value.trim();
    const rawValue = parseCurrentValue(raw, lastValidMax);
    if (rawValue === null || rawValue > chargesLimit(lastValidMax)) {
      currentInput.value = String(lastValidCurrent);
    } else {
      lastValidCurrent = rawValue;
    }
    currentDisplay.textContent = chargesDisplay(lastValidCurrent, lastValidMax);
    notify();
  });

  currentInput.addEventListener("input", () => {
    commitCurrent(currentInput.value);
  });

  const step = (delta: number): void => {
    const limit = chargesLimit(lastValidMax);
    const parsed = parseCurrentValue(currentInput.value, lastValidMax);
    const base = parsed !== null ? parsed : lastValidCurrent;
    const next = Math.max(0, Math.min(limit, base + delta));
    currentInput.value = String(next);
    lastValidCurrent = next;
    errorText.textContent = "";
    app.store.setCharacterItemChargesCurrent(characterName, instance.id, next);
    currentDisplay.textContent = chargesDisplay(lastValidCurrent, lastValidMax);
    notify();
  };
  minus.addEventListener("click", () => step(-1));
  plus.addEventListener("click", () => step(1));

  updateInfo();
  updateDisplay();
  modal.body.append(
    maxRow,
    h("p", {
      class: "hint",
      textContent: "Пусто или 0 — максимум не указан",
    }),
    h("div", { class: "divider" }),
    h("p", { class: "eyebrow", textContent: "Текущее количество зарядов" }),
    controls,
    currentDisplay,
    errorText,
  );
}

// ---------- Добавление заклинания ----------

async function addSpell(app: App, characterName: string): Promise<void> {
  const modal = openModal("Добавить заклинание", { layout: "full" });
  modal.body.append(
    h("p", { class: "eyebrow", textContent: "Библиотека заклинаний" }),
  );
  const input = h("input", {
    class: "input",
    type: "search",
    placeholder: "Поиск заклинания…",
    "aria-label": "Поиск заклинания",
  });
  const status = h("p", {
    class: "muted small",
    textContent: "Загрузка заклинаний с dnd.su…",
  });
  modal.body.append(input, status);

  const filterHead = h("div", { class: "row row--between", style: { margin: "8px 0 4px" } });
  filterHead.append(
    h("p", { class: "eyebrow", textContent: "Фильтр по уровню" }),
  );
  const filterToggle = h("button", {
    class: "btn btn--secondary btn--sm",
    textContent: searchFiltersCollapsed ? "Фильтры" : "Скрыть фильтры",
  });
  filterHead.append(filterToggle);
  const filterPanel = h("div", { class: "chips" });
  filterPanel.style.display = searchFiltersCollapsed ? "none" : "flex";
  filterToggle.addEventListener("click", () => {
    searchFiltersCollapsed = !searchFiltersCollapsed;
    filterPanel.style.display = searchFiltersCollapsed ? "none" : "flex";
    filterToggle.textContent = searchFiltersCollapsed
      ? "Фильтры"
      : "Скрыть фильтры";
  });
  const list = h("div", { class: "list", style: { marginTop: "8px" } });
  modal.body.append(filterHead, filterPanel, list);

  const [ok, spells] = await getSpellsCatalog();
  if (!ok || !spells.length) {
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

  const selectedSections = (): Set<string> =>
    searchAllSelected ? new Set() : searchSelectedSections;

  const refreshResults = (): void => {
    const query = input.value.trim();
    let found: Spell[];
    if (query) {
      found = filterSpells(
        searchSpells(spells, query),
        selectedSections(),
      );
    } else {
      found = filterSpells(
        [...spells].sort((a, b) =>
          a.name.toLowerCase().localeCompare(b.name.toLowerCase()),
        ),
        selectedSections(),
      );
    }
    if (query) {
      status.textContent = found.length
        ? `Найдено: ${found.length}`
        : "Ничего не найдено";
    } else if (searchAllSelected) {
      status.textContent = `Загружено заклинаний: ${spells.length}. Начните вводить название.`;
    } else {
      status.textContent = `Показано заклинаний: ${found.length}`;
    }
    list.replaceChildren();
    for (const spell of found) {
      const card = h("button", { class: "card" });
      const main = h("div", { class: "card__main" });
      main.append(h("div", { class: "card__title", textContent: spell.displayText }));
      card.append(main);
      card.addEventListener("click", () =>
        openSpellPreview(app, modal, characterName, spell),
      );
      list.append(card);
    }
  };

  const rebuildChips = (): void => {
    filterPanel.replaceChildren();
    filterPanel.append(
      filterChip("Все", searchAllSelected, () => {
        searchAllSelected = true;
        searchSelectedSections.clear();
        rebuildChips();
        refreshResults();
      }),
    );
    const reset = h("button", { class: "btn--chip", textContent: "Сбросить" });
    reset.addEventListener("click", () => {
      searchAllSelected = true;
      searchSelectedSections.clear();
      rebuildChips();
      refreshResults();
    });
    filterPanel.append(reset);
    for (const section of allSections()) {
      const chip = filterChip(section, searchSelectedSections.has(section), () => {
        if (searchSelectedSections.has(section)) {
          searchSelectedSections.delete(section);
        } else {
          searchSelectedSections.add(section);
        }
        searchAllSelected = searchSelectedSections.size === 0;
        rebuildChips();
        refreshResults();
      });
      filterPanel.append(chip);
    }
  };

  input.addEventListener("input", refreshResults);
  rebuildChips();
  refreshResults();
}

function openSpellPreview(
  app: App,
  parentModal: ReturnType<typeof openModal>,
  characterName: string,
  spell: Spell,
): void {
  const modal = openModal(spell.name);
  const bodyHost = h("div");
  bodyHost.append(h("p", { class: "muted", textContent: "Загрузка описания…" }));
  const actionsHost = h("div", { style: { marginTop: "12px" } });
  modal.body.append(
    h("p", {
      class: "eyebrow",
      textContent: spell.displayText,
    }),
    bodyHost,
    actionsHost,
  );
  let blocks: ReturnType<typeof app.store.getDescription> = [];

  const addToBook = (): void => {
    if (!app.store.hasSpell(characterName, spell)) {
      app.store.addSpell(characterName, spell);
      if (blocks.length) {
        app.store.setDescription(spell, blocks);
        void app.store.save();
        void ensureCreatureLinks(app, Object.keys(creatureLinks(blocks)));
      }
    }
    modal.close("programmatic");
    parentModal.close("programmatic");
    app.refresh({ preserveScroll: true });
  };

  void (async () => {
    blocks = app.store.getDescription(spell);
    if (!blocks.length) {
      let link = spell.link.trim();
      if (!link) {
        link = linkForSpellName(spell.name);
        if (link) spell.link = link;
      }
      if (link) {
        const [ok, fetched] = await fetchSpellDescription(link);
        if (ok) blocks = fetched;
      }
    }
    bodyHost.replaceChildren();
    if (blocks.length) {
      const closePreview = (): void => {
        modal.close("programmatic");
        parentModal.close("programmatic");
      };
      bodyHost.append(
        renderBlocks(blocks, {
          onCreature: (path, name) => {
            closePreview();
            app.openCreature(path, name);
          },
          onSpell: (path, name) => {
            closePreview();
            app.openSpell(path, name);
          },
          onItem: (id) => {
            closePreview();
            app.openItem(id);
          },
          onBestiary: (href) => {
            closePreview();
            app.openBestiaryLink(href);
          },
        }),
      );
    } else {
      bodyHost.append(
        h("p", {
          class: "empty",
          textContent: "Не удалось загрузить описание. Проверьте подключение.",
        }),
      );
    }
    actionsHost.replaceChildren();
    if (app.store.hasSpell(characterName, spell)) {
      actionsHost.append(
        h("p", { class: "muted", textContent: "Заклинание уже добавлено" }),
      );
    } else {
      const addButton = h("button", {
        class: "btn btn--block",
        textContent: "Добавить в книгу",
      });
      addButton.addEventListener("click", addToBook);
      actionsHost.append(addButton);
    }
  })();
}


