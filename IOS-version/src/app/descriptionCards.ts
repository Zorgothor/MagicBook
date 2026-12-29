/** Общие карточки описаний (заклинания, существа, предметы) и переходы по ссылкам. */

import type { App } from "./app";
import type { Block } from "../core/description";
import { creatureLinks, itemId } from "../core/description";
import { Spell } from "../core/spells";
import type { MagicItemRecord } from "../core/store";
import { fetchCreatureDetails } from "../net/bestiaryApi";
import { getItem, getItemDetails } from "../net/magicItemsApi";
import {
  fetchSpellDescription,
  findSpellByLinkOrName,
  getSpellsCatalog,
} from "../net/spellsApi";
import { h } from "../ui/dom";
import { confirmModal, openModal, type Modal } from "../ui/modal";
import { renderBlocks, type LinkHandlers } from "../ui/render";
import { showSceneChooser } from "./sections/dmTools";

export type CardDescriptor =
  | { kind: "spell"; path: string; name?: string; characterName?: string }
  | { kind: "creature"; path: string; name?: string }
  | { kind: "item"; id: string; title?: string }
  | {
      kind: "character-item";
      characterName: string;
      instanceId: string;
      itemId: string;
    };

export interface CardOpenOptions {
  restoreScrollTop?: number;
}

interface SpellCacheEntry {
  name: string;
  blocks: Block[];
}

const spellCache = new Map<string, SpellCacheEntry>();

