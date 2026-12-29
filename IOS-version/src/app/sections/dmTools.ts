/** Раздел «Инструменты Мастера»: боевые сцены и инициатива. */

import type { App } from "../app";
import type { Scene, SceneCreature } from "../../core/sceneModel";
import {
  sceneCreatureDead,
  sceneCreatureHpText,
  sceneCreatureIsPlayer,
  sceneInitiativeOrder,
} from "../../core/sceneModel";
import { creatureHitPoints, creaturePath } from "../../core/description";
import { fetchCreature } from "../../net/spellsApi";
import { h, eyebrow, sectionTitle } from "../../ui/dom";
import { icon } from "../../ui/icons";
import { confirmModal, openModal, promptModal } from "../../ui/modal";

let selectedScene: string | null = null;
let scenesOpened = false;
let initiativeOpen = false;
const creatureHpCache = new Map<string, number>();

export interface DmToolsStateSnapshot {
  selectedScene: string | null;
  scenesOpened: boolean;
  initiativeOpen: boolean;
}

export function captureDmToolsState(): DmToolsStateSnapshot {
  return { selectedScene, scenesOpened, initiativeOpen };
}

export function restoreDmToolsState(
  state: DmToolsStateSnapshot | null | undefined,
): void {
  if (!state) return;
  selectedScene = state.selectedScene;
  scenesOpened = state.scenesOpened;
  initiativeOpen = state.initiativeOpen;
}

export function openDmScene(app: App, sceneId: string): void {
  selectedScene = sceneId;
  scenesOpened = true;
  initiativeOpen = false;
  app.show("dm-tools");
}

export function dmToolsHandleBack(app: App): boolean {
  if (selectedScene) {
    selectedScene = null;
    app.refresh();
    return true;
  }
  return false;
}

// ---------- Заполнение HP существ ----------

export async function addCreatureToSceneWithHealth(
  app: App,
  sceneId: string,
  link: string,
  name: string,
  afterAdd?: () => void,
): Promise<void> {
  const key = creaturePath(link) || String(link ?? "").trim();
  if (!key) return;

  const cached = creatureHpCache.get(key);
  if (cached != null && cached > 0 && app.store.getCreature(key) !== null) {
    app.store.addSceneCreature(sceneId, key, name, cached);
    afterAdd?.();
    return;
  }

  const stored = app.store.getCreature(key);
  if (stored) {
    const hp = creatureHitPoints(stored.blocks);
    if (hp != null && hp > 0) {
      creatureHpCache.set(key, hp);
      app.store.addSceneCreature(sceneId, key, name, hp);
      afterAdd?.();
      return;
    }
  }

  const [ok, result] = await fetchCreature(key);
  let hp = -1;
  if (ok && result && result.blocks.length) {
    app.store.setCreature(key, result.name || name, result.blocks);
    await app.store.save();
    const parsed = creatureHitPoints(result.blocks);
    if (parsed != null && parsed > 0) {
      hp = parsed;
      creatureHpCache.set(key, hp);
    }
  }
  app.store.addSceneCreature(sceneId, key, name, hp > 0 ? hp : -1);
  afterAdd?.();
}

export async function ensureSceneHealth(app: App, sceneId: string): Promise<boolean> {
  const scene = app.store.getScene(sceneId);
  if (!scene) return false;
  const missing = new Set<string>();
  for (const creature of scene.creatures) {
    if (!creature.link) continue;
    if (creature.max_hp > 0 && app.store.getCreature(creature.link)) continue;
    if (creatureHpCache.has(creature.link)) continue;
    missing.add(creature.link);
  }
  if (!missing.size) return false;

  const found: Record<string, number> = {};
  for (const link of missing) {
    const [ok, result] = await fetchCreature(link);
    if (ok && result && result.blocks.length) {
      app.store.setCreature(link, result.name || link, result.blocks);
      const hp = creatureHitPoints(result.blocks);
      if (hp != null && hp > 0) {
        creatureHpCache.set(link, hp);
        found[link] = hp;
      }
    }
  }
  if (Object.keys(found).length) {
    await app.store.save();
    return app.store.fillSceneHealth(sceneId, found) > 0;
  }
  return false;
}

