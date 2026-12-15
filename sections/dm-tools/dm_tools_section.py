"""Раздел «Инструменты Мастера»: оболочка и список инструментов."""

import tkinter as tk
from tkinter import ttk

import bestiary_api
import theme
from creature_window import CreatureWindow
from description import creature_path
from initiative import InitiativeMixin
from scene_dialogs import SceneDialogsMixin
from scene_model import *
from scene_screen import SceneScreenMixin
from health import HealthMixin


class DmToolsSection(SceneScreenMixin, InitiativeMixin, SceneDialogsMixin, HealthMixin):
    def __init__(self, parent, manager, on_pick_creature=None):
        self.parent = parent
        self.root = parent.winfo_toplevel()
        self.manager = manager
        self.on_pick_creature = on_pick_creature
        self.current_scene_id = None
        self._hp_cache = {}
        self._hp_loading = set()
        self._detail_windows = {}
        self.initiative_open = False
        self._initiative_scene_id = None
        self._scene_rows = {}
        self._scene_row_names = {}
        self._scene_row_entries = {}
        self._scene_list = None
        self._scene_canvas = None
        self._initiative_panel = None
        self._initiative_container = None
        self._initiative_canvas = None
        self._initiative_blocks = {}
        self._initiative_numbers = {}
        self._initiative_names = {}
        self._initiative_holder = None
        self._initiative_empty_label = None
        self._initiative_clear_button = None
        self._build(parent)

    def _build(self, parent):
        cover, page = theme.book_page(parent)
        self.cover = cover
        self.page = page

        head = tk.Frame(page, bg=theme.PAGE)
        head.pack(fill="x", padx=28, pady=(16, 0))
        head.grid_columnconfigure(0, weight=1)
        head_text = tk.Frame(head, bg=theme.PAGE)
        head_text.grid(row=0, column=0, sticky="w")
        theme.eyebrow(
            head_text, "Инструменты Мастера — D&D 5E", bg=theme.PAGE,
            color=theme.INK_SOFT,
        ).pack(anchor="w")
        tk.Label(
            head_text, text=TITLE, font=theme.FONT_NAME,
            bg=theme.PAGE, fg=theme.ACCENT_DARK, anchor="w",
        ).pack(anchor="w")
        theme.hline(page, padx=28, pady=(8, 4))
        self.body = tk.Frame(page, bg=theme.PAGE)
        self.body.pack(fill="both", expand=True, padx=28, pady=(2, 4))
        self._show_tools()

    def _clear_body(self):
        for child in list(self.body.winfo_children()):
            try:
                child.destroy()
            except Exception:
                pass

    def _bind_wheel(self, widget, canvas):
        try:
            widget.bind("<MouseWheel>",
                        lambda event, c=canvas: c.yview_scroll(
                            -1 if event.delta > 0 else 1, "units"), add="+")
        except Exception:
            pass
        for child in widget.winfo_children():
            self._bind_wheel(child, canvas)

    def _scroll_area(self):
        holder = tk.Frame(self.body, bg=theme.PAGE)
        holder.pack(fill="both", expand=True)
        holder.rowconfigure(0, weight=1)
        holder.columnconfigure(0, weight=1)
        canvas = tk.Canvas(holder, bg=theme.PAGE, highlightthickness=0, bd=0)
        scroll = ttk.Scrollbar(
            holder, orient="vertical", command=canvas.yview,
            style="Book.Vertical.TScrollbar",
        )
        canvas.configure(yscrollcommand=scroll.set)
        canvas.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")
        inner = tk.Frame(canvas, bg=theme.PAGE)
        window = canvas.create_window((0, 0), window=inner, anchor="nw")

        def update_scrollbar(event=None):
            try:
                content_height = max(1, inner.winfo_reqheight())
                viewport_height = max(1, canvas.winfo_height())
                viewport_width = max(1, canvas.winfo_width())
            except tk.TclError:
                return
            if viewport_height <= 10:
                return
            canvas.configure(
                scrollregion=(0, 0, viewport_width, content_height))
            if content_height > viewport_height + 1:
                if not scroll.winfo_ismapped():
                    scroll.grid()
            else:
                if scroll.winfo_ismapped():
                    scroll.grid_remove()
                canvas.yview_moveto(0.0)

        inner.bind("<Configure>", update_scrollbar)
        canvas.bind("<Configure>", lambda event: (
            canvas.itemconfigure(window, width=event.width),
            update_scrollbar()))
        canvas.bind("<MouseWheel>", lambda event: canvas.yview_scroll(
            -1 if event.delta > 0 else 1, "units"))
        canvas.after_idle(update_scrollbar)
        return inner

    # ---------- Экран инструментов ----------

    def _show_tools(self):
        self.current_scene_id = None
        self.initiative_open = False
        self._initiative_scene_id = None
        self._clear_body()
        theme.eyebrow(
            self.body, "Доступные инструменты", bg=theme.PAGE,
            color=theme.INK_SOFT,
        ).pack(anchor="w", pady=(4, 6))

        columns = tk.Frame(self.body, bg=theme.PAGE)
        columns.pack(fill="both", expand=True)
        columns.columnconfigure(0, weight=3)
        columns.columnconfigure(1, weight=2)
        left = tk.Frame(columns, bg=theme.PAGE)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        right = tk.Frame(columns, bg=theme.PAGE)
        right.grid(row=0, column=1, sticky="nsew")

        card = tk.Frame(
            left, bg=theme.PAGE_LIGHT,
            highlightbackground=theme.GOLD_DARK, highlightthickness=1,
        )
        card.pack(fill="x", pady=(0, 10))
        inner = tk.Frame(card, bg=theme.PAGE_LIGHT)
        inner.pack(fill="x", padx=16, pady=16)
        icon = tk.Label(
            inner, image=theme.icon_photo(
                inner, "map", 34, "gold_dark"),
            bg=theme.PAGE_LIGHT,
        )
        icon.pack(side="left", padx=(0, 14))
        text_box = tk.Frame(inner, bg=theme.PAGE_LIGHT)
        text_box.pack(side="left", fill="x", expand=True)
        tk.Label(
            text_box, text="Боевые сцены", font=theme.FONT_HEADING,
            bg=theme.PAGE_LIGHT, fg=theme.INK, anchor="w",
        ).pack(anchor="w")
        tk.Label(
            text_box,
            text="Участники, здоровье и порядок инициативы в одном месте.",
            font=theme.FONT_SMALL, bg=theme.PAGE_LIGHT,
            fg=theme.INK_SOFT, anchor="w", justify="left",
        ).pack(anchor="w", pady=(2, 0))

        theme.BookButton(
            left, text="Боевые сцены", icon="map",
            command=self._show_main,
        ).pack(fill="x")
        tk.Label(
            left,
            text="Сцен: {} · создание сцен и добавление существ из Бестиария.".format(
                len(self.manager.list_scenes())),
            font=theme.FONT_SUBTITLE, bg=theme.PAGE, fg=theme.INK_SOFT,
            justify="left",
        ).pack(anchor="w", pady=(8, 0))

        tip = tk.Frame(
            right, bg=theme.PAGE_LIGHT,
            highlightbackground=theme.GOLD_DARK, highlightthickness=1,
        )
        tip.pack(fill="both", expand=True)
        tip_inner = tk.Frame(tip, bg=theme.PAGE_LIGHT)
        tip_inner.pack(fill="both", expand=True, padx=16, pady=14)
        theme.eyebrow(
            tip_inner, "Подсказка Мастера", bg=theme.PAGE_LIGHT,
            color=theme.INK_SOFT,
        ).pack(anchor="w")
        tk.Label(
            tip_inner, text="Всё под рукой", font=theme.FONT_CARD,
            bg=theme.PAGE_LIGHT, fg=theme.INK, anchor="w",
        ).pack(anchor="w", pady=(2, 8))
        for name, text in (
                ("map", "Сцены и участники"),
                ("users", "Игроки и их здоровье"),
                ("d20", "Порядок инициативы"),
                ("shield", "Урон и лечение")):
            row = tk.Frame(tip_inner, bg=theme.PAGE_LIGHT)
            row.pack(fill="x", pady=3)
            tk.Label(
                row, image=theme.icon_photo(
                    row, name, 16, "gold_dark"),
                bg=theme.PAGE_LIGHT,
            ).pack(side="left", padx=(0, 8))
            tk.Label(
                row, text=text, font=theme.FONT_SMALL,
                bg=theme.PAGE_LIGHT, fg=theme.INK, anchor="w",
            ).pack(side="left", fill="x", expand=True)
        tk.Label(
            tip_inner,
            text="Создайте сцену, добавьте героев и существ — "
                 "остальное MagicBook посчитает сам.",
            font=theme.FONT_TINY, bg=theme.PAGE_LIGHT, fg=theme.INK_SOFT,
            anchor="w", justify="left", wraplength=theme.scaled(self.root, 300),
        ).pack(anchor="w", pady=(12, 0))

    # ---------- Боевые сцены ----------

    def _delete_scene_creature(self, scene_id, index):
        if self.manager.delete_scene_creature(scene_id, index) is not None:
            if self.current_scene_id == scene_id:
                self.open_scene(scene_id)

    def _open_creature(self, path, name="Существо"):
        key = creature_path(path) or str(path or "").strip()
        if not key:
            return
        existing = self._detail_windows.get(key)
        if existing is not None:
            try:
                if existing.winfo_exists():
                    existing.deiconify()
                    existing.lift()
                    existing.focus_force()
                    return
            except Exception:
                pass
            self._detail_windows.pop(key, None)
        cached = self.manager.get_creature(key)
        window = CreatureWindow(
            self.root, key, name=name,
            blocks=(cached.get("blocks") if cached else None),
            fetch=bestiary_api.fetch_creature_details,
            on_loaded=lambda title, path, blocks: (
                self.manager.set_creature(path, title, blocks),
                self.manager.save()),
            on_creature=self._open_creature,
            on_close=lambda item: self._detail_windows.pop(item, None),
        )
        self._detail_windows[key] = window

    def _scene_tree_hover(self, event, tree):
        row = tree.identify_row(event.y)
        column = tree.identify_column(event.x)
        if row and column in ("#1", "#2", "#3"):
            tree.configure(cursor="hand2")
        else:
            tree.configure(cursor="")

    def _scene_tree_click(self, event, tree, scene_id):
        row = tree.identify_row(event.y)
        column = tree.identify_column(event.x)
        if not row:
            return
        try:
            index = int(row)
        except (TypeError, ValueError):
            return
        scene = self.manager.get_scene(scene_id)
        if scene is None:
            return
        creatures = scene.get("creatures") or []
        if index < 0 or index >= len(creatures):
            return
        creature = creatures[index]
        if column == "#1":
            self._open_creature(
                creature.get("link"),
                str(creature.get("name") or "Существо"),
            )
            return
        if column == "#3":
            self._delete_scene_creature(scene_id, index)
            return
        if column != "#2":
            return
        if _scene_int(creature.get("max_hp")) <= 0:
            self._ensure_scene_health(scene)
            theme.alert(
                self.root, "Здоровье",
                "Здоровье ещё загружается. Попробуйте открыть сцену чуть позже.",
            )
            return
        self._open_hp_dialog(scene_id, index)



def build(parent, manager=None, on_pick_creature=None):
    """Создаёт страницу раздела внутри переданного контейнера."""
    if manager is None:
        from characters import CharacterManager
        manager = CharacterManager()
    section = DmToolsSection(parent, manager, on_pick_creature)
    parent.dm_tools_section = section
    return section.cover
