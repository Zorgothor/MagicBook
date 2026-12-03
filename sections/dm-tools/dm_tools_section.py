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
EMPTY_CREATURES = "В сцене пока нет существ."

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
        canvas = tk.Canvas(holder, bg=theme.PAGE, highlightthickness=0, bd=0)
        scroll = ttk.Scrollbar(
            holder, orient="vertical", command=canvas.yview,
            style="Book.Vertical.TScrollbar",
        )
        canvas.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        inner = tk.Frame(canvas, bg=theme.PAGE)
        window = canvas.create_window((0, 0), window=inner, anchor="nw")
        inner.bind("<Configure>", lambda event: canvas.configure(
            scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda event: canvas.itemconfigure(
            window, width=event.width))
        canvas.bind("<MouseWheel>", lambda event: canvas.yview_scroll(
            -1 if event.delta > 0 else 1, "units"))
        return inner

    # ---------- Экран инструментов ----------

    def _show_tools(self):
        self.current_scene_id = None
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
            card, text="{} существ · открыть  →".format(count),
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
            head, text="{} существ".format(len(scene.get("creatures") or [])),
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
            nav, text="✕ Удалить сцену", fg=theme.ACCENT,
            command=lambda: self._delete_scene(scene_id),
            font=theme.FONT_TINY, padx=10, pady=5,
        ).pack(side="right")
        theme.BookButton(
            actions, text="+ Добавить существо", command=self._add_creature,
            font=theme.FONT_BUTTON, padx=12, pady=6,
        ).pack(fill="x", pady=(5, 0))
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

        frame = tk.Frame(self.body, bg=theme.PAGE)
        frame.pack(fill="both", expand=True)
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)
        style = ttk.Style(self.root)
        style.configure(
            "Scenes.Treeview",
            background=theme.PAGE_LIGHT, fieldbackground=theme.PAGE_LIGHT,
            foreground=theme.INK, rowheight=theme.scaled(self.root, 28),
            font=theme.FONT_BODY,
            bordercolor=theme.GOLD_DARK,
        )
        style.configure(
            "Scenes.Treeview.Heading",
            background=theme.PAGE_DEEP, foreground=theme.ACCENT_DARK,
            font=theme.FONT_SMALL, relief="flat",
        )
        tree = ttk.Treeview(
            frame, columns=("name", "hp", "delete"), show="headings",
            selectmode="none", style="Scenes.Treeview",
        )
        tree.heading("name", text="СУЩЕСТВО", anchor="w")
        tree.heading("hp", text="ЗДОРОВЬЕ", anchor="center")
        tree.heading("delete", text="×", anchor="center")
        tree.column("name", anchor="w", stretch=True)
        tree.column("hp", width=theme.scaled(self.root, 160),
                    minwidth=theme.scaled(self.root, 130),
                    anchor="center", stretch=False)
        tree.column("delete", width=theme.scaled(self.root, 42),
                    minwidth=theme.scaled(self.root, 42),
                    anchor="center", stretch=False)
        tree.grid(row=0, column=0, sticky="nsew")
        scroll = ttk.Scrollbar(
            frame, orient="vertical", command=tree.yview,
            style="Book.Vertical.TScrollbar",
        )
        scroll.grid(row=0, column=1, sticky="ns")
        tree.configure(yscrollcommand=scroll.set)
        labels = scene_creature_labels(creatures)
        for index, label in enumerate(labels):
            tags = ["even" if index % 2 == 0 else "odd"]
            if scene_creature_dead(creatures[index]):
                tags.append("dead")
            tree.insert(
                "", "end", iid=str(index),
                values=(label,
                        scene_creature_hp_text(creatures[index]) + "  ✎",
                        "✕"),
                tags=tuple(tags),
            )
        tree.tag_configure("even", background=theme.PAGE_LIGHT)
        tree.tag_configure("odd", background=theme.PAGE_ALT)
        tree.tag_configure("dead", foreground=theme.INK_SOFT)
        tree.bind(
            "<ButtonRelease-1>",
            lambda event: self._scene_tree_click(event, tree, scene_id),
        )
        tree.bind(
            "<Motion>",
            lambda event: self._scene_tree_hover(event, tree),
        )
        self._ensure_scene_health(scene)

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
