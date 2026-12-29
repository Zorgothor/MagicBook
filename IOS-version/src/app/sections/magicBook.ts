/** Раздел «Книга заклинаний»: полка героев, заклинания, магические предметы. */

import type { App } from "../app";
import type { CharacterItem, MagicItemRecord } from "../../core/store";
import { Spell, allSections, filterSpells, searchSpells } from "../../core/spells";
import { fetchSpells, fetchSpellDescription } from "../../net/spellsApi";
import * as itemRarity from "../../core/itemRarity";
import { matchesName } from "../../core/textSearch";
import { h, eyebrow, ornament, sectionTitle } from "../../ui/dom";
import { icon } from "../../ui/icons";
import { confirmModal, openModal, promptModal } from "../../ui/modal";
import { renderBlocks } from "../../ui/render";

let selectedCharacter: string | null = null;
let characterTab: "spells" | "items" = "spells";
let spellAllSelected = true;
let spellSelectedSections = new Set<string>();
let spellFiltersCollapsed = false;
let itemsSearchQuery = "";
let itemsTypeSelected = new Set<string>();
let itemsRaritySelected = new Set<string>();
let itemsAttunementSelected = new Set<string>();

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
      `Удалить персонажа «${name}» и все его данные?`,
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
    const visible = spellAllSelected
      ? spells
      : filterSpells(spells, spellSelectedSections);
    if (!visible.length) {
      listBox.append(h("p", { class: "empty", textContent: "Ничего не найдено" }));
      return;
    }
    // Группировка по разделам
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
      const group = groups.get(sectionName)!;
      listBox.append(
        h("p", {
          class: "eyebrow",
          style: { margin: "8px 0 2px" },
          textContent: sectionName,
        }),
      );
      for (const spell of group) {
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
  card.addEventListener("click", () => void openSpellDescription(app, spell));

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

  // Поиск
  const searchInput = h("input", {
    class: "input input--sm",
    type: "search",
    placeholder: "Поиск по названию",
  });
  searchInput.value = itemsSearchQuery;

  const listBox = h("div", { class: "list", style: { marginTop: "8px" } });

  const filterOptions = collectItemFilterOptions(app, items);

  const rebuildList = (): void => {
    listBox.replaceChildren();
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

  searchInput.addEventListener("input", () => {
    itemsSearchQuery = searchInput.value.trim();
    rebuildList();
  });

  box.append(searchInput);

  // Фильтры
  if (filterOptions.type.length || filterOptions.rarity.length || filterOptions.attunement.length) {
    const filterPanel = h("div", { class: "filter-bar" });
    filterPanel.append(
      multiSelect("Тип", filterOptions.type, itemsTypeSelected, rebuildList),
      multiSelect("Редкость", filterOptions.rarity, itemsRaritySelected, rebuildList),
      multiSelect("Настройка", filterOptions.attunement, itemsAttunementSelected, rebuildList),
    );
    box.append(filterPanel);
  }

  box.append(listBox);
  rebuildList();
  return box;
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

function multiSelect(
  label: string,
  options: string[],
  selected: Set<string>,
  onChange: () => void,
): HTMLElement {
  const button = h("button", { class: "btn--chip" });
  const update = (): void => {
    button.textContent = selected.size ? `${label}: ${selected.size}` : label;
    button.classList.toggle("is-active", selected.size > 0);
  };
  update();
  button.addEventListener("click", () => {
    const modal = openModal(label);
    for (const option of options) {
      const row = h("button", { class: "card" });
      const main = h("div", { class: "card__main" });
      main.append(h("div", { class: "card__title", textContent: option }));
      row.append(main);
      if (selected.has(option)) {
        const mark = h("div", { class: "card__meta" });
        mark.append(icon("check", 16));
        row.append(mark);
      }
      row.addEventListener("click", () => {
        if (selected.has(option)) selected.delete(option);
        else selected.add(option);
        modal.close();
        update();
        onChange();
      });
      modal.body.append(row);
    }
    const clearBtn = h("button", { class: "btn btn--secondary btn--block", textContent: "Сбросить" });
    clearBtn.addEventListener("click", () => {
      selected.clear();
      modal.close();
      update();
      onChange();
    });
    modal.body.append(h("div", { style: { height: "8px" } }), clearBtn);
  });
  return button;
}

function itemRow(
  app: App,
  characterName: string,
  instance: CharacterItem,
): HTMLElement {
  const info = app.store.getMagicItem(instance.itemId);
  const li = h("li", { class: "row", style: { alignItems: "stretch" } });

  const card = h("button", { class: "card", style: { flex: 1, width: "auto" } });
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

  // Выбор редкости для «редкость варьируется»
  if (info && itemRarity.isVarying(info.rarities, info.blocks)) {
    const variants = itemRarity.variants(info.blocks);
    if (variants.length) {
      const picker = h("button", {
        class: "btn--chip",
        textContent: instance.rarity ? `Редкость: ${instance.rarity}` : "Редкость: выберите",
      });
      picker.addEventListener("click", () => showRarityDialog(app, characterName, instance, variants));
      main.append(h("div", { style: { marginTop: "4px" } }), picker);
    }
  }

  card.append(diamond, main);
  card.addEventListener("click", () => openItemDetails(app, characterName, instance));

  const actions = h("div", { class: "row", style: { flexDirection: "column", justifyContent: "center", gap: "4px" } });
  if (instance.chargesEnabled) {
    const chargeBtn = h("button", {
      class: "btn--chip",
      textContent: app.store.characterItemChargesText(instance),
      "aria-label": "Заряды",
    });
    chargeBtn.addEventListener("click", () => showChargesDialog(app, characterName, instance));
    actions.append(chargeBtn);
  }
  const deleteBtn = h("button", { class: "btn--icon", "aria-label": "Удалить предмет", style: { color: "var(--danger)" } });
  deleteBtn.append(icon("trash", 16));
  deleteBtn.addEventListener("click", () => {
    confirmModal(
      "Удалить предмет",
      `Удалить «${app.store.characterItemDisplayName(characterName, instance)}» у персонажа?`,
      "Удалить",
      () => {
        app.store.deleteCharacterItem(characterName, instance.id);
        app.refresh();
      },
      { danger: true },
    );
  });
  actions.append(deleteBtn);

  li.append(card, actions);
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
): void {
  const modal = openModal("Заряды");
  const max = instance.chargesMax;
  modal.body.append(
    h("p", { class: "muted", textContent: max > 0 ? `Максимум зарядов: ${max}` : "Максимум зарядов не указан" }),
  );

  const row = h("div", { class: "row row--between" });
  const minus = h("button", { class: "btn btn--secondary btn--sm", textContent: "−" });
  const currentText = h("span", { class: "title title--md" });
  const plus = h("button", { class: "btn btn--sm", textContent: "+" });
  const update = (): void => {
    currentText.textContent = app.store.characterItemChargesText(instance);
  };
  minus.addEventListener("click", () => {
    app.store.setCharacterItemChargesCurrent(characterName, instance.id, instance.chargesCurrent - 1);
    update();
  });
  plus.addEventListener("click", () => {
    app.store.setCharacterItemChargesCurrent(characterName, instance.id, instance.chargesCurrent + 1);
    update();
  });
  row.append(minus, currentText, plus);
  modal.body.append(row);
  update();

  const toggle = h("button", {
    class: "btn btn--secondary btn--block",
    textContent: instance.chargesEnabled ? "Удалить заряды" : "Добавить заряды",
  });
  toggle.addEventListener("click", () => {
    app.store.setCharacterItemChargesEnabled(characterName, instance.id, !instance.chargesEnabled);
    modal.close();
    app.refresh();
  });
  modal.body.append(h("div", { style: { height: "8px" } }), toggle);
}

// ---------- Описание заклинания ----------

async function openSpellDescription(app: App, spell: Spell): Promise<void> {
  const modal = openModal(spell.name);
  modal.body.append(h("p", { class: "muted", textContent: "Загрузка…" }));

  let blocks = app.store.getDescription(spell);
  if (!blocks.length) {
    const [ok, fetched] = await fetchSpellDescription(spell.link);
    if (ok) {
      blocks = fetched;
      app.store.setDescription(spell, fetched);
      await app.store.save();
    }
  }

  modal.body.replaceChildren();
  if (blocks.length) {
    modal.body.append(
      renderBlocks(blocks, {
        onCreature: (path) => {
          modal.close();
          app.openCreature(path);
        },
        onItem: (id) => {
          modal.close();
          app.openItem(id);
        },
      }),
    );
  } else {
    modal.body.append(
      h("p", {
        class: "empty",
        textContent: "Не удалось загрузить описание. Проверьте подключение к dnd.su.",
      }),
    );
  }
}

// ---------- Добавление заклинания ----------

async function addSpell(app: App, characterName: string): Promise<void> {
  const modal = openModal("Добавить заклинание");
  const input = h("input", { class: "input", type: "search", placeholder: "Поиск заклинания…" });
  const list = h("div", { class: "list" });
  modal.body.append(input, list);
  modal.body.append(h("p", { class: "muted", textContent: "Загрузка каталога dnd.su…" }));

  const [ok, spells] = await fetchSpells();
  if (!ok) {
    list.replaceChildren();
    list.append(
      h("p", {
        class: "error-text",
        textContent: "Не удалось загрузить каталог dnd.su. Проверьте подключение.",
      }),
    );
    return;
  }

  const renderResults = (query: string): void => {
    const trimmed = query.trim();
    const found = trimmed ? searchSpells(spells, trimmed).slice(0, 60) : spells.slice(0, 60);
    list.replaceChildren();
    if (!found.length) {
      list.append(h("p", { class: "empty", textContent: "Ничего не найдено." }));
      return;
    }
    for (const spell of found) {
      const card = h("button", { class: "card" });
      const main = h("div", { class: "card__main" });
      main.append(h("div", { class: "card__title", textContent: spell.displayText }));
      card.append(main);
      card.addEventListener("click", () => {
        app.store.addSpell(characterName, spell);
        modal.close();
        app.refresh();
      });
      list.append(card);
    }
  };
  input.addEventListener("input", () => renderResults(input.value));
  renderResults("");
}

// ---------- Детали предмета персонажа ----------

function openItemDetails(
  app: App,
  characterName: string,
  instance: CharacterItem,
): void {
  const name = app.store.characterItemDisplayName(characterName, instance);
  const modal = openModal(name);
  const record = app.store.getMagicItem(instance.itemId);

  if (record && record.blocks && record.blocks.length) {
    modal.body.append(
      renderBlocks(record.blocks, {
        onItem: (id) => {
          modal.close();
          app.openItem(id);
        },
        onCreature: (path) => {
          modal.close();
          app.openCreature(path);
        },
      }),
    );
  }
}
