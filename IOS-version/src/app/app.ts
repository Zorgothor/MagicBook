/** Оболочка приложения: книжная рамка, шапка, меню разделов, переключение. */

import { Store } from "../core/store";
import { checkInternet } from "../net/spellsApi";
import { APP_VERSION } from "../version";
import { createBackup, saveBackupFile } from "../backup/export";
import { parseBackupText, restoreBackup } from "../backup/import";
import { h, query, ornament, type Child } from "../ui/dom";
import { icon, type IconName } from "../ui/icons";
import { openModal, confirmModal, type Modal } from "../ui/modal";
import { renderMagicBook } from "./sections/magicBook";
import { renderBestiary } from "./sections/bestiary";
import { renderMagicItems } from "./sections/magicItems";
import { renderDmTools } from "./sections/dmTools";

export type SectionKey = "magic-book" | "bestiary" | "magic-items" | "dm-tools";

const SECTIONS: { key: SectionKey; label: string; icon: IconName }[] = [
  { key: "magic-book", label: "Книга заклинаний", icon: "book" },
  { key: "bestiary", label: "Бестиарий", icon: "paw" },
  { key: "magic-items", label: "Магические предметы", icon: "diamond" },
  { key: "dm-tools", label: "Инструменты Мастера", icon: "map" },
];

const RENDERERS: Record<SectionKey, (app: App) => HTMLElement> = {
  "magic-book": renderMagicBook,
  bestiary: renderBestiary,
  "magic-items": renderMagicItems,
  "dm-tools": renderDmTools,
};

export class App {
  store: Store;
  current: SectionKey = "magic-book";
  statusText = "Проверка связи…";
  statusError = false;

  // Отложенные переходы между разделами (ссылки внутри описаний).
  pendingCreature: string | null = null;
  pendingItem: string | null = null;
  pendingSpell: string | null = null;
  pendingScene: string | null = null;
  pendingAssignCharacter: string | null = null;
  pendingCharacterItems: string | null = null;

  private content: HTMLElement;
  private sectionMenu: HTMLElement | null = null;
  private menuButton: HTMLButtonElement;
  private navChips: Map<SectionKey, HTMLButtonElement>;
  private settingsModal: Modal | null = null;

  constructor(store: Store) {
    this.store = store;
    this.navChips = new Map();

    const root = query(document, "#app");

    const frame = h("div", { class: "frame" });
    const page = h("div", { class: "page" });

    // Шапка
    const header = h("header", { class: "header" });
    const titleLayer = h("div", { class: "header__title-layer" });

    this.menuButton = h("button", {
      class: "header__icon-btn",
      "aria-label": "Разделы",
    });
    this.menuButton.append(icon("map", 24));
    this.menuButton.addEventListener("click", () => this.toggleSectionMenu());

    const titleColumn = h("div", { class: "header__title" });
    const ornamentBox = h("div", { class: "header__ornament" });
    ornamentBox.append(ornament());
    titleColumn.append(
      h("div", { class: "header__name", textContent: "MagicBook" }),
      h("div", { class: "header__sub", textContent: "Гримуар мастера — D&D 5E" }),
      ornamentBox,
    );

    const gear = h("button", { class: "header__icon-btn", "aria-label": "Настройки" });
    gear.append(icon("gear", 24));
    gear.addEventListener("click", () => this.openSettings());

    titleLayer.append(this.menuButton, titleColumn, gear);
    header.append(titleLayer);
    header.append(h("div", { class: "header__line" }));
    header.append(h("div", { class: "header__line header__line--gold" }));

    this.content = h("main", { class: "content" });

    page.append(header, this.content);
    frame.append(page);
    root.append(frame);

    this.show("magic-book");
    void this.checkConnection();
  }

  private async checkConnection(): Promise<void> {
    const online = await checkInternet(5);
    this.statusError = !online;
    this.statusText = online ? "● Онлайн" : "● Не удалось подключиться к dnd.su";
    this.refresh();
  }

  show(key: SectionKey): void {
    this.closeSectionMenu();
    this.current = key;
    this.render();
  }

  refresh(): void {
    this.render();
  }

  private render(): void {
    this.content.replaceChildren();
    const renderer = RENDERERS[this.current];
    this.content.append(renderer(this));
    this.syncChips();
    window.scrollTo(0, 0);
  }

