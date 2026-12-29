"""MagicBook — оболочка приложения.

Держит общую плашку MagicBook и переключатель разделов, а содержимое
отдаёт независимым разделам из папки sections.
"""

import os
import sys
import tkinter as tk

BASE = os.path.dirname(os.path.abspath(__file__))
if getattr(sys, "frozen", False):
    BASE = getattr(sys, "_MEIPASS", BASE)

COMMON = os.path.join(BASE, "common")
SECTIONS = os.path.join(BASE, "sections")

# Каждый раздел — самостоятельная папка со своими модулями. Общий
# визуальный набор (theme) лежит в common.
for folder in (COMMON, os.path.join(SECTIONS, "magic-book"),
               os.path.join(SECTIONS, "bestiary"),
               os.path.join(SECTIONS, "magic-items"),
               os.path.join(SECTIONS, "dm-tools")):
    if folder not in sys.path:
        sys.path.insert(0, folder)

import theme  # noqa: E402
import ui as magic_book_ui  # noqa: E402
import bestiary_section  # noqa: E402
import magic_items_section  # noqa: E402
import dm_tools_section  # noqa: E402
import updates  # noqa: E402
import version  # noqa: E402

SECTIONS_ORDER = (
    ("magic-book", "Книга заклинаний"),
    ("bestiary", "Бестиарий"),
    ("magic-items", "Магические предметы"),
    ("dm-tools", "Инструменты Мастера"),
)


