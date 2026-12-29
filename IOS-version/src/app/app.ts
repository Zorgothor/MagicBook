/** Оболочка приложения: книжная рамка, шапка, меню разделов, переключение. */

import { Store } from "../core/store";
import type { Spell } from "../core/spells";
import { creatureLinks, creaturePath, itemId, spellPath } from "../core/description";
import {
  cachedSpells,
  fetchSpellDescription,
  getSpellsCatalog,
  linkForSpellName,
} from "../net/spellsApi";
import { APP_VERSION } from "../version";
import {
  fetchLatestRelease,
  isNewerVersion,
  releaseNotes,
} from "../net/updateService";
import { createBackup, saveBackupFile } from "../backup/export";
import { parseBackupText, restoreBackup } from "../backup/import";
import { h, query, ornament, type Child } from "../ui/dom";
import { icon, type IconName } from "../ui/icons";
import {
  closeTopModal,
  confirmModal,
  openModal,
  type Modal,
  type ModalCloseReason,
} from "../ui/modal";
import {
  ensureCreatureLinks,
  openCardDescriptor,
  type CardDescriptor,
  type CardOpenOptions,
} from "./descriptionCards";
import {
  backToShelf,
  captureMagicBookState,
  renderMagicBook,
  restoreMagicBookState,
} from "./sections/magicBook";
import {
  captureBestiaryState,
  renderBestiary,
  restoreBestiaryState,
} from "./sections/bestiary";
import {
  captureMagicItemsState,
  renderMagicItems,
  restoreMagicItemsState,
} from "./sections/magicItems";
import {
  captureDmToolsState,
  dmToolsHandleBack,
  openDmScene,
  renderDmTools,
  restoreDmToolsState,
} from "./sections/dmTools";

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

interface NavigationContext {
  section: SectionKey;
  sectionState: unknown;
  contentScrollTop: number;
  card: { descriptor: CardDescriptor; scrollTop: number } | null;
}

interface ActiveCard {
  token: object;
  descriptor: CardDescriptor;
  body: HTMLElement;
  close: (reason?: ModalCloseReason) => void;
}

export class App {
  store: Store;
  current: SectionKey = "magic-book";
  statusText = "Проверка связи…";
  statusError = false;

  // Отложенные переходы между разделами.
  pendingCreature: string | null = null;
  pendingItem: string | null = null;
  pendingSpell: string | null = null;
  pendingScene: string | null = null;
  pendingAssignCharacter: string | null = null;
  pendingCharacterItems: string | null = null;
  pendingBestiaryLink: string | null = null;
  pendingBestiaryFocus: string | null = null;

  private content: HTMLElement;
  private sectionMenu: HTMLElement | null = null;
  private menuButton: HTMLButtonElement;
  private navChips: Map<SectionKey, HTMLButtonElement>;
  private settingsModal: Modal | null = null;
  private activeCard: ActiveCard | null = null;
  private navigationStack: NavigationContext[] = [];
  private sectionScroll = new Map<SectionKey, number>();
  private descriptionsRefreshed = false;
  private updateChecked = false;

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

