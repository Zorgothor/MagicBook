"""Раздел «Инструменты Мастера»: боевые сцены."""

import queue
import re
import threading
import tkinter as tk
from tkinter import messagebox, ttk

import bestiary_api
import theme
from creature_window import CreatureWindow
from description import creature_hit_points, creature_path

TITLE = "Инструменты Мастера"
SCENES_TITLE = "Боевые сцены"
EMPTY_SCENES = "Сцен пока нет. Создайте первую боевую сцену."
EMPTY_CREATURES = "В сцене пока нет участников."

_NUMBER_SUFFIX = re.compile(r"\s+№\s*\d+\s*$")


def _base_creature_name(value):
    text = str(value or "").strip()
    return _NUMBER_SUFFIX.sub("", text).strip()


def _scene_int(value, default=-1):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def scene_creature_hp_text(creature):
    if not isinstance(creature, dict):
        return "—/— HP"
    max_hp = _scene_int(creature.get("max_hp"))
    if max_hp <= 0:
        return "—/— HP"
    hp = max(0, min(_scene_int(creature.get("hp"), max_hp), max_hp))
    return "{}/{} HP".format(hp, max_hp)


def scene_creature_dead(creature):
    if not isinstance(creature, dict):
        return False
    max_hp = _scene_int(creature.get("max_hp"))
    if max_hp <= 0:
        return False
    return _scene_int(creature.get("hp"), max_hp) <= 0


def scene_creature_is_player(creature):
    if not isinstance(creature, dict):
        return False
    return str(creature.get("type") or "") == "player"


def scene_creature_initiative(creature):
    if not isinstance(creature, dict):
        return 0
    return max(0, min(_scene_int(creature.get("initiative"), 0), 99))


def scene_initiative_visible(creature):
    """Участник показывается в порядке инициативы."""
    if scene_creature_initiative(creature) <= 0:
        return False
    if scene_creature_is_player(creature):
        return True
    return not scene_creature_dead(creature)


def scene_initiative_order(creatures):
    items = [item for item in (creatures or [])
             if isinstance(item, dict) and scene_initiative_visible(item)]
    items.sort(key=lambda item: (
        -scene_creature_initiative(item),
        str(item.get("name") or "").casefold(),
    ))
    return items


def scene_creature_labels(creatures):
    """Подписи существ сцены: одинаковые существа получают номера."""
    items = list(creatures or [])
    groups = {}
    bases = {}
    for index, creature in enumerate(items):
        if not isinstance(creature, dict):
            creature = {}
        link = str(creature.get("link") or "").strip()
        name = _base_creature_name(creature.get("name"))
        key = link or name.casefold()
        groups.setdefault(key, []).append(index)
        if key not in bases:
            bases[key] = name or link or "Существо"

    labels = [""] * len(items)
    counters = {}
    for index, creature in enumerate(items):
        if not isinstance(creature, dict):
            creature = {}
        link = str(creature.get("link") or "").strip()
        name = _base_creature_name(creature.get("name"))
        key = link or name.casefold()
        base = bases.get(key) or "Существо"
        if len(groups.get(key, ())) > 1:
            counters[key] = counters.get(key, 0) + 1
            labels[index] = "{} №{}".format(base, counters[key])
        else:
            labels[index] = base
    return labels