function normalizeSpellPath(path: string): string {
  const value = String(path ?? "").trim();
  if (!value) return "";
  if (!value.startsWith("/") && !/^https?:\/\//i.test(value)) return value;
  return value.endsWith("/") ? value : value + "/";
}

function isSpellUrl(value: string): boolean {
  return value.startsWith("/spells/") || /^https?:\/\//i.test(value);
}

function spellTitle(app: App, path: string, fallback?: string): string {
  const cached = spellCache.get(path);
  if (cached?.name) return cached.name;
  const title = String(fallback ?? "").trim();
  if (title && !/^\/spells\//i.test(title)) return title;
  for (const character of app.store.characters) {
    for (const spell of character.spells) {
      if (spell.link.trim() === path && spell.name.trim()) return spell.name;
    }
  }
  return title || "Заклинание";
}

async function resolveSpellKey(
  app: App,
  path: string,
  fallbackName?: string,
): Promise<{ key: string; name: string }> {
  let key = normalizeSpellPath(path);
  let name = fallbackName || (isSpellUrl(key) ? "" : key);
  if (!isSpellUrl(key)) {
    name = name || key;
    const [ok] = await getSpellsCatalog();
    if (ok) {
      const found = findSpellByLinkOrName("", name);
      if (found && found.link) {
        key = normalizeSpellPath(found.link);
        name = found.name || name;
        for (const character of app.store.characters) {
          for (const owned of character.spells) {
            if (!owned.link.trim() && owned.name.toLowerCase() === name.toLowerCase()) {
              owned.link = key;
              await app.store.save();
            }
          }
        }
      }
    }
  }
  return { key, name };
}

async function loadSpellBlocks(
  app: App,
  path: string,
  fallbackName?: string,
): Promise<{ name: string; blocks: Block[] }> {
  const resolved = await resolveSpellKey(app, path, fallbackName);
  const key = resolved.key;
  const cached = spellCache.get(key);
  if (cached && cached.blocks.length) {
    if (fallbackName && !cached.name) cached.name = fallbackName;
    return { name: spellTitle(app, key, fallbackName), blocks: cached.blocks };
  }
  const spell = isSpellUrl(key)
    ? new Spell(0, resolved.name || fallbackName || "", 0, false, key)
    : new Spell(0, resolved.name || fallbackName || key, 0, false, "");
  let blocks = app.store.getDescription(spell);
  if (!blocks.length && isSpellUrl(key)) {
    const [ok, fetched] = await fetchSpellDescription(key);
    if (ok && fetched.length) {
      blocks = fetched;
      const name = spellTitle(app, key, fallbackName || resolved.name);
      spellCache.set(key, { name, blocks });
      if (app.store.isSpellOwned(spell)) {
        app.store.setDescription(spell, blocks);
        await app.store.save();
      }
      void ensureCreatureLinks(app, Object.keys(creatureLinks(blocks)));
    }
  } else if (blocks.length) {
    spellCache.set(key, {
      name: spellTitle(app, key, fallbackName || resolved.name),
      blocks,
    });
  }
  return { name: spellTitle(app, key, fallbackName || resolved.name), blocks };
}

const creatureLoading = new Set<string>();

/** Подгружает существ по ссылкам из описаний (как ensureCreatures в Android). */
export async function ensureCreatureLinks(
  app: App,
  paths: string[],
): Promise<void> {
  for (const raw of paths) {
    const path = String(raw ?? "").trim();
    if (!path || app.store.getCreature(path) || creatureLoading.has(path)) {
      continue;
    }
    creatureLoading.add(path);
    try {
      const [ok, details] = await fetchCreatureDetails(path);
      if (ok && details && details.blocks.length) {
        app.store.setCreature(path, details.name, details.blocks as Block[]);
        await app.store.save();
      }
    } finally {
      creatureLoading.delete(path);
    }
  }
}

async function loadCreatureBlocks(
  app: App,
  path: string,
  fallbackName?: string,
): Promise<{ name: string; blocks: Block[] }> {
  const cached = app.store.getCreature(path);
  if (cached && cached.blocks.length) {
    return { name: cached.name || fallbackName || "Существо", blocks: cached.blocks };
  }
  const [ok, details] = await fetchCreatureDetails(path);
  if (ok && details && details.blocks.length) {
    const blocks = details.blocks as Block[];
    const name = details.name || fallbackName || "Существо";
    app.store.setCreature(path, name, blocks);
    await app.store.save();
    return { name, blocks };
  }
  return { name: fallbackName || cached?.name || "Существо", blocks: [] };
}

interface ItemDetails {
  id: string;
  name: string;
  link: string;
  blocks: Block[];
}

async function loadItemRecord(
  app: App,
  identifier: string,
  fallbackTitle?: string,
): Promise<{ key: string; record: MagicItemRecord | null; details: ItemDetails | null }> {
  const key = itemId(identifier) || identifier;
  const existing = app.store.getMagicItem(key);
  if (existing && existing.blocks.length) {
    return { key, record: existing, details: null };
  }
  const [ok, details] = await getItemDetails(identifier);
  if (ok && details && details.blocks.length) {
    const catalogItem = await getItem(details.id || key);
    const record = app.store.cacheMagicItem(
      key || details.id,
      details.name || fallbackTitle || "",
      details.link || identifier,
      catalogItem?.types ?? null,
      catalogItem?.rarities ?? null,
      catalogItem?.attunements ?? null,
      details.blocks,
    );
    await app.store.save();
    return {
      key: itemId(key || details.id) || key,
      record: record ?? app.store.getMagicItem(details.id || key),
      details: {
        id: itemId(details.id || key) || key,
        name: details.name,
        link: details.link,
        blocks: details.blocks,
      },
    };
  }
  return { key, record: existing ?? null, details: null };
}

function initialCardTitle(descriptor: CardDescriptor, app: App): string {
  switch (descriptor.kind) {
    case "spell":
      return spellTitle(app, normalizeSpellPath(descriptor.path), descriptor.name);
    case "creature":
      return (
        descriptor.name ||
        app.store.getCreature(descriptor.path)?.name ||
        "Существо"
      );
    case "item":
      return (
        app.store.getMagicItem(descriptor.id)?.name ||
        descriptor.title ||
        "Магический предмет"
      );
    case "character-item": {
      const instance = app.store.getCharacterItem(
        descriptor.characterName,
        descriptor.instanceId,
      );
      if (instance) {
        return app.store.characterItemDisplayName(descriptor.characterName, instance);
      }
      return app.store.getMagicItem(descriptor.itemId)?.name || "Магический предмет";
    }
  }
}

/** Обработчики всех типов внутренних ссылок описаний (единые для всех разделов). */
export function descriptionHandlers(app: App): LinkHandlers {
  return {
    onCreature: (path, name) => app.openCreature(path, name ?? undefined),
    onSpell: (path, name) => app.openSpell(path, name ?? undefined),
    onItem: (id) => app.openItem(id),
    onBestiary: (href) => app.openBestiaryLink(href),
  };
}

/** Открывает карточку описания по общему дескриптору. */
export function openCardDescriptor(
  app: App,
  descriptor: CardDescriptor,
  opts: CardOpenOptions = {},
): Modal {
  const token = {};
  let modal!: Modal;
  modal = openModal(initialCardTitle(descriptor, app), {
    onClose: (reason) => {
      app.clearActiveCard(token);
      if (reason === "user") {
        app.restorePreviousContext();
      }
    },
  });
  app.registerActiveCard(token, descriptor, modal.body, modal.close);

  const descHost = h("div");
  descHost.append(h("p", { class: "muted", textContent: "Загрузка…" }));
  const actionsHost = h("div", { style: { marginTop: "12px" } });
  modal.body.append(descHost, actionsHost);

  const renderBody = (blocks: Block[]): void => {
    descHost.replaceChildren();
    if (blocks.length) {
      descHost.append(renderBlocks(blocks, descriptionHandlers(app)));
    } else {
      descHost.append(
        h("p", {
          class: "empty",
          textContent: "Не удалось загрузить описание. Проверьте подключение.",
        }),
      );
    }
    if (opts.restoreScrollTop != null) {
      modal.body.scrollTop = Math.max(0, opts.restoreScrollTop);
    }
  };

  if (descriptor.kind === "spell") {
    const path = normalizeSpellPath(descriptor.path);
    void loadSpellBlocks(app, path, descriptor.name).then(({ name, blocks }) => {
      modal.setTitle(name);
      renderBody(blocks);
      const characterName = descriptor.characterName;
      if (characterName && app.store.getCharacter(characterName)) {
        const spell = new Spell(0, name, 0, false, path);
        if (app.store.hasSpell(characterName, spell)) {
          const remove = h("button", {
            class: "btn btn--danger btn--block",
            textContent: "Удалить из книги",
          });
          remove.addEventListener("click", () => {
            confirmModal(
              "Удалить заклинание",
              `Удалить «${name}» из книги персонажа «${characterName}»?`,
              "Удалить",
              () => {
                app.store.deleteSpell(characterName, spell);
                modal.close("programmatic");
                app.refresh({ preserveScroll: true });
              },
              { danger: true },
            );
          });
          actionsHost.append(remove);
        }
      }
    });
    return modal;
  }

  if (descriptor.kind === "creature") {
    void loadCreatureBlocks(app, descriptor.path, descriptor.name).then(
      ({ name, blocks }) => {
        modal.setTitle(name);
        renderBody(blocks);
        const focus = h("button", {
          class: "btn btn--secondary btn--block",
          textContent: "Открыть в бестиарии",
        });
        focus.addEventListener("click", () => {
          modal.close("programmatic");
          app.pendingBestiaryFocus = descriptor.path;
          app.show("bestiary");
        });
        const toScene = h("button", {
          class: "btn btn--block",
          textContent: "Добавить в боевую сцену",
        });
        toScene.addEventListener("click", () => {
          modal.close("programmatic");
          showSceneChooser(app, descriptor.path, name);
        });
        actionsHost.append(focus, h("div", { style: { height: "8px" } }), toScene);
      },
    );
    return modal;
  }

  if (descriptor.kind === "item") {
    void loadItemRecord(app, descriptor.id, descriptor.title).then(
      ({ record }) => {
        const title = record?.name || descriptor.title || "Магический предмет";
        modal.setTitle(title);
        renderBody(record?.blocks ?? []);
        const assign = h("button", {
          class: "btn btn--block",
          textContent: "Выдать персонажу",
        });
        assign.addEventListener("click", () => {
          modal.close("programmatic");
          void assignItemToCharacter(app, {
            id: itemId(record?.link || descriptor.id) || descriptor.id,
            name: record?.name || title,
            link: record?.link || descriptor.id,
            blocks: record?.blocks ?? [],
          });
        });
        actionsHost.append(assign);
      },
    );
    return modal;
  }

  // Конкретный экземпляр предмета персонажа.
  const characterName = descriptor.characterName;
  const instanceId = descriptor.instanceId;
  const record = app.store.getMagicItem(descriptor.itemId);
  if (record && record.blocks.length) {
    const instance = app.store.getCharacterItem(characterName, instanceId);
    modal.setTitle(
      (instance
        ? app.store.characterItemDisplayName(characterName, instance)
        : record.name) || record.name,
    );
    renderBody(record.blocks);
    addInstanceActions(app, characterName, instanceId, actionsHost);
    addInstanceAssignAction(app, characterName, descriptor.itemId, actionsHost);
    return modal;
  }
  void loadItemRecord(app, descriptor.itemId).then(({ record: loaded }) => {
    const instance = app.store.getCharacterItem(characterName, instanceId);
    if (instance) {
      modal.setTitle(app.store.characterItemDisplayName(characterName, instance));
    } else if (loaded?.name) {
      modal.setTitle(loaded.name);
    }
    renderBody(loaded?.blocks ?? record?.blocks ?? []);
    addInstanceActions(app, characterName, instanceId, actionsHost);
    addInstanceAssignAction(app, characterName, descriptor.itemId, actionsHost);
  });
  return modal;
}

function addInstanceActions(
  app: App,
  characterName: string,
  instanceId: string,
  host: HTMLElement,
): void {
  const button = h("button", { class: "btn btn--block" });
  const refresh = (): void => {
    const current = app.store.getCharacterItem(characterName, instanceId);
    const enabled = Boolean(current?.chargesEnabled);
    button.textContent = enabled ? "Удалить заряды" : "Добавить заряды";
    button.className = enabled
      ? "btn btn--danger btn--block"
      : "btn btn--block";
  };
  refresh();
  button.addEventListener("click", () => {
    const current = app.store.getCharacterItem(characterName, instanceId);
    if (!current) return;
    app.store.setCharacterItemChargesEnabled(
      characterName,
      instanceId,
      !current.chargesEnabled,
    );
    refresh();
    app.refresh({ preserveScroll: true });
  });
  host.append(button);
}

function addInstanceAssignAction(
  app: App,
  characterName: string,
  itemKey: string,
  host: HTMLElement,
): void {
  const record = app.store.getMagicItem(itemKey);
  const button = h("button", {
    class: "btn btn--block",
    textContent: "Выдать персонажу",
    style: { marginTop: "8px" },
  });
  button.addEventListener("click", () => {
    void assignItemToCharacter(
      app,
      {
        id: itemId(record?.link || itemKey) || itemKey,
        name: record?.name || record?.link || itemKey,
        link: record?.link || `/items/${itemId(itemKey) || itemKey}/`,
        blocks: record?.blocks ?? [],
      },
      characterName,
    );
  });
  host.append(button);
}

// ---------- Выдача предмета персонажу ----------

export interface AssignableItem {
  id: string;
  name: string;
  link: string;
  blocks: Block[];
}

function chooseCharacter(names: string[]): Promise<string | null> {
  return new Promise((resolve) => {
    let chosen: string | null = null;
    const modal = openModal("Кому выдать предмет?", {
      onClose: (reason) => {
        if (reason === "user") resolve(chosen);
      },
    });
    for (const name of names) {
      const row = h("button", { class: "card" });
      const main = h("div", { class: "card__main" });
      main.append(h("div", { class: "card__title", textContent: name }));
      row.append(main);
      row.addEventListener("click", () => {
        chosen = name;
        modal.close("user");
      });
      modal.body.append(row);
    }
  });
}

function explainNoCharacters(): void {
  const modal = openModal("Нужен персонаж");
  modal.body.append(
    h("p", {
      class: "desc__p",
      textContent:
        "Сначала создайте персонажа в разделе «Книга заклинаний» — затем вернитесь и выдайте предмет.",
    }),
  );
  const ok = h("button", { class: "btn btn--block", textContent: "Понятно" });
  ok.addEventListener("click", () => modal.close("user"));
  modal.body.append(h("div", { style: { height: "8px" } }), ok);
}

export async function assignItemToCharacter(
  app: App,
  details: AssignableItem,
  preferredCharacter?: string,
): Promise<void> {
  const catalogItem = await getItem(details.id);
  const fromCharacter = app.pendingAssignCharacter;
  app.pendingAssignCharacter = null;

  let target =
    preferredCharacter && app.store.getCharacter(preferredCharacter)
      ? preferredCharacter
      : fromCharacter && app.store.getCharacter(fromCharacter)
        ? fromCharacter
        : null;
  if (!target) {
    const names = app.store.listCharacters();
    if (names.length === 0) {
      explainNoCharacters();
      return;
    }
    if (names.length === 1) {
      target = names[0];
    } else {
      target = await chooseCharacter(names);
    }
  }
  if (!target) return;

  const instance = app.store.addCharacterItem(
    target,
    details.id,
    details.name,
    details.link,
    catalogItem?.types ?? null,
    catalogItem?.rarities ?? null,
    catalogItem?.attunements ?? null,
    details.blocks,
  );
  await app.store.save();
  if (!details.blocks.length) {
    void ensureItemDetailsCached(app, details.id);
  }
  app.showToast(`Предмет выдан персонажу «${target}»`);
  if (fromCharacter && !preferredCharacter) {
    app.openCharacterItems(fromCharacter);
  } else {
    app.refresh({ preserveScroll: true });
  }
  void instance;
}

/** Подгружает и кэширует описание предмета (для списка предметов и быстрой выдачи). */
export async function ensureItemDetailsCached(
  app: App,
  identifier: string,
): Promise<boolean> {
  const key = itemId(identifier) || identifier;
  const existing = app.store.getMagicItem(key);
  if (existing && existing.blocks.length) return false;
  const loaded = await loadItemRecord(app, identifier);
  return Boolean(loaded.record?.blocks?.length);
}