    this.showSection("magic-book", true);
    this.installBackHandler();
    void this.loadCatalogAndCheckConnection();
  }

  private async loadCatalogAndCheckConnection(): Promise<void> {
    const [ok, spells] = await getSpellsCatalog(false, 6);
    this.statusError = !ok;
    this.statusText = ok ? "● Онлайн" : "● Не удалось подключиться к dnd.su";
    if (spells.length) {
      await this.applyCatalogToSaved(spells);
    }
    this.updateStatusViews();
    void this.checkForUpdates(false);
  }

  private updateStatusViews(): void {
    for (const element of this.content.querySelectorAll<HTMLElement>(".status")) {
      element.textContent = this.statusText;
      element.classList.toggle("is-error", this.statusError);
    }
  }

  private getCatalogCache(): Spell[] {
    return cachedSpells() ?? [];
  }

  private async applyCatalogToSaved(_spells: Spell[]): Promise<void> {
    let changed = false;
    for (const character of this.store.characters) {
      for (const spell of character.spells) {
        if (!spell.link.trim()) {
          const link = linkForSpellName(spell.name);
          if (link) {
            spell.link = link;
            changed = true;
          }
        }
      }
    }
    if (changed) await this.store.save();
    await this.refreshSavedDescriptions();
    await this.ensureStoredCreatures();
  }

  private async refreshSavedDescriptions(): Promise<void> {
    if (this.descriptionsRefreshed) return;
    this.descriptionsRefreshed = true;
    const catalog = this.getCatalogCache();
    if (!catalog.length) return;
    const saved = new Map<string, Spell>();
    for (const character of this.store.characters) {
      for (const spell of character.spells) {
        const link = spell.link.trim() || linkForSpellName(spell.name);
        if (link && !saved.has(link)) {
          spell.link = spell.link.trim() || link;
          saved.set(link, spell);
        }
      }
    }
    if (!saved.size) return;
    let changed = false;
    const creaturePaths = new Set<string>();
    for (const [link, spell] of saved) {
      const [ok, blocks] = await fetchSpellDescription(link);
      if (ok && blocks.length && this.store.isSpellOwned(spell)) {
        this.store.setDescription(spell, blocks);
        changed = true;
        for (const path of Object.keys(creatureLinks(blocks))) {
          creaturePaths.add(path);
        }
      }
    }
    if (changed) await this.store.save();
    if (creaturePaths.size) {
      void ensureCreatureLinks(this, [...creaturePaths]);
    }
  }

  private async ensureStoredCreatures(): Promise<void> {
    const paths = new Set<string>();
    for (const blocks of Object.values(this.store.descriptions)) {
      for (const path of Object.keys(creatureLinks(blocks))) paths.add(path);
    }
    if (paths.size) void ensureCreatureLinks(this, [...paths]);
  }

  private installBackHandler(): void {
    if (typeof window === "undefined" || typeof history === "undefined") return;
    try {
      history.pushState({ magicbook: true }, "", window.location.href);
    } catch {
      return;
    }
    let restoreTimer: number | null = null;
    window.addEventListener("popstate", () => {
      if (!this.handleBack()) return;
      // Не вызываем pushState синхронно внутри popstate: на iOS Safari это
      // ломает интерактивный свайп-назад и даёт чёрный экран на несколько
      // секунд. Возвращаем защитную запись истории после завершения жеста.
      if (restoreTimer !== null) {
        window.clearTimeout(restoreTimer);
      }
      restoreTimer = window.setTimeout(() => {
        restoreTimer = null;
        try {
          history.pushState({ magicbook: true }, "", window.location.href);
        } catch {
          // ignore
        }
      }, 50);
    });
  }

  private handleBack(): boolean {
    if (closeTopModal("user")) return true;
    if (this.current === "bestiary" && this.pendingScene) {
      const sceneId = this.pendingScene;
      this.pendingScene = null;
      openDmScene(this, sceneId);
      return true;
    }
    if (!this.activeCard && this.navigationStack.length > 0) {
      this.restorePreviousContext();
      return true;
    }
    if (this.current === "dm-tools" && dmToolsHandleBack(this)) return true;
    if (this.current !== "magic-book") {
      this.show("magic-book");
      return true;
    }
    if (backToShelf(this)) return true;
    return false;
  }

  /** Ручной переход по меню разделов. */
  show(key: SectionKey): void {
    this.closeSectionMenu();
    this.navigationStack = [];
    if (this.current === "magic-items" && key !== "magic-items") {
      this.pendingAssignCharacter = null;
    }
    if (this.current === "bestiary" && key !== "bestiary" && this.pendingScene) {
      this.pendingScene = null;
    }
    const previousScroll = this.content.scrollTop;
    if (this.current !== key) {
      this.sectionScroll.set(this.current, previousScroll);
    }
    const targetScroll =
      key === this.current
        ? previousScroll
        : (this.sectionScroll.get(key) ?? 0);
    this.current = key;
    this.render({ resetScroll: false });
    this.content.scrollTop = targetScroll;
  }

  private showSection(key: SectionKey, resetScroll: boolean): void {
    this.closeSectionMenu();
    this.current = key;
    this.render({ resetScroll });
  }

  refresh(opts: { preserveScroll?: boolean } = {}): void {
    this.render({
      resetScroll: !opts.preserveScroll,
      preserveScroll: Boolean(opts.preserveScroll),
    });
  }

  private render(
    opts: { resetScroll?: boolean; preserveScroll?: boolean } = {},
  ): void {
    const previousScroll = this.content.scrollTop;
    this.content.replaceChildren();
    const renderer = RENDERERS[this.current];
    this.content.append(renderer(this));
    this.syncChips();
    if (opts.resetScroll) {
      this.content.scrollTop = 0;
      window.scrollTo(0, 0);
    } else if (opts.preserveScroll) {
      this.content.scrollTop = previousScroll;
    }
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

  // ---------- Навигация и контекст переходов ----------

  registerActiveCard(
    token: object,
    descriptor: CardDescriptor,
    body: HTMLElement,
    close: (reason?: ModalCloseReason) => void,
  ): void {
    this.activeCard = { token, descriptor, body, close };
  }

  clearActiveCard(token: object): void {
    if (this.activeCard && this.activeCard.token === token) {
      this.activeCard = null;
    }
  }

  private captureSectionState(section: SectionKey): unknown {
    switch (section) {
      case "magic-book":
        return captureMagicBookState();
      case "bestiary":
        return captureBestiaryState();
      case "magic-items":
        return captureMagicItemsState();
      case "dm-tools":
        return captureDmToolsState();
    }
  }

  private restoreSectionState(section: SectionKey, state: unknown): void {
    switch (section) {
      case "magic-book":
        restoreMagicBookState(state as ReturnType<typeof captureMagicBookState>);
        break;
      case "bestiary":
        restoreBestiaryState(state as ReturnType<typeof captureBestiaryState>);
        break;
      case "magic-items":
        restoreMagicItemsState(state as ReturnType<typeof captureMagicItemsState>);
        break;
      case "dm-tools":
        restoreDmToolsState(state as ReturnType<typeof captureDmToolsState>);
        break;
    }
  }

  private captureContext(): NavigationContext {
    return {
      section: this.current,
      sectionState: this.captureSectionState(this.current),
      contentScrollTop: this.content.scrollTop,
      card: this.activeCard
        ? {
            descriptor: this.activeCard.descriptor,
            scrollTop: this.activeCard.body.scrollTop,
          }
        : null,
    };
  }

  private beginNavigation(): void {
    if (!this.activeCard) return;
    this.navigationStack.push(this.captureContext());
    this.activeCard.close("programmatic");
  }

  restorePreviousContext(): void {
    const context = this.navigationStack.pop();
    if (!context) return;
    this.restoreSectionState(context.section, context.sectionState);
    this.current = context.section;
    this.closeSectionMenu();
    this.render({ resetScroll: false });
    this.content.scrollTop = context.contentScrollTop;
    if (context.card) {
      openCardDescriptor(this, context.card.descriptor, {
        restoreScrollTop: context.card.scrollTop,
      });
    }
  }

  openCard(descriptor: CardDescriptor, opts: CardOpenOptions = {}): Modal {
    return openCardDescriptor(this, descriptor, opts);
  }

  openCreature(path: string, name?: string): void {
    const key = creaturePath(path) || String(path ?? "").trim();
    if (!key) return;
    this.beginNavigation();
    this.pendingCreature = key;
    if (this.current !== "bestiary") {
      this.showSection("bestiary", true);
    }
    this.pendingCreature = null;
    this.openCard({ kind: "creature", path: key, name });
  }

  openItem(id: string, title?: string): void {
    const key = itemId(id) || String(id ?? "").trim();
    if (!key) return;
    this.beginNavigation();
    this.pendingItem = key;
    if (this.current !== "magic-items") {
      this.showSection("magic-items", true);
    }
    this.pendingItem = null;
    this.openCard({ kind: "item", id: key, title });
  }

  openSpell(path: string, name?: string): void {
    const key = spellPath(path) || String(path ?? "").trim();
    if (!key) return;
    this.beginNavigation();
    this.pendingSpell = key;
    if (this.current !== "magic-book") {
      this.showSection("magic-book", true);
    }
    this.pendingSpell = null;
    this.openCard({ kind: "spell", path: key, name });
  }

  openBestiaryLink(href: string): void {
    const value = String(href ?? "").trim();
    if (!value) return;
    this.beginNavigation();
    this.pendingBestiaryLink = value;
    this.showSection("bestiary", true);
  }

  openCharacterItems(name: string): void {
    this.closeSectionMenu();
    this.navigationStack = [];
    this.pendingCharacterItems = name;
    this.current = "magic-book";
    this.render({ resetScroll: true });
  }

  // ---------- Проверка обновлений ----------

  async checkForUpdates(force = false): Promise<void> {
    if (this.updateChecked && !force) return;
    this.updateChecked = true;
    const release = await fetchLatestRelease();
    if (!release || !isNewerVersion(APP_VERSION, release.tag)) return;
    this.showUpdateDialog(release);
  }

  private showUpdateDialog(release: {
    tag: string;
    version: string;
    body: string;
    htmlUrl: string;
  }): void {
    const modal = openModal("Доступно обновление");
    modal.body.append(
      h("p", {
        class: "small muted",
        style: { margin: "0 0 4px" },
        textContent: `Установлена версия ${APP_VERSION}`,
      }),
      h("p", {
        class: "title title--md",
        style: { margin: "0 0 6px" },
        textContent: `Доступна версия ${release.version}`,
      }),
    );
    const notes = releaseNotes(release.body);
    if (notes) {
      modal.body.append(
        h("p", { class: "eyebrow", textContent: "Что нового" }),
        h("p", {
          class: "desc__p",
          style: { whiteSpace: "pre-line" },
          textContent: notes,
        }),
      );
    }
    const later = h("button", { class: "btn btn--ghost", textContent: "Позже" });
    const open = h("button", { class: "btn", textContent: "Страница релиза" });
    later.addEventListener("click", () => modal.close("user"));
    open.addEventListener("click", () => {
      modal.close("user");
      window.open(release.htmlUrl, "_blank", "noopener,noreferrer");
    });
    const footer = h("div", { class: "modal__footer" }, later, open);
    modal.body.parentElement!.append(footer);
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
      h("div", {
        class: "small faint",
        style: { marginTop: "4px" },
        textContent: "Книга заклинаний, бестиарий и боевые сцены.",
      }),
    );
    info.append(infoMain);
    body.append(info);

    const updateButton = h("button", {
      class: "btn btn--block",
      textContent: "Проверить обновления",
    });
    updateButton.addEventListener("click", () => {
      this.settingsModal?.close("user");
      this.settingsModal = null;
      void this.checkForUpdates(true);
    });
    body.append(updateButton, h("div", { style: { height: "12px" } }));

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

  showToast(message: string): void {
    if (typeof document === "undefined") return;
    const toast = h("div", { class: "toast", textContent: message });
    document.body.append(toast);
    setTimeout(() => toast.remove(), 2600);
  }

  private toast(message: string): void {
    this.showToast(message);
  }
}

export type { Child };