// ---------- Рендер ----------

export function renderDmTools(app: App): HTMLElement {
  if (selectedScene && app.store.getScene(selectedScene)) {
    return renderScene(app, selectedScene);
  }
  selectedScene = null;
  initiativeOpen = false;
  if (scenesOpened) {
    return renderSceneList(app);
  }
  return renderTools(app);
}

function renderTools(app: App): HTMLElement {
  const root = h("div");
  root.append(
    eyebrow("Инструменты Мастера — D&D 5E"),
    sectionTitle("Инструменты Мастера"),
    h("p", { class: "eyebrow", style: { margin: "8px 0 6px" }, textContent: "Доступные инструменты" }),
  );

  const card = h("button", { class: "card" });
  const ic = h("div", { class: "card__icon" });
  ic.append(icon("map", 30));
  const main = h("div", { class: "card__main" });
  main.append(
    h("div", { class: "card__title", textContent: "Боевые сцены" }),
    h("div", { class: "card__sub", textContent: "Участники, здоровье и порядок инициативы в одном месте." }),
  );
  card.append(ic, main);
  card.addEventListener("click", () => {
    scenesOpened = true;
    app.refresh();
  });
  root.append(card);

  const btn = h("button", { class: "btn btn--block" });
  btn.append(icon("map", 17), document.createTextNode("Боевые сцены"));
  btn.addEventListener("click", () => {
    scenesOpened = true;
    app.refresh();
  });
  root.append(h("div", { style: { height: "10px" } }), btn);

  root.append(
    h("p", {
      class: "small faint",
      textContent: `Сцен: ${app.store.listScenes().length} · создание сцен и добавление существ из Бестиария.`,
      style: { margin: "8px 2px 10px" },
    }),
  );
  const tip = h("div", { class: "card", style: { flexDirection: "column", alignItems: "stretch", gap: "4px" } });
  tip.append(
    h("p", { class: "eyebrow", textContent: "Подсказка Мастера" }),
    h("div", { class: "card__title", textContent: "Всё под рукой" }),
  );
  for (const [ic, label] of [
    ["map", "Сцены и участники"],
    ["users", "Игроки и их здоровье"],
    ["dot", "Порядок инициативы"],
    ["shield", "Урон и лечение"],
  ] as const) {
    const row = h("div", { class: "row" });
    row.append(icon(ic, 16), h("span", { class: "small", textContent: label }));
    tip.append(row);
  }
  root.append(tip);
  return root;
}

function renderSceneList(app: App): HTMLElement {
  const root = h("div");

  const back = h("button", { class: "btn btn--secondary btn--sm", textContent: "К инструментам" });
  back.prepend(icon("back", 15));
  back.addEventListener("click", () => {
    scenesOpened = false;
    app.refresh();
  });
  root.append(h("div", { style: { marginBottom: "6px" } }, back));

  root.append(eyebrow("Боевые сцены"));

  const list = h("ul", { class: "list" });
  const scenes = app.store.listScenes();
  if (!scenes.length) {
    const empty = h("div", { class: "card", style: { justifyContent: "center" } });
    const inner = h("div", { class: "empty" });
    const ic = h("div", { class: "card__icon", style: { color: "var(--gold-dark)" } });
    ic.append(icon("map", 32));
    inner.append(ic, h("p", { textContent: "Сцен пока нет. Создайте первую боевую сцену." }));
    empty.append(inner);
    list.append(h("li", {}, empty));
  } else {
    for (const scene of scenes) {
      list.append(h("li", {}, sceneCard(app, scene)));
    }
  }
  root.append(list);

  const create = h("button", { class: "btn btn--block" });
  create.append(icon("plus", 17), document.createTextNode("Создать боевую сцену"));
  create.addEventListener("click", async () => {
    const name = await promptModal("Новая боевая сцена", {
      placeholder: "Название сцены",
      submitLabel: "Создать",
    });
    const scene = app.store.createScene(name || null);
    selectedScene = scene.id;
    initiativeOpen = false;
    app.refresh();
  });

  root.append(h("div", { style: { height: "10px" } }), create);
  return root;
}

