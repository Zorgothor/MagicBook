/** Раздел «Бестиарий». */

import type { App } from "../app";
import { getBestiary, fetchCreatureDetails } from "../../net/bestiaryApi";
import { matchesName } from "../../core/textSearch";
import { h, eyebrow, sectionTitle } from "../../ui/dom";
import { icon } from "../../ui/icons";
import { filterBar } from "../../ui/filter";
import { openModal } from "../../ui/modal";
import { renderBlocks } from "../../ui/render";
import { showSceneChooser } from "./dmTools";

export function renderBestiary(app: App): HTMLElement {
  const root = h("div");

  root.append(eyebrow("Бестиарий — D&D 5E"), sectionTitle("Бестиарий"));

  const pending = app.pendingCreature;
  app.pendingCreature = null;

  const search = h("input", {
    class: "input",
    type: "search",
    placeholder: "Поиск существа…",
  });
  const list = h("div", { class: "list", style: { marginTop: "10px" } });
  const status = h("p", { class: "muted", textContent: "Загрузка каталога…" });
  const filtersBox = h("div");
  root.append(search, filtersBox, status, list);

  void (async () => {
    const [ok, bestiary] = await getBestiary();
    if (!ok || !bestiary) {
      status.textContent = "";
      list.append(
        h("p", {
          class: "error-text",
          textContent: "Не удалось загрузить каталог dnd.su. Проверьте подключение.",
        }),
      );
      return;
    }
    status.textContent = "";

    const state = { cr: "", size: "", type: "" };
    filtersBox.append(
      filterBar([
        { options: [...bestiary.crValues], placeholder: "Опасность", onChange: (v) => { state.cr = v; render(); } },
        { options: [...bestiary.sizeOrder], placeholder: "Размер", onChange: (v) => { state.size = v; render(); } },
        { options: [...bestiary.typeOrder], placeholder: "Вид", onChange: (v) => { state.type = v; render(); } },
      ]),
    );

    const render = (): void => {
      const found = bestiary.creatures
        .filter((c) => {
          if (!matchesName(c.name, search.value)) return false;
          if (state.cr && c.cr !== state.cr) return false;
          if (state.size && !c.sizes.includes(state.size)) return false;
          if (state.type && !c.types.includes(state.type)) return false;
          return true;
        })
        .slice(0, 80);
      list.replaceChildren();
      if (!found.length) {
        list.append(h("p", { class: "empty", textContent: "Ничего не найдено." }));
        return;
      }
      for (const creature of found) {
        list.append(h("li", {}, creatureCard(app, creature)));
      }
    };
    search.addEventListener("input", render);
    render();
    if (pending) {
      openCreature(app, pending, "");
    }
  })();

  return root;
}

function creatureCard(
  app: App,
  creature: { link: string; name: string; sizes: string[]; types: string[]; cr: string },
): HTMLElement {
  const li = h("li", { class: "row", style: { alignItems: "stretch" } });

  const card = h("button", { class: "card", style: { flex: 1, width: "auto" } });
  const main = h("div", { class: "card__main" });
  main.append(
    h("div", { class: "card__title", textContent: creature.name }),
    h("div", {
      class: "card__sub",
      textContent: [creature.sizes.join(", "), creature.types.join(", ")].filter(Boolean).join(" · "),
    }),
  );
  card.append(main);
  if (creature.cr) {
    card.append(h("span", { class: "card__meta", textContent: `CR ${creature.cr}` }));
  }
  card.addEventListener("click", () => openCreature(app, creature.link, creature.name));

  const addScene = h("button", { class: "btn--icon", "aria-label": "Добавить в боевую сцену" });
  addScene.append(icon("map", 15));
  addScene.addEventListener("click", (e) => {
    e.stopPropagation();
    showSceneChooser(app, creature.link, creature.name);
  });

  li.append(card, addScene);
  return li;
}

function openCreature(app: App, path: string, fallbackName: string): void {
  const modal = openModal(fallbackName || "Существо");
  modal.body.append(h("p", { class: "muted", textContent: "Загрузка…" }));

  void (async () => {
    const cached = app.store.getCreature(path);
    let blocks = cached?.blocks ?? [];
    if (!blocks.length) {
      const [ok, details] = await fetchCreatureDetails(path);
      if (ok && details) {
        blocks = details.blocks as never[];
        app.store.setCreature(path, details.name, blocks);
        await app.store.save();
      }
    }
    modal.body.replaceChildren();
    if (blocks.length) {
      modal.body.append(
        renderBlocks(blocks, {
          onCreature: (p) => {
            modal.close();
            app.openCreature(p);
          },
          onItem: (id) => {
            modal.close();
            app.openItem(id);
          },
        }),
      );
    } else {
      modal.body.append(
        h("p", { class: "empty", textContent: "Не удалось загрузить существо. Проверьте подключение." }),
      );
    }
  })();
}