class DmToolsSection:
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
        self._build(parent)

    def _build(self, parent):
        cover, page = theme.book_page(parent)
        self.cover = cover
        self.page = page

        head = tk.Frame(page, bg=theme.PAGE)
        head.pack(fill="x", padx=22, pady=(8, 0))
        tk.Label(
            head, text=TITLE, font=theme.FONT_TITLE,
            bg=theme.PAGE, fg=theme.ACCENT_DARK,
        ).pack(side="left")
        theme.hline(page, padx=22, pady=(4, 2))
        self.body = tk.Frame(page, bg=theme.PAGE)
        self.body.pack(fill="both", expand=True, padx=22, pady=(2, 12))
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
        tk.Label(
            self.body, text="ДОСТУПНЫЕ ИНСТРУМЕНТЫ", font=theme.FONT_SMALL,
            bg=theme.PAGE, fg=theme.INK_SOFT,
        ).pack(anchor="w", pady=(4, 6))

        theme.BookButton(
            self.body, text="Боевые сцены", command=self._show_main,
        ).pack(fill="x")
        tk.Label(
            self.body,
            text="Сцен: {} · создание сцен и добавление существ из Бестиария.".format(
                len(self.manager.list_scenes())),
            font=theme.FONT_SUBTITLE, bg=theme.PAGE, fg=theme.INK_SOFT,
            justify="left",
        ).pack(anchor="w", pady=(8, 0))

    # ---------- Боевые сцены ----------

    def _show_main(self):
        self.current_scene_id = None
        self.initiative_open = False
        self._initiative_scene_id = None
        self._clear_body()
        theme.GhostButton(
            self.body, text="‹ К инструментам", command=self._show_tools,
            font=theme.FONT_TINY, padx=10, pady=4,
        ).pack(anchor="w", pady=(0, 4))
        tk.Label(
            self.body, text=SCENES_TITLE.upper(), font=theme.FONT_SMALL,
            bg=theme.PAGE, fg=theme.INK_SOFT,
        ).pack(anchor="w", pady=(0, 6))

        create = theme.BookButton(
            self.body, text="+ Создать боевую сцену",
            command=self._create_scene,
        )
        create.pack(side="top", fill="x", pady=(0, 8))
        inner = self._scroll_area()
        scenes = self.manager.list_scenes()
        if not scenes:
            tk.Label(
                inner, text=EMPTY_SCENES, font=theme.FONT_SUBTITLE,
                bg=theme.PAGE, fg=theme.INK_SOFT, justify="center",
            ).pack(pady=40)
        else:
            for scene in scenes:
                self._scene_card(inner, scene)
        self._bind_wheel(inner, inner.master)

    def _scene_card(self, parent, scene):
        card = tk.Frame(
            parent, bg=theme.PAGE_LIGHT,
            highlightbackground=theme.GOLD_DARK, highlightthickness=1,
            cursor="hand2",
        )
        card.pack(fill="x", pady=(0, 8))
        title = tk.Label(
            card, text=str(scene.get("name") or "Боевая сцена"),
            font=theme.FONT_CARD, bg=theme.PAGE_LIGHT, fg=theme.INK,
            anchor="w", cursor="hand2",
        )
        title.pack(fill="x", padx=(14, 48), pady=(10, 2))
        count = len(scene.get("creatures") or [])
        hint = tk.Label(
            card, text="{} участников · открыть  →".format(count),
            font=theme.FONT_TINY, bg=theme.PAGE_LIGHT, fg=theme.INK_SOFT,
            anchor="w", cursor="hand2",
        )
        hint.pack(fill="x", padx=(14, 48), pady=(0, 10))
        theme.GhostButton(
            card, text="✕", command=lambda: self._delete_scene(scene.get("id")),
            fg=theme.ACCENT, font=theme.FONT_TINY, padx=8, pady=2,
        ).place(relx=1.0, y=8, x=-10, anchor="ne")
        for widget in (card, title, hint):
            widget.bind("<Button-1>",
                        lambda event, scene_id=scene.get("id"): self.open_scene(scene_id))

    def _default_scene_name(self):
        return "Боевая сцена {}".format(len(self.manager.list_scenes()) + 1)

    def _create_scene(self):
        name = self._ask_text(
            "Новая боевая сцена", "Название сцены",
            self._default_scene_name(), allow_empty=True, confirm="Создать",
        )
        if name is None:
            return
        scene = self.manager.create_scene(name)
        self.open_scene(scene.get("id"))

    def open_scene(self, scene_id):
        scene = self.manager.get_scene(scene_id)
        if scene is None:
            self._show_main()
            return
        self.current_scene_id = scene_id
        if self._initiative_scene_id != scene_id:
            self.initiative_open = False
            self._initiative_scene_id = scene_id
        self._clear_body()

        head = tk.Frame(self.body, bg=theme.PAGE)
        head.pack(fill="x", pady=(2, 4))
        tk.Label(
            head, text=str(scene.get("name") or "Боевая сцена"),
            font=theme.FONT_NAME, bg=theme.PAGE, fg=theme.ACCENT_DARK,
        ).pack(side="left")
        theme.GhostButton(
            head, text="✎",
            command=lambda: self._rename_scene(scene_id),
            font=theme.FONT_BODY, padx=7, pady=1,
        ).pack(side="left", padx=(6, 0))
        tk.Label(
            head, text="{} участников".format(len(scene.get("creatures") or [])),
            font=theme.FONT_TINY, bg=theme.PAGE, fg=theme.INK_SOFT,
        ).pack(side="right", pady=(8, 0))

        actions = tk.Frame(self.body, bg=theme.PAGE)
        actions.pack(fill="x", pady=(2, 4))
        nav = tk.Frame(actions, bg=theme.PAGE)
        nav.pack(fill="x")
        theme.GhostButton(
            nav, text="На главную", command=self._show_main,
            font=theme.FONT_TINY, padx=12, pady=5,
        ).pack(side="left")
        theme.GhostButton(
            nav,
            text="Скрыть порядок инициативы" if self.initiative_open
            else "Показать порядок инициативы",
            command=lambda: self._toggle_initiative(scene_id),
            font=theme.FONT_TINY, padx=10, pady=5,
        ).pack(side="left", padx=(8, 0))
        theme.GhostButton(
            nav, text="✕ Удалить сцену", fg=theme.ACCENT,
            command=lambda: self._delete_scene(scene_id),
            font=theme.FONT_TINY, padx=10, pady=5,
        ).pack(side="right")
        add_row = tk.Frame(actions, bg=theme.PAGE)
        add_row.pack(fill="x", pady=(5, 0))
        theme.BookButton(
            add_row, text="+ Добавить существо", command=self._add_creature,
            font=theme.FONT_BUTTON, padx=10, pady=6,
        ).pack(side="left", fill="x", expand=True)
        theme.BookButton(
            add_row, text="+ Добавить игрока",
            command=lambda: self._add_player(scene_id),
            font=theme.FONT_BUTTON, padx=10, pady=6,
        ).pack(side="left", fill="x", expand=True, padx=(8, 0))
        tk.Label(
            self.body,
            text="Нажмите на имя, чтобы открыть описание; на HP — изменить здоровье.",
            font=theme.FONT_TINY, bg=theme.PAGE, fg=theme.INK_SOFT,
        ).pack(anchor="w", pady=(0, 4))

        creatures = scene.get("creatures") or []
        if not creatures:
            tk.Label(
                self.body, text=EMPTY_CREATURES, font=theme.FONT_SUBTITLE,
                bg=theme.PAGE, fg=theme.INK_SOFT,
            ).pack(expand=True)
            return

        if self.initiative_open:
            self._build_initiative_panel(scene)

        header = tk.Frame(self.body, bg=theme.PAGE)
        header.pack(fill="x", pady=(2, 2))
        tk.Label(
            header, text="Инициатива", font=theme.FONT_TINY,
            bg=theme.PAGE, fg=theme.INK_SOFT,
        ).pack(side="left", padx=(4, 0))
        tk.Label(
            header, text="Участник", font=theme.FONT_TINY,
            bg=theme.PAGE, fg=theme.INK_SOFT,
        ).pack(side="left", padx=(14, 0))

        inner = self._scroll_area()
        labels = scene_creature_labels(creatures)
        for index, creature in enumerate(creatures):
            self._participant_row(inner, scene_id, index, creature,
                                  labels[index])
        self._bind_wheel(inner, inner.master)
        self._ensure_scene_health(scene)

    def _participant_row(self, parent, scene_id, index, creature, label):
        dead = scene_creature_dead(creature)
        background = theme.PAGE_ALT if index % 2 else theme.PAGE_LIGHT
        row = tk.Frame(parent, bg=background)
        row.pack(fill="x", pady=1)

        current = scene_creature_initiative(creature)
        participant_id = str(creature.get("id") or "")
        entry = tk.Entry(
            row, width=3, justify="center", font=theme.FONT_BODY,
            bg=theme.PAGE, fg=theme.INK, relief="flat",
            highlightthickness=1, highlightbackground=theme.GOLD_DARK,
            highlightcolor=theme.GOLD, insertbackground=theme.INK,
        )
        entry.insert(0, str(current))
        entry.pack(side="left", padx=(4, 8), pady=7)

        def apply_initiative(event=None, widget=entry, value=current):
            if not widget.winfo_exists():
                return
            raw = widget.get().strip()
            if not raw or not raw.isascii() or not raw.isdigit():
                widget.delete(0, "end")
                widget.insert(0, str(value))
                widget.bell()
                return
            number = int(raw)
            if number < 0 or number > 99:
                widget.delete(0, "end")
                widget.insert(0, str(value))
                widget.bell()
                return
            if number == value:
                return
            self.manager.set_scene_creature_initiative_by_id(
                scene_id, participant_id, number)
            if self.current_scene_id == scene_id:
                self.open_scene(scene_id)

        entry.bind("<Return>", apply_initiative)
        entry.bind("<FocusOut>", apply_initiative)

        name = tk.Label(
            row, text=label, font=theme.FONT_BODY, bg=background,
            fg=theme.INK_SOFT if dead else theme.INK, anchor="w",
            cursor="hand2" if not scene_creature_is_player(creature) else "",
        )
        name.pack(side="left", fill="x", expand=True)
        if not scene_creature_is_player(creature):
            name.bind(
                "<Button-1>",
                lambda event, item=creature: self._open_creature(
                    item.get("link"),
                    str(item.get("name") or "Существо")),
            )

        hp = theme.GhostButton(
            row, text=scene_creature_hp_text(creature) + "  ✎",
            command=lambda: self._open_hp_dialog(scene_id, index),
            font=theme.FONT_TINY, padx=10, pady=5,
        )
        hp.pack(side="right", padx=(6, 4))
        theme.GhostButton(
            row, text="✕", fg=theme.ACCENT,
            command=lambda: self._delete_scene_creature(scene_id, index),
            font=theme.FONT_TINY, padx=7, pady=5,
        ).pack(side="right")


    def _toggle_initiative(self, scene_id):
        self.initiative_open = not self.initiative_open
        self._initiative_scene_id = scene_id
        self.open_scene(scene_id)

    def _build_initiative_panel(self, scene):
        order = scene_initiative_order(scene.get("creatures") or [])
        panel = tk.Frame(
            self.body, bg=theme.PAGE_LIGHT,
            highlightbackground=theme.GOLD_DARK, highlightthickness=1,
        )
        panel.pack(fill="x", pady=(0, 4))
        tk.Label(
            panel, text="ПОРЯДОК ИНИЦИАТИВЫ", font=theme.FONT_TINY,
            bg=theme.PAGE_LIGHT, fg=theme.INK_SOFT,
        ).pack(anchor="w", padx=8, pady=(5, 2))
        if not order:
            tk.Label(
                panel, text="Нет участников с инициативой.",
                font=theme.FONT_TINY, bg=theme.PAGE_LIGHT,
                fg=theme.INK_SOFT,
            ).pack(anchor="w", padx=8, pady=(0, 6))
        else:
            holder = tk.Frame(panel, bg=theme.PAGE_LIGHT)
            holder.pack(fill="x", padx=4)
            canvas = tk.Canvas(
                holder, bg=theme.PAGE_LIGHT, highlightthickness=0,
                bd=0, height=theme.scaled(self.root, 104),
            )
            scroll = ttk.Scrollbar(
                holder, orient="horizontal", command=canvas.xview,
                style="Book.Horizontal.TScrollbar",
            )
            canvas.configure(xscrollcommand=scroll.set)
            canvas.pack(side="top", fill="x")
            inner = tk.Frame(canvas, bg=theme.PAGE_LIGHT)
            window = canvas.create_window((0, 0), window=inner, anchor="nw")

            def update_scrollbar(event=None):
                try:
                    content_width = max(1, inner.winfo_reqwidth())
                    content_height = max(1, inner.winfo_reqheight())
                    viewport_width = max(1, canvas.winfo_width())
                except tk.TclError:
                    return
                if viewport_width <= 10:
                    return
                canvas.configure(
                    scrollregion=(0, 0, content_width, content_height))
                if content_width > viewport_width + 1:
                    if not scroll.winfo_ismapped():
                        scroll.pack(side="bottom", fill="x")
                else:
                    if scroll.winfo_ismapped():
                        scroll.pack_forget()
                    canvas.xview_moveto(0.0)

            inner.bind("<Configure>", update_scrollbar)
            canvas.bind("<Configure>", update_scrollbar)

            size = theme.scaled(self.root, 96)
            for creature in order:
                block = tk.Frame(
                    inner, width=size, height=size, bg=theme.PAGE,
                    highlightbackground=theme.GOLD_DARK,
                    highlightthickness=1,
                )
                block.pack_propagate(False)
                block.pack(side="left", padx=3, pady=2)
                tk.Label(
                    block, text=str(creature.get("name") or "Участник"),
                    font=theme.FONT_TINY, bg=theme.PAGE, fg=theme.INK,
                    wraplength=size - 10, justify="center",
                ).pack(fill="both", expand=True, padx=4, pady=(4, 0))
                tk.Label(
                    block, text=scene_creature_hp_text(creature),
                    font=theme.FONT_TINY, bg=theme.PAGE, fg=theme.INK_SOFT,
                ).pack(side="bottom", pady=(0, 4))
            canvas.after_idle(update_scrollbar)
            self.root.after(120, update_scrollbar)
            self.root.after(350, update_scrollbar)
        theme.GhostButton(
            panel, text="Очистить",
            command=lambda: self._clear_initiative(scene),
            font=theme.FONT_TINY, padx=9, pady=3,
        ).pack(anchor="w", padx=6, pady=(0, 5))

    def _clear_initiative(self, scene):
        if not self._ask_confirm(
                "Очистить порядок инициативы",
                "Вы уверены, что хотите очистить порядок инициативы?"):
            return
        scene_id = str(scene.get("id") or "")
        if self.manager.clear_scene_initiative(scene_id) is not None:
            if self.current_scene_id == scene_id:
                self.open_scene(scene_id)

    def _ask_confirm(self, title, text):
        result = {"value": False}
        top = tk.Toplevel(self.root)
        top.title(title)
        top.configure(bg=theme.COVER)
        top.transient(self.root)
        top.resizable(False, False)
        top.protocol("WM_DELETE_WINDOW", top.destroy)
        top.bind("<Escape>", lambda event: top.destroy())
        cover, page = theme.book_page(top)
        tk.Label(
            page, text=title, font=theme.FONT_HEADING,
            bg=theme.PAGE, fg=theme.ACCENT_DARK, anchor="w",
        ).pack(fill="x", padx=20, pady=(14, 4))
        theme.hline(page, padx=20, pady=(0, 8))
        tk.Label(
            page, text=text, font=theme.FONT_BODY, bg=theme.PAGE,
            fg=theme.INK, justify="left", wraplength=theme.scaled(top, 380),
        ).pack(fill="x", padx=20, pady=(0, 12))
        buttons = tk.Frame(page, bg=theme.PAGE)
        buttons.pack(fill="x", padx=20, pady=(0, 14))
        theme.GhostButton(
            buttons, text="Нет", command=top.destroy,
            font=theme.FONT_BUTTON, padx=14, pady=7,
        ).pack(side="right")

        def confirm():
            result["value"] = True
            top.destroy()

        theme.BookButton(
            buttons, text="Да", command=confirm,
            font=theme.FONT_BUTTON, padx=14, pady=7,
        ).pack(side="right", padx=(0, 8))
        top.update_idletasks()
        width = theme.scaled(top, 440)
        height = max(theme.scaled(top, 220), top.winfo_reqheight())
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
        top.wait_window()
        return result["value"]

    def _add_player(self, scene_id):
        values = self._ask_player()
        if values is None:
            return
        name, max_hp = values
        if self.manager.add_scene_player(scene_id, name, max_hp) is not None:
            if self.current_scene_id == scene_id:
                self.open_scene(scene_id)

    def _ask_player(self):
        result = {"value": None}
        top = tk.Toplevel(self.root)
        top.title("Добавить игрока")
        top.configure(bg=theme.COVER)
        top.transient(self.root)
        top.resizable(False, False)
        top.protocol("WM_DELETE_WINDOW", top.destroy)
        top.bind("<Escape>", lambda event: top.destroy())
        cover, page = theme.book_page(top)
        tk.Label(
            page, text="Добавить игрока", font=theme.FONT_HEADING,
            bg=theme.PAGE, fg=theme.ACCENT_DARK, anchor="w",
        ).pack(fill="x", padx=20, pady=(14, 4))
        theme.hline(page, padx=20, pady=(0, 8))

        def field(label, initial):
            tk.Label(
                page, text=label, font=theme.FONT_SMALL,
                bg=theme.PAGE, fg=theme.INK_SOFT,
            ).pack(anchor="w", padx=20)
            entry = tk.Entry(
                page, font=theme.FONT_BODY, bg=theme.PAGE_LIGHT,
                fg=theme.INK, relief="flat", highlightthickness=1,
                highlightbackground=theme.GOLD_DARK,
                highlightcolor=theme.GOLD, insertbackground=theme.INK,
            )
            entry.pack(fill="x", padx=20, pady=(5, 8))
            entry.insert(0, str(initial or ""))
            return entry

        name_entry = field("Имя игрока", "")
        hp_entry = field("Максимальное HP", "10")
        error = tk.Label(
            page, text="", font=theme.FONT_TINY,
            bg=theme.PAGE, fg=theme.ACCENT,
        )
        error.pack(anchor="w", padx=20)
        name_entry.focus_set()

        def submit(event=None):
            name = name_entry.get().strip()
            raw_hp = hp_entry.get().strip()
            if not name or not raw_hp or not raw_hp.isascii() \
                    or not raw_hp.isdigit() or int(raw_hp) <= 0:
                error.configure(text="Введите имя и положительное целое HP.")
                top.bell()
                return
            result["value"] = (name, int(raw_hp))
            top.destroy()

        name_entry.bind("<Return>", submit)
        hp_entry.bind("<Return>", submit)
        buttons = tk.Frame(page, bg=theme.PAGE)
        buttons.pack(fill="x", padx=20, pady=(6, 14))
        theme.GhostButton(
            buttons, text="Отмена", command=top.destroy,
            font=theme.FONT_BUTTON, padx=14, pady=7,
        ).pack(side="right")
        theme.BookButton(
            buttons, text="Добавить", command=submit,
            font=theme.FONT_BUTTON, padx=14, pady=7,
        ).pack(side="right", padx=(0, 8))
        top.update_idletasks()
        width = theme.scaled(top, 440)
        height = min(
            max(theme.scaled(top, 300), top.winfo_reqheight()),
            max(260, top.winfo_screenheight() - 80))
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
        top.wait_window()
        return result["value"]

    def _max_hp_for(self, link):
        key = creature_path(link) or str(link or "").strip()
        if not key:
            return None
        if key in self._hp_cache:
            return self._hp_cache[key]
        cached = self.manager.get_creature(key)
        if cached:
            value = creature_hit_points(cached.get("blocks") or [])
            if value and value > 0:
                self._hp_cache[key] = value
                return value
        try:
            ok, data = bestiary_api.fetch_creature_details(key, timeout=15)
        except Exception:
            ok, data = False, None
        if ok and data:
            value = creature_hit_points(data.get("blocks") or [])
            if value and value > 0:
                self._hp_cache[key] = value
                return value
        return None

    def _add_with_health(self, scene_id, link, name):
        return self.manager.add_scene_creature(
            scene_id, link, name, max_hp=self._max_hp_for(link))

    def _ensure_scene_health(self, scene):
        scene_id = str(scene.get("id") or "")
        creatures = scene.get("creatures") or []
        missing = [
            item for item in creatures
            if _scene_int(item.get("max_hp")) <= 0
        ]
        if not missing or scene_id in self._hp_loading:
            return
        self._hp_loading.add(scene_id)
        result = queue.Queue()

        def worker():
            found = {}
            for item in missing:
                link = str(item.get("link") or "").strip()
                if not link or link in found:
                    continue
                value = self._max_hp_for(link)
                if value and value > 0:
                    found[link] = value
            result.put(found)

        threading.Thread(target=worker, daemon=True).start()

        def poll():
            try:
                found = result.get_nowait()
            except queue.Empty:
                try:
                    if self.root.winfo_exists():
                        self.root.after(200, poll)
                except Exception:
                    pass
                return
            self._hp_loading.discard(scene_id)
            current = self.manager.get_scene(scene_id)
            if current is None:
                return
            changed = False
            for item in current.get("creatures") or []:
                if _scene_int(item.get("max_hp")) > 0:
                    continue
                value = found.get(str(item.get("link") or "").strip())
                if value and value > 0:
                    item["max_hp"] = value
                    item["hp"] = value
                    changed = True
            if changed:
                self.manager.save()
            if changed and self.current_scene_id == scene_id:
                self.open_scene(scene_id)

        self.root.after(200, poll)

    def _ask_text(self, title, label, initial="", allow_empty=False,
                  confirm="Сохранить"):
        result = {"value": None}
        top = tk.Toplevel(self.root)
        top.title(title)
        top.configure(bg=theme.COVER)
        top.transient(self.root)
        top.resizable(False, False)
        top.protocol("WM_DELETE_WINDOW", top.destroy)
        top.bind("<Escape>", lambda event: top.destroy())
        cover, page = theme.book_page(top)
        head = tk.Frame(page, bg=theme.PAGE)
        head.pack(fill="x", padx=20, pady=(12, 2))
        tk.Label(
            head, text=title, font=theme.FONT_HEADING,
            bg=theme.PAGE, fg=theme.ACCENT_DARK, anchor="w",
        ).pack(side="left")
        theme.GhostButton(
            head, text="✕", command=top.destroy, fg=theme.ACCENT,
            padx=8, pady=1,
        ).pack(side="right")
        theme.hline(page, padx=20, pady=(4, 8))
        tk.Label(
            page, text=label, font=theme.FONT_SMALL,
            bg=theme.PAGE, fg=theme.INK_SOFT,
        ).pack(anchor="w", padx=20)
        entry = tk.Entry(
            page, font=theme.FONT_BODY, bg=theme.PAGE_LIGHT, fg=theme.INK,
            relief="flat", highlightthickness=1,
            highlightbackground=theme.GOLD_DARK, highlightcolor=theme.GOLD,
            insertbackground=theme.INK,
        )
        entry.pack(fill="x", padx=20, pady=(6, 8))
        entry.insert(0, str(initial or ""))
        entry.focus_set()
        entry.select_range(0, "end")

        def submit(event=None):
            value = entry.get().strip()
            if not value and not allow_empty:
                top.bell()
                return
            result["value"] = value
            top.destroy()

        entry.bind("<Return>", submit)
        buttons = tk.Frame(page, bg=theme.PAGE)
        buttons.pack(fill="x", padx=20, pady=(0, 14))
        theme.GhostButton(
            buttons, text="Отмена", command=top.destroy,
            font=theme.FONT_BUTTON, padx=12, pady=7,
        ).pack(side="right")
        theme.BookButton(
            buttons, text=confirm, command=submit,
            font=theme.FONT_BUTTON, padx=12, pady=7,
        ).pack(side="right", padx=(0, 8))
        top.update_idletasks()
        width = theme.scaled(top, 430)
        height = min(
            max(theme.scaled(top, 230), top.winfo_reqheight()),
            max(220, top.winfo_screenheight() - 80))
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
        top.wait_window()
        return result["value"]

    def _rename_scene(self, scene_id):
        scene = self.manager.get_scene(scene_id)
        if scene is None:
            return
        name = self._ask_text(
            "Изменить название", "Название сцены",
            str(scene.get("name") or ""), allow_empty=False,
            confirm="Сохранить",
        )
        if not name:
            return
        self.manager.rename_scene(scene_id, name)
        if self.current_scene_id == scene_id:
            self.open_scene(scene_id)
        else:
            self._show_main()

    def _delete_scene(self, scene_id):
        scene = self.manager.get_scene(scene_id)
        if scene is None:
            return
        name = str(scene.get("name") or "Боевая сцена")
        if not messagebox.askyesno(
                "Удалить боевую сцену",
                "Удалить сцену «{}»?\n\nЕё участники и сохранённое "
                "здоровье будут удалены.".format(name),
                parent=self.root):
            return
        if self.manager.delete_scene(scene_id):
            self.current_scene_id = None
            self._show_main()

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
        window = CreatureWindow(
            self.root, key, name=name,
            fetch=bestiary_api.fetch_creature_details,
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
            messagebox.showinfo(
                "Здоровье",
                "Здоровье ещё загружается. Попробуйте открыть сцену чуть позже.",
            )
            return
        self._open_hp_dialog(scene_id, index)

    def _open_hp_dialog(self, scene_id, index):
        scene = self.manager.get_scene(scene_id)
        if scene is None:
            return
        creatures = scene.get("creatures") or []
        if index < 0 or index >= len(creatures):
            return
        creature = creatures[index]
        max_hp = _scene_int(creature.get("max_hp"))
        if max_hp <= 0:
            return
        hp = max(0, min(_scene_int(creature.get("hp"), max_hp), max_hp))
        label = scene_creature_labels(creatures)[index]

        top = tk.Toplevel(self.root)
        top.title("Изменить здоровье")
        top.configure(bg=theme.COVER)
        top.transient(self.root)
        top.resizable(False, False)
        top.bind("<Escape>", lambda event: top.destroy())
        cover, page = theme.book_page(top)
        head = tk.Frame(page, bg=theme.PAGE)
        head.pack(fill="x", padx=20, pady=(12, 2))
        tk.Label(
            head, text=label, font=theme.FONT_HEADING,
            bg=theme.PAGE, fg=theme.ACCENT_DARK, anchor="w",
        ).pack(side="left")
        theme.GhostButton(
            head, text="✕", command=top.destroy, fg=theme.ACCENT,
            padx=8, pady=1,
        ).pack(side="right")
        theme.hline(page, padx=20, pady=(4, 8))
        tk.Label(
            page, text="Текущее здоровье: {}/{} HP".format(hp, max_hp),
            font=theme.FONT_SMALL, bg=theme.PAGE, fg=theme.INK,
        ).pack(anchor="w", padx=20)
        entry = tk.Entry(
            page, font=theme.FONT_BODY, bg=theme.PAGE_LIGHT, fg=theme.INK,
            relief="flat", highlightthickness=1,
            highlightbackground=theme.GOLD_DARK, highlightcolor=theme.GOLD,
            insertbackground=theme.INK, justify="center",
        )
        entry.pack(fill="x", padx=20, pady=(6, 8))
        entry.insert(0, "1")
        entry.focus_set()
        entry.select_range(0, "end")

        buttons = tk.Frame(page, bg=theme.PAGE)
        buttons.pack(fill="x", padx=20, pady=(0, 14))
        theme.BookButton(
            buttons, text="Урон",
            command=lambda: apply_hp("damage"),
            font=theme.FONT_BUTTON, padx=12, pady=7,
        ).pack(side="left", fill="x", expand=True)
        theme.GhostButton(
            buttons, text="Лечение",
            command=lambda: apply_hp("heal"),
            font=theme.FONT_BUTTON, padx=12, pady=7,
        ).pack(side="left", fill="x", expand=True, padx=(8, 0))

        def apply_hp(action):
            raw = entry.get().strip()
            if not raw or not raw.isascii() or not raw.isdigit():
                entry.configure(
                    highlightbackground=theme.ACCENT, highlightcolor=theme.ACCENT)
                top.bell()
                return
            amount = int(raw)
            current = max(0, min(_scene_int(creature.get("hp"), max_hp), max_hp))
            if action == "damage":
                value = max(0, current - amount)
            else:
                value = min(max_hp, current + amount)
            self.manager.set_scene_creature_hp(scene_id, index, value)
            top.grab_release()
            top.destroy()
            if self.current_scene_id == scene_id:
                self.open_scene(scene_id)

        top.update_idletasks()
        width = theme.scaled(top, 430)
        height = min(
            max(theme.scaled(top, 260), top.winfo_reqheight()),
            max(240, top.winfo_screenheight() - 80))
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

    def _add_creature(self):
        if self.current_scene_id and callable(self.on_pick_creature):
            self.on_pick_creature(self.current_scene_id)

    def add_creature(self, scene_id, link, name):
        if self._add_with_health(scene_id, link, name) is None:
            return False
        if self.current_scene_id == scene_id:
            self.open_scene(scene_id)
        return True

    # ---------- Окно выбора сцены ----------

    def choose_scene(self, link, name, on_open_scene=None):
        scenes = self.manager.list_scenes()
        top = tk.Toplevel(self.root)
        top.title("Добавить в боевую сцену")
        top.geometry(theme.fit_geometry(top, 560, 520))
        top.configure(bg=theme.COVER)
        top.transient(self.root)
        top.bind("<Escape>", lambda event: top.destroy())

        cover, page = theme.book_page(top)
        head = tk.Frame(page, bg=theme.PAGE)
        head.pack(fill="x", padx=22, pady=(14, 2))
        tk.Label(
            head, text="Добавить в боевую сцену", font=theme.FONT_HEADING,
            bg=theme.PAGE, fg=theme.ACCENT_DARK,
        ).pack(side="left")
        theme.GhostButton(
            head, text="✕", command=top.destroy, fg=theme.ACCENT,
            padx=10, pady=2,
        ).pack(side="right")
        theme.hline(page, padx=22, pady=(4, 8))

        body = tk.Frame(page, bg=theme.PAGE)
        body.pack(fill="both", expand=True, padx=22, pady=(0, 16))

        if not scenes:
            tk.Label(
                body, text="Сейчас нет боевых сцен", font=theme.FONT_SUBTITLE,
                bg=theme.PAGE, fg=theme.INK_SOFT,
            ).pack(pady=(30, 16))
            add = theme.BookButton(body, text="Добавить сцену")
            add.pack()

            def create_and_add():
                scene = self.manager.create_scene()
                self._add_with_health(scene.get("id"), link, name)
                top.destroy()
                messagebox.showinfo(
                    "Готово",
                    "Существо добавлено в сцену «{}».".format(scene.get("name")),
                )
                if callable(on_open_scene):
                    on_open_scene(scene.get("id"))

            add.configure(command=create_and_add)
            try:
                top.grab_set()
            except Exception:
                pass
            return

        tk.Label(
            body, text="Выберите сцену:", font=theme.FONT_SMALL,
            bg=theme.PAGE, fg=theme.INK_SOFT,
        ).pack(anchor="w", pady=(0, 6))
        for scene in scenes:
            count = len(scene.get("creatures") or [])
            label = "{}  ·  {} существ".format(
                scene.get("name") or "Боевая сцена", count)
            button = theme.GhostButton(
                body, text=label,
                command=lambda item=scene: self._choose_existing(
                    top, item, link, name),
                font=theme.FONT_BODY, padx=12, pady=8,
            )
            button.pack(fill="x", pady=(0, 5))
        try:
            top.grab_set()
        except Exception:
            pass

    def _choose_existing(self, top, scene, link, name):
        if self._add_with_health(scene.get("id"), link, name) is not None:
            if self.current_scene_id == scene.get("id"):
                self.open_scene(scene.get("id"))
            top.destroy()
            messagebox.showinfo(
                "Готово",
                "Существо добавлено в сцену «{}».".format(
                    scene.get("name") or "Боевая сцена"),
            )


def build(parent, manager=None, on_pick_creature=None):
    """Создаёт страницу раздела внутри переданного контейнера."""
    if manager is None:
        from characters import CharacterManager
        manager = CharacterManager()
    section = DmToolsSection(parent, manager, on_pick_creature)
    parent.dm_tools_section = section
    return section.cover