function sceneCard(app: App, scene: Scene): HTMLElement {
  const card = h("button", { class: "card" });
  const ic = h("div", { class: "card__icon" });
  ic.append(icon("map", 23));
  const main = h("div", { class: "card__main" });
  main.append(
    h("div", { class: "card__title", textContent: scene.name }),
    h("div", { class: "card__sub", textContent: `${scene.creatures.length} ${people(scene.creatures.length)} · открыть сцену` }),
  );
  card.append(ic, main);
  card.addEventListener("click", () => {
    selectedScene = scene.id;
    initiativeOpen = false;
    app.refresh();
  });

  const deleteBtn = h("button", { class: "btn--icon", "aria-label": "Удалить боевую сцену", style: { color: "var(--danger)" } });
  deleteBtn.append(icon("trash", 16));
  deleteBtn.addEventListener("click", (e) => {
    e.stopPropagation();
    confirmModal(
      "Удалить боевую сцену",
      `Удалить сцену «${scene.name}»?\n\nЕё участники и сохранённое здоровье будут удалены.`,
      "Удалить",
      () => {
        app.store.deleteScene(scene.id);
        app.refresh();
      },
      { danger: true },
    );
  });

  const li = h("li", { class: "row", style: { alignItems: "stretch" } });
  card.style.flex = "1";
  card.style.width = "auto";
  li.append(card, deleteBtn);
  return li;
}

function renderScene(app: App, sceneId: string): HTMLElement {
  const scene = app.store.getScene(sceneId);
  if (!scene) {
    selectedScene = null;
    return renderSceneList(app);
  }
  const root = h("div");

  // Навигация
  const nav = h("div", { class: "row row--between", style: { marginBottom: "6px" } });
  const back = h("button", { class: "btn btn--secondary btn--sm", textContent: "К сценам" });
  back.prepend(icon("back", 15));
  back.addEventListener("click", () => {
    selectedScene = null;
    app.refresh();
  });
  const deleteScene = h("button", { class: "btn btn--danger btn--sm", textContent: "Удалить сцену" });
  deleteScene.prepend(icon("trash", 15));
  deleteScene.addEventListener("click", () => {
    confirmModal(
      "Удалить боевую сцену",
      `Удалить сцену «${scene.name}»?\n\nЕё участники и сохранённое здоровье будут удалены.`,
      "Удалить",
      () => {
        app.store.deleteScene(sceneId);
        selectedScene = null;
        app.refresh();
      },
      { danger: true },
    );
  });
  nav.append(back, deleteScene);
  root.append(nav);

  root.append(eyebrow("Боевая сцена"));

  const titleRow = h("div", { class: "row row--between" });
  const titleSide = h("div", { class: "row" });
  titleSide.append(h("h1", { class: "title title--md", textContent: scene.name }));
  const rename = h("button", { class: "btn--icon", "aria-label": "Изменить название сцены" });
  rename.append(icon("pencil", 16));
  rename.addEventListener("click", async () => {
    const name = await promptModal("Изменить название", {
      initial: scene.name,
      submitLabel: "Сохранить",
    });
    if (name) {
      app.store.renameScene(sceneId, name);
      app.refresh();
    }
  });
  titleSide.append(rename);
  const countPill = h("span", {
    class: "btn--chip",
    textContent: `${scene.creatures.length} ${people(scene.creatures.length)}`,
  });
  titleRow.append(titleSide, countPill);
  root.append(titleRow);

  // Действия
  const actions = h("div", { style: { margin: "6px 0 4px" } });
  const initToggle = h("button", {
    class: "btn btn--secondary btn--block btn--sm",
    textContent: initiativeOpen ? "Скрыть порядок инициативы" : "Показать порядок инициативы",
  });
  initToggle.addEventListener("click", () => {
    initiativeOpen = !initiativeOpen;
    app.refresh();
  });
  actions.append(initToggle);

  const addRow = h("div", { class: "row", style: { marginTop: "5px" } });
  const addCreature = h("button", { class: "btn btn--sm", textContent: "Добавить существо" });
  addCreature.style.flex = "1";
  addCreature.addEventListener("click", () => {
    app.pendingScene = sceneId;
    app.show("bestiary");
  });
  const addPlayer = h("button", { class: "btn btn--secondary btn--sm", textContent: "Добавить игрока" });
  addPlayer.style.flex = "1";
  addPlayer.addEventListener("click", () => void promptAddPlayer(app, sceneId));
  addRow.append(addCreature, addPlayer);
  actions.append(addRow);
  root.append(actions);

  root.append(
    h("p", {
      class: "small faint",
      textContent: "Нажмите на имя, чтобы открыть описание; на HP — изменить здоровье.",
      style: { margin: "4px 0" },
    }),
  );

  if (initiativeOpen) {
    root.append(buildInitiativePanel(app, scene));
  }

  // Список участников
  const list = h("ul", { class: "list" });
  if (!scene.creatures.length) {
    list.append(h("p", { class: "empty", textContent: "В сцене пока нет участников." }));
  } else {
    for (const creature of scene.creatures) {
      list.append(h("li", {}, participantRow(app, sceneId, scene, creature)));
    }
  }
  root.append(list);

  // Заполняем HP отсутствующих существ в фоне.
  void ensureSceneHealth(app, sceneId).then((changed) => {
    if (changed && selectedScene === sceneId) {
      app.refresh();
    }
  });

  return root;
}