class AppShell:
    """Окно приложения: плашка, панель разделов и область содержимого."""

    def __init__(self, root):
        self.root = root
        theme.configure_root(root)
        self.frames = {}
        self.tab_vars = {}
        self.current = None
        self._pending_scene = None
        self._magic_assign_character = None
        self._build_header()

        self.content = tk.Frame(root, bg=theme.COVER_DARK)
        self.content.pack(fill="both", expand=True)
        self.show("magic-book")

    # ---------- Верхняя часть ----------

    def _build_header(self):
        strip = tk.Frame(self.root, bg=theme.COVER_DARK)
        strip.pack(fill="x")
        tk.Frame(strip, bg=theme.GOLD_DARK, height=2).pack(fill="x")
        band = tk.Frame(strip, bg=theme.COVER)
        band.pack(fill="x", padx=10)
        tk.Frame(band, bg=theme.COVER_MID, height=1).pack(fill="x")
        inner = tk.Frame(band, bg=theme.COVER)
        inner.pack(fill="x", padx=10, pady=(8, 6))

        title_layer = tk.Frame(inner, bg=theme.COVER)
        title_layer.pack(fill="x")
        title_column = tk.Frame(title_layer, bg=theme.COVER)
        title_column.pack(fill="x")
        tk.Label(
            title_column, text="MagicBook", font=theme.FONT_TITLE,
            bg=theme.COVER, fg=theme.GOLD_LIGHT,
        ).pack()
        tk.Label(
            title_column, text="ГРИМУАР МАСТЕРА — D&D 5E",
            font=theme.FONT_EYEBROW, bg=theme.COVER,
            fg=theme.GOLD_DARK,
        ).pack(pady=(1, 0))
        tk.Frame(
            title_column, bg=theme.GOLD_DARK, height=1,
            width=theme.scaled(self.root, 210),
        ).pack(pady=(4, 2))
        tk.Label(
            title_column, text="версия {}".format(version.VERSION),
            font=theme.FONT_TINY, bg=theme.COVER, fg=theme.GOLD_DARK,
        ).pack(pady=(1, 0))

        settings = theme.IconButton(
            title_layer, icon="gear", tooltip="Настройки", label="⚙",
            command=self._open_settings, size=24,
            bg=theme.COVER_MID, activebackground=theme.COVER_LIGHT,
            highlightbackground=theme.GOLD_DARK,
            highlightcolor=theme.GOLD, fg=theme.GOLD_LIGHT,
            padx=7, pady=6,
        )
        settings.place(relx=1.0, x=-6, rely=0.5, anchor="e")

        tabs = tk.Frame(inner, bg=theme.COVER)
        tabs.pack(pady=(8, 2))
        for key, label in SECTIONS_ORDER:
            variable = tk.BooleanVar(value=False)
            self.tab_vars[key] = variable
            icon = {"magic-book": "book", "bestiary": "paw",
                    "magic-items": "diamond", "dm-tools": "map"}.get(key)
            chip = theme.NavTab(
                tabs, text=label, variable=variable, icon=icon,
                command=lambda name=key: self._on_nav(name),
            )
            chip.pack(side="left", padx=4)
        tk.Frame(strip, bg=theme.COVER_MID, height=1).pack(fill="x", padx=10)
        tk.Frame(strip, bg=theme.GOLD_DARK, height=2).pack(fill="x")

    def _open_settings(self):
        """Небольшое окно настроек: версия и ручная проверка обновлений."""
        top = tk.Toplevel(self.root)
        theme.prepare_window(top)
        top.protocol("WM_DELETE_WINDOW", lambda: theme.close_window(top))
        top.title("Настройки")
        top.configure(bg=theme.COVER_DARK)
        top.transient(self.root)
        top.resizable(False, False)
        top.bind("<Escape>", lambda event: theme.close_window(top))
        cover, page = theme.book_page(top)
        head = tk.Frame(page, bg=theme.PAGE)
        head.pack(fill="x", padx=24, pady=(16, 2))
        head.grid_columnconfigure(0, weight=1)
        tk.Label(
            head, text="Настройки", font=theme.FONT_NAME,
            bg=theme.PAGE, fg=theme.ACCENT_DARK, anchor="w",
        ).grid(row=0, column=0, sticky="w")
        theme.IconButton(
            head, icon="close", tooltip="Закрыть", label="✕",
            command=lambda: theme.close_window(top), size=17, bg=theme.PAGE,
            activebackground=theme.PAGE_DEEP,
            highlightbackground=theme.PAGE,
            fg=theme.ACCENT,
        ).grid(row=0, column=1, sticky="e")
        theme.eyebrow(
            page, "Параметры гримуара", bg=theme.PAGE,
            color=theme.INK_SOFT,
        ).pack(fill="x", padx=24, pady=(2, 4))
        theme.hline(page, padx=24, pady=(2, 10))

        info = tk.Frame(
            page, bg=theme.PAGE_LIGHT,
            highlightbackground=theme.GOLD_DARK, highlightthickness=1,
        )
        info.pack(fill="x", padx=24)
        info_inner = tk.Frame(info, bg=theme.PAGE_LIGHT)
        info_inner.pack(fill="x", padx=14, pady=12)
        tk.Label(
            info_inner, text="MagicBook", font=theme.FONT_CARD,
            bg=theme.PAGE_LIGHT, fg=theme.INK, anchor="w",
        ).pack(fill="x")
        tk.Label(
            info_inner, text="Версия {}".format(version.VERSION),
            font=theme.FONT_SMALL, bg=theme.PAGE_LIGHT,
            fg=theme.INK_SOFT, anchor="w",
        ).pack(fill="x", pady=(2, 0))
        tk.Label(
            info_inner, text="Книга заклинаний, бестиарий, магические предметы и боевые сцены.",
            font=theme.FONT_TINY, bg=theme.PAGE_LIGHT,
            fg=theme.INK_FAINT, anchor="w",
        ).pack(fill="x", pady=(6, 0))

        theme.ornament(page).pack(fill="x", padx=24, pady=(8, 4))
        theme.BookButton(
            page, text="Проверить обновления", icon="refresh",
            command=lambda: (top.destroy(),
                             updates.check_for_updates(self.root, force=True)),
            font=theme.FONT_BUTTON, padx=12, pady=8,
        ).pack(fill="x", padx=24)
        theme.GhostButton(
            page, text="Закрыть", command=lambda: theme.close_window(top),
            font=theme.FONT_BUTTON, padx=12, pady=8,
        ).pack(fill="x", padx=24, pady=(8, 16))
        top.update_idletasks()
        width = theme.scaled(top, 440)
        height = max(theme.scaled(top, 340), top.winfo_reqheight())
        screen_w = top.winfo_screenwidth()
        screen_h = top.winfo_screenheight()
        x = max(0, min(
            self.root.winfo_rootx()
            + (self.root.winfo_width() - width) // 2,
            screen_w - width))
        y = max(0, min(
            self.root.winfo_rooty()
            + (self.root.winfo_height() - height) // 2,
            screen_h - height))
        top.geometry("{}x{}+{}+{}".format(width, height, x, y))
        try:
            top.grab_set()
        except Exception:
            pass

    def _sync_tabs(self):
        for key, variable in self.tab_vars.items():
            variable.set(key == self.current)

    # ---------- Разделы ----------

    def _frame_for(self, key):
        frame = self.frames.get(key)
        if frame is not None:
            return frame
        frame = tk.Frame(self.content, bg=theme.COVER_DARK)
        if key == "magic-book":
            self.magic_book = magic_book_ui.MagicBookApp(frame, configure=False)
            self.magic_book.bestiary_link_handler = self.open_bestiary_link
            self.magic_book.bestiary_creature_handler = self.open_bestiary_creature
            self.magic_book.scene_adder = self.add_creature_to_scene
            self.magic_book.magic_items_picker = self.open_magic_items_for_character
        elif key == "bestiary":
            self.bestiary = bestiary_section.build(frame)
            controller = getattr(self.bestiary, "bestiary_section", None)
            if controller is not None:
                controller.scene_adder = self.add_creature_to_scene
        elif key == "magic-items":
            self.magic_items = magic_items_section.build(frame)
            controller = getattr(self.magic_items, "magic_items_section", None)
            if controller is not None:
                controller.creature_link_handler = self.open_bestiary_creature
                controller.bestiary_link_handler = self.open_bestiary_link
                controller.assign_handler = self._assign_magic_item
                controller.recipient_resolver = self._magic_recipient_character
                controller.details_loaded_handler = (
                    self._cache_magic_item_details_from_card)
        elif key == "dm-tools":
            manager = getattr(getattr(self, "magic_book", None), "manager", None)
            self.dm_tools = dm_tools_section.build(
                frame, manager, self.open_bestiary_for_scene)
        else:
            raise KeyError(key)
        self.frames[key] = frame
        return frame

    def _bestiary_controller(self):
        frame = self.frames.get("bestiary")
        return getattr(frame, "bestiary_section", None)

    def _dm_tools_controller(self):
        frame = self.frames.get("dm-tools")
        return getattr(frame, "dm_tools_section", None)

    def _magic_items_controller(self):
        frame = self.frames.get("magic-items")
        return getattr(frame, "magic_items_section", None)

    def open_magic_item(self, identifier):
        """Открывает карточку магического предмета по id или ссылке."""
        self.show("magic-items")
        controller = self._magic_items_controller()
        if controller is not None:
            controller.open_item(identifier)

    def _magic_recipient_character(self):
        if self._magic_assign_character:
            return self._magic_assign_character
        book = getattr(self, "magic_book", None)
        return getattr(book, "current_character", None)

    def open_magic_items_for_character(self, character_name):
        """Открывает общий каталог в режиме выдачи предмета персонажу."""
        name = str(character_name or "").strip()
        if not name:
            return
        self._magic_assign_character = name
        self.show("magic-items")
        controller = self._magic_items_controller()
        if controller is not None:
            controller.start_assign(
                name, lambda: self.open_character_items(name))

    def open_character_items(self, character_name):
        """Возвращает к персональному списку магических предметов."""
        name = str(character_name or "").strip()
        book = getattr(self, "magic_book", None)
        if not name or book is None:
            return
        self._magic_assign_character = None
        self.show("magic-book")
        book.open_character_items(name)

    def _assign_magic_item(self, character_name, item):
        book = getattr(self, "magic_book", None)
        manager = getattr(book, "manager", None)
        if manager is None or item is None:
            return None
        item_key = str(getattr(item, "id", "") or "")
        blocks = None
        try:
            from magic_items_api import get_cached_item_details
            details = get_cached_item_details(item_key)
            if details:
                blocks = details.get("blocks") or None
        except Exception:
            blocks = None
        instance = manager.add_character_item(
            character_name,
            item_key,
            name=getattr(item, "name", ""),
            link=getattr(item, "link", ""),
            types=getattr(item, "types", ()),
            rarities=getattr(item, "rarities", ()),
            attunements=getattr(item, "attunements", ()),
            blocks=blocks,
        )
        if instance is not None and book is not None:
            try:
                book.notify_character_items_changed(character_name)
            except Exception:
                pass
        return instance

    def _cache_magic_item_details_from_card(self, name, link, blocks):
        book = getattr(self, "magic_book", None)
        manager = getattr(book, "manager", None)
        if manager is None or not blocks:
            return
        from description import item_id as normalize_item_id
        item_key = normalize_item_id(link)
        if not item_key:
            return
        record = manager.get_magic_item(item_key)
        if record is None:
            return
        manager.cache_magic_item(
            item_key,
            name="" if str(record.get("name") or "").strip() else name,
            link=link,
            types=record.get("types") or None,
            rarities=record.get("rarities") or None,
            attunements=record.get("attunements") or None,
            blocks=blocks,
        )
        manager.save()

    def _on_nav(self, key):
        if key == "magic-items" and self.current == "magic-items":
            controller = self._magic_items_controller()
            if controller is not None:
                controller.cancel_assign()
            self._magic_assign_character = None
        self.show(key)

    def _ensure_dm_tools(self):
        controller = self._dm_tools_controller()
        if controller is None:
            self._frame_for("dm-tools")
            controller = self._dm_tools_controller()
        return controller

    def open_bestiary_for_scene(self, scene_id):
        """Бестиарий в режиме выбора существа для боевой сцены."""
        self._pending_scene = scene_id
        self.show("bestiary")
        controller = self._bestiary_controller()
        if controller is not None:
            controller.start_pick(self._scene_creature_picked)

    def _scene_creature_picked(self, link, name):
        scene_id = self._pending_scene
        self._pending_scene = None
        controller = self._dm_tools_controller()
        if controller is not None and scene_id:
            controller.add_creature(scene_id, link, name)
            self.show("dm-tools")
            controller.open_scene(scene_id)

    def add_creature_to_scene(self, link, name):
        controller = self._ensure_dm_tools()
        if controller is not None:
            controller.choose_scene(link, name, self.open_dm_scene)

    def open_dm_scene(self, scene_id):
        controller = self._ensure_dm_tools()
        self.show("dm-tools")
        if controller is not None:
            controller.open_scene(scene_id)

    def open_bestiary_link(self, href):
        """Открывает Бестиарий и применяет фильтры из ссылки dnd.su."""
        self.show("bestiary")
        controller = self._bestiary_controller()
        if controller is not None:
            controller.open_external_link(href)

    def open_bestiary_creature(self, path):
        """Открывает конкретное существо в контексте Бестиария."""
        self.show("bestiary")
        controller = self._bestiary_controller()
        if controller is not None:
            controller.open_external_creature(path)

    def show(self, key):
        if key not in dict(SECTIONS_ORDER):
            raise KeyError(key)
        if self.current == "bestiary" and key != "bestiary":
            controller = self._bestiary_controller()
            if controller is not None and controller.pick_active:
                controller.cancel_pick()
                self._pending_scene = None
        if self.current == "magic-items" and key != "magic-items":
            controller = self._magic_items_controller()
            if controller is not None:
                controller.cancel_assign()
            self._magic_assign_character = None
        if self.current != key:
            for frame in self.frames.values():
                frame.pack_forget()
            frame = self._frame_for(key)
            frame.pack(fill="both", expand=True)
            self.current = key
        self._sync_tabs()


def main():
    theme.enable_windows_dpi_awareness()
    root = tk.Tk()
    root.title("MagicBook — Книга заклинаний")
    width = min(theme.scaled(root, 1120),
                max(900, root.winfo_screenwidth() - 80))
    height = min(theme.scaled(root, 760),
                 max(600, root.winfo_screenheight() - 120))
    root.geometry("{}x{}".format(width, height))
    root.minsize(
        min(theme.scaled(root, 960), width),
        min(theme.scaled(root, 640), height),
    )
    AppShell(root)
    updates.check_for_updates(root)
    root.mainloop()


if __name__ == "__main__":
    main()