  private syncChips(): void {
    for (const [key, chip] of this.navChips) {
      chip.classList.toggle("is-active", key === this.current);
    }
  }

  private toggleSectionMenu(): void {
    if (this.sectionMenu) {
      this.closeSectionMenu();
      return;
    }
    const menu = h("div", { class: "section-menu" });
    for (const section of SECTIONS) {
      const chip = h("button", {
        class: "nav-chip",
        "aria-label": section.label,
      });
      chip.append(icon(section.icon, 16), document.createTextNode(section.label));
      chip.addEventListener("click", () => this.show(section.key));
      this.navChips.set(section.key, chip);
      menu.append(chip);
    }
    this.syncChips();
    this.sectionMenu = menu;
    const header = this.content.parentElement!.querySelector(".header");
    header!.append(menu);
  }

  private closeSectionMenu(): void {
    if (this.sectionMenu) {
      this.sectionMenu.remove();
      this.sectionMenu = null;
    }
  }

  openCreature(path: string): void {
    this.pendingCreature = path;
    this.show("bestiary");
  }

  openItem(id: string): void {
    this.pendingItem = id;
    this.show("magic-items");
  }

  openSpell(path: string): void {
    this.pendingSpell = path;
    this.show("magic-book");
  }

  openCharacterItems(name: string): void {
    this.pendingCharacterItems = name;
    this.show("magic-book");
  }

  // ---------- Настройки ----------

  openSettings(): void {
    const modal = openModal("Настройки");
    this.settingsModal = modal;
    const body = modal.body;

    body.append(
      h("p", { class: "eyebrow", textContent: "Параметры гримуара" }),
      ornament(),
    );

    const info = h("div", { class: "card", style: { marginBottom: "14px" } });
    const infoMain = h("div", { class: "card__main" });
    infoMain.append(
      h("div", { class: "card__title", textContent: "MagicBook" }),
      h("div", { class: "card__sub", textContent: `Версия ${APP_VERSION}` }),
    );
    info.append(infoMain);
    body.append(info);

    body.append(
      h("div", {
        class: "section-box__title",
        textContent: "Резервное копирование",
      }),
      h("p", {
        class: "hint",
        textContent:
          "Все данные хранятся только на этом устройстве. Экспортируйте копию для переноса или сохранности.",
      }),
    );

    const exportButton = h("button", {
      class: "btn btn--block",
      textContent: "Экспорт резервной копии",
    });
    const importButton = h("button", {
      class: "btn btn--secondary btn--block",
      textContent: "Импорт резервной копии",
    });

    exportButton.addEventListener("click", () => void this.exportBackup());
    importButton.addEventListener("click", () => this.importBackup());

    body.append(exportButton, h("div", { style: { height: "8px" } }), importButton);
  }

  private async exportBackup(): Promise<void> {
    try {
      const data = this.store.serialize();
      const backup = createBackup(data);
      await saveBackupFile(backup);
    } catch (error) {
      this.toast(`Не удалось экспортировать: ${(error as Error).message}`);
    }
  }

  private importBackup(): void {
    const input = document.createElement("input");
    input.type = "file";
    input.accept = "application/json,.json";
    input.style.display = "none";
    document.body.append(input);

    input.addEventListener("change", async () => {
      const file = input.files?.[0];
      input.remove();
      if (!file) return;
      try {
        const text = await file.text();
        const raw = parseBackupText(text);
        this.settingsModal?.close();
        this.settingsModal = null;

        confirmModal(
          "Восстановление резервной копии",
          "Восстановление заменит текущие данные MagicBook данными из выбранного файла. " +
            "Перед продолжением рекомендуется экспортировать текущую резервную копию. Продолжить?",
          "Восстановить",
          async () => {
            try {
              await restoreBackup(this.store, raw);
              this.refresh();
              this.toast("Данные восстановлены.");
            } catch (error) {
              this.toast(`Не удалось восстановить: ${(error as Error).message}`);
            }
          },
          { danger: true },
        );
      } catch (error) {
        this.toast(`Не удалось прочитать файл: ${(error as Error).message}`);
      }
    });

    input.click();
  }

  private toast(message: string): void {
    const modal = openModal("MagicBook");
    modal.body.append(h("p", { class: "desc__p", textContent: message }));
  }
}

export type { Child };