function participantRow(
  app: App,
  sceneId: string,
  scene: Scene,
  creature: SceneCreature,
): HTMLElement {
  const player = sceneCreatureIsPlayer(creature);
  const dead = sceneCreatureDead(creature);

  const row = h("div", {
    class: `participant${player ? " participant--player" : ""}`,
  });

  const initInput = h("input", {
    class: "participant__init",
    type: "number",
    min: "0",
    max: "99",
    value: String(creature.initiative),
  });
  initInput.addEventListener("change", () => {
    let value = parseInt(initInput.value, 10);
    if (Number.isNaN(value) || value < 0 || value > 99) {
      initInput.value = String(creature.initiative);
      return;
    }
    app.store.setSceneCreatureInitiativeById(sceneId, creature.id, value);
    app.refresh();
  });

  const name = h("button", {
    class: "participant__name",
    textContent: creatureLabel(creature),
  });
  if (dead) name.classList.add("is-dead");
  name.style.background = "transparent";
  name.style.border = "0";
  name.style.textAlign = "left";
  if (!player) {
    name.addEventListener("click", () =>
      app.openCard({ kind: "creature", path: creature.link, name: creature.name }),
    );
  }

  let playerIcon: HTMLElement | null = null;
  if (player) {
    playerIcon = h("span", { class: "participant__player-icon" });
    playerIcon.append(icon("users", 14));
  }

  const hpBtn = h("button", {
    class: "btn--chip participant__hp",
    textContent: sceneCreatureHpText(creature),
  });
  if (dead) hpBtn.style.color = "var(--ink-soft)";
  hpBtn.addEventListener("click", () => showHpDialog(app, sceneId, creature));

  const duplicate = player
    ? null
    : (() => {
        const b = h("button", { class: "btn--icon", "aria-label": "Дублировать существо" });
        b.append(icon("copy", 15));
        b.addEventListener("click", () => {
          void addCreatureToSceneWithHealth(app, sceneId, creature.link, creature.name, () => {
            app.refresh();
          });
        });
        return b;
      })();

  const del = (() => {
    const b = h("button", { class: "btn--icon", "aria-label": "Удалить участника из сцены", style: { color: "var(--danger)" } });
    b.append(icon("trash", 15));
    b.addEventListener("click", () => {
      const index = scene.creatures.findIndex((c) => c.id === creature.id);
      if (index >= 0) {
        app.store.deleteSceneCreature(sceneId, index);
        app.refresh();
      }
    });
    return b;
  })();

  row.append(initInput, name);
  if (playerIcon) row.append(playerIcon);
  row.append(hpBtn);
  if (duplicate) row.append(duplicate);
  row.append(del);
  return row;
}

function creatureLabel(creature: SceneCreature): string {
  const base = sceneCreatureIsPlayer(creature)
    ? creature.name
    : creature.name.replace(/\s+№\s*\d+\s*$/, "");
  if (creature.number > 0) return `${base} №${creature.number}`;
  return base;
}

function people(count: number): string {
  const mod100 = count % 100;
  const mod10 = count % 10;
  if (mod100 >= 11 && mod100 <= 14) return "участников";
  if (mod10 === 1) return "участник";
  if (mod10 >= 2 && mod10 <= 4) return "участника";
  return "участников";
}

function buildInitiativePanel(app: App, scene: Scene): HTMLElement {
  const panel = h("div", { class: "initiative-panel" });
  panel.append(eyebrow("Порядок инициативы"));

  const order = sceneInitiativeOrder(scene.creatures);
  if (!order.length) {
    panel.append(h("p", { class: "empty", textContent: "Нет участников с инициативой." }));
  } else {
    const blocks = h("div", { class: "initiative-blocks" });
    order.forEach((creature, index) => {
      const block = h("button", { class: "initiative-block" });
      block.append(
        h("span", { class: "initiative-block__number", textContent: String(index + 1) }),
        h("div", { class: "initiative-block__name", textContent: creatureLabel(creature) }),
        h("div", { class: "initiative-block__hp", textContent: sceneCreatureHpText(creature) }),
      );
      block.addEventListener("click", () => showHpDialog(app, scene.id, creature, true));
      blocks.append(block);
    });
    panel.append(blocks);
  }

  const clear = h("button", { class: "btn btn--secondary btn--sm", textContent: "Очистить" });
  clear.addEventListener("click", () => {
    confirmModal(
      "Очистить порядок инициативы",
      "Вы уверены, что хотите очистить порядок инициативы?",
      "Да",
      () => {
        app.store.clearSceneInitiative(scene.id);
        app.refresh();
      },
    );
  });
  panel.append(h("div", { style: { height: "6px" } }), clear);
  return panel;
}

function showHpDialog(
  app: App,
  sceneId: string,
  creature: SceneCreature,
  includeInitiative = false,
): void {
  const modal = openModal(
    includeInitiative ? "Здоровье и инициатива" : "Изменить здоровье",
  );
  const body = modal.body;
  const scene = app.store.getScene(sceneId);
  const index = scene?.creatures.findIndex((c) => c.id === creature.id) ?? -1;
  const maxHp = scene?.creatures[index]?.max_hp ?? -1;
  const hp = maxHp > 0
    ? Math.max(0, Math.min(scene?.creatures[index]?.hp ?? 0, maxHp))
    : 0;
  const errorText = h("p", { class: "error-text", style: { minHeight: "1em" } });

  if (maxHp > 0) {
    body.append(
      h("p", {
        class: "muted",
        textContent: `Текущее здоровье: ${hp}/${maxHp} HP`,
      }),
    );
    const hpInput = h("input", {
      class: "input",
      type: "text",
      inputMode: "numeric",
      placeholder: "Количество HP",
      "aria-label": "Количество HP",
    });
    const actions = h("div", { class: "row" });
    const damage = h("button", {
      class: "btn btn--sm",
      textContent: "Урон",
      style: { flex: "1" },
    });
    const heal = h("button", {
      class: "btn btn--secondary btn--sm",
      textContent: "Лечение",
      style: { flex: "1" },
    });
    const apply = (isHeal: boolean): void => {
      const raw = hpInput.value.trim();
      if (!/^\d+$/.test(raw)) {
        errorText.textContent = "Введите целое число";
        return;
      }
      const amount = parseInt(raw, 10);
      const current = scene?.creatures[index];
      if (!current || index < 0) {
        modal.close("user");
        return;
      }
      const next = isHeal
        ? Math.min(maxHp, current.hp + amount)
        : Math.max(0, current.hp - amount);
      app.store.setSceneCreatureHp(sceneId, index, next);
      modal.close("programmatic");
      app.refresh();
    };
    damage.addEventListener("click", () => apply(false));
    heal.addEventListener("click", () => apply(true));
    actions.append(damage, heal);
    body.append(hpInput, actions);
  } else {
    body.append(
      h("p", { class: "muted", textContent: "Здоровье ещё загружается" }),
    );
    void ensureSceneHealth(app, sceneId);
  }

  if (includeInitiative) {
    body.append(
      h("div", { class: "divider" }),
      h("p", { class: "eyebrow", textContent: "Инициатива (0–99)" }),
    );
    const initInput = h("input", {
      class: "input",
      type: "text",
      inputMode: "numeric",
      "aria-label": "Инициатива",
    });
    initInput.value = String(
      Math.max(0, Math.min(99, creature.initiative)),
    );
    const applyInit = h("button", {
      class: "btn btn--secondary btn--block",
      textContent: "Применить инициативу",
    });
    applyInit.addEventListener("click", () => {
      const raw = initInput.value.trim();
      if (!/^\d+$/.test(raw)) {
        errorText.textContent = "Введите число от 0 до 99";
        return;
      }
      const value = parseInt(raw, 10);
      if (value < 0 || value > 99) {
        errorText.textContent = "Введите число от 0 до 99";
        return;
      }
      app.store.setSceneCreatureInitiativeById(sceneId, creature.id, value);
      modal.close("programmatic");
      app.refresh();
    });
    body.append(initInput, applyInit);
  }
  body.append(errorText);
}

function promptAddPlayer(app: App, sceneId: string): void {
  const modal = openModal("Добавить игрока");
  const nameInput = h("input", {
    class: "input",
    type: "text",
    placeholder: "Имя игрока",
    "aria-label": "Имя игрока",
  });
  const hpInput = h("input", {
    class: "input",
    type: "text",
    inputMode: "numeric",
    "aria-label": "Максимальное HP",
  });
  hpInput.value = "10";
  const errorText = h("p", { class: "error-text", style: { minHeight: "1em" } });
  modal.body.append(
    h("p", { class: "eyebrow", textContent: "Новый участник" }),
    h("p", { class: "small muted", textContent: "Имя игрока" }),
    nameInput,
    h("p", { class: "small muted", textContent: "Максимальное HP" }),
    hpInput,
    errorText,
  );
  const addButton = h("button", { class: "btn btn--block", textContent: "Добавить" });
  addButton.addEventListener("click", () => {
    const name = nameInput.value.trim();
    const rawHp = hpInput.value.trim();
    if (!name) {
      errorText.textContent = "Введите имя игрока";
      return;
    }
    if (!/^\d+$/.test(rawHp) || parseInt(rawHp, 10) <= 0) {
      errorText.textContent = "Введите положительное целое HP";
      return;
    }
    app.store.addScenePlayer(sceneId, name, parseInt(rawHp, 10));
    modal.close("programmatic");
    app.refresh();
  });
  modal.body.append(addButton);
}

export function showSceneChooser(app: App, link: string, name: string): void {
  const modal = openModal("Добавить в боевую сцену");
  const scenes = app.store.listScenes();
  if (!scenes.length) {
    modal.body.append(
      h("p", {
        class: "empty",
        textContent: "Сейчас нет боевых сцен. Создайте первую — и существо сразу окажется в ней.",
      }),
    );
  } else {
    for (const scene of scenes) {
      const btn = h("button", {
        class: "btn btn--secondary btn--block",
        textContent: `${scene.name} · ${scene.creatures.length} ${people(scene.creatures.length)}`,
      });
      btn.addEventListener("click", () => {
        modal.close();
        void addCreatureToSceneWithHealth(app, scene.id, link, name, () => {
          app.showToast(`Добавлено в сцену «${scene.name}»`);
        });
      });
      modal.body.append(btn);
    }
  }
  const createBtn = h("button", { class: "btn btn--block", textContent: "Новая сцена" });
  createBtn.addEventListener("click", () => {
    modal.close();
    const scene = app.store.createScene("");
    void addCreatureToSceneWithHealth(app, scene.id, link, name, () => {
      selectedScene = scene.id;
      initiativeOpen = false;
      app.show("dm-tools");
      app.showToast("Сцена создана, существо добавлено");
    });
  });
  modal.body.append(h("div", { style: { height: "8px" } }), createBtn);
}


