"""Экран списка сцен и экран открытой боевой сцены."""

import tkinter as tk

import theme
from scene_model import *
from scene_model import _base_creature_name


class SceneScreenMixin:
    def _show_main(self):
        self.current_scene_id = None
        self.initiative_open = False
        self._initiative_scene_id = None
        self._clear_body()
        theme.GhostButton(
            self.body, text="К инструментам", icon="back",
            command=self._show_tools,
            font=theme.FONT_TINY, padx=9, pady=4,
        ).pack(anchor="w", pady=(0, 4))
        tk.Label(
            self.body, text=SCENES_TITLE.upper(), font=theme.FONT_EYEBROW,
            bg=theme.PAGE, fg=theme.INK_SOFT,
        ).pack(anchor="w", pady=(0, 6))

        create = theme.BookButton(
            self.body, text="Создать боевую сцену", icon="plus",
            command=self._create_scene,
        )
        create.pack(side="top", fill="x", pady=(0, 10))
        inner = self._scroll_area()
        scenes = self.manager.list_scenes()
        if not scenes:
            empty = tk.Frame(inner, bg=theme.PAGE)
            empty.pack(pady=40)
            tk.Label(
                empty, image=theme.icon_photo(
                    empty, "map", 36, "gold_dark"),
                bg=theme.PAGE,
            ).pack(pady=(0, 8))
            tk.Label(
                empty, text=EMPTY_SCENES, font=theme.FONT_SUBTITLE,
                bg=theme.PAGE, fg=theme.INK_SOFT, justify="center",
            ).pack()
        else:
            for scene in scenes:
                self._scene_card(inner, scene)
        self._bind_wheel(inner, inner.master)

    def _scene_card(self, parent, scene):
        shell = tk.Frame(parent, bg=theme.PAGE_DEEP)
        shell.pack(fill="x", pady=(0, 9))
        card = tk.Frame(shell, bg=theme.PAGE_LIGHT, cursor="hand2")
        card.pack(fill="x", padx=1, pady=1)
        icon = tk.Label(
            card, image=theme.icon_photo(card, "map", 24, "gold_dark"),
            bg=theme.PAGE_LIGHT, cursor="hand2",
        )
        icon.pack(side="left", padx=(14, 10), pady=14)
        text_box = tk.Frame(card, bg=theme.PAGE_LIGHT, cursor="hand2")
        text_box.pack(side="left", fill="x", expand=True, pady=(10, 10))
        title = tk.Label(
            text_box, text=str(scene.get("name") or "Боевая сцена"),
            font=theme.FONT_CARD, bg=theme.PAGE_LIGHT, fg=theme.INK,
            anchor="w", cursor="hand2",
        )
        title.pack(fill="x")
        count = len(scene.get("creatures") or [])
        hint = tk.Label(
            text_box, text="{} участников · открыть сцену".format(count),
            font=theme.FONT_TINY, bg=theme.PAGE_LIGHT, fg=theme.INK_SOFT,
            anchor="w", cursor="hand2",
        )
        hint.pack(fill="x", pady=(2, 0))
        theme.IconButton(
            card, icon="trash", tooltip="Удалить сцену", label="✕",
            command=lambda: self._delete_scene(scene.get("id")),
            size=16, bg=theme.PAGE_LIGHT,
            activebackground=theme.PAGE_DEEP,
            highlightbackground=theme.PAGE_LIGHT, fg=theme.ACCENT,
        ).pack(side="right", padx=(0, 10))
        for widget in (shell, card, icon, text_box, title, hint):
            widget.bind(
                "<Button-1>",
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

        nav = tk.Frame(self.body, bg=theme.PAGE)
        nav.pack(fill="x", pady=(0, 4))
        theme.GhostButton(
            nav, text="К сценам", icon="back", command=self._show_main,
            font=theme.FONT_TINY, padx=9, pady=4,
        ).pack(side="left")
        theme.GhostButton(
            nav, text="Удалить сцену", icon="trash",
            fg=theme.ACCENT, icon_color="accent",
            command=lambda: self._delete_scene(scene_id),
            font=theme.FONT_TINY, padx=9, pady=4,
        ).pack(side="right")

        head = tk.Frame(self.body, bg=theme.PAGE)
        head.pack(fill="x", pady=(2, 2))
        head.grid_columnconfigure(0, weight=1)
        scene_title = tk.Label(
            head, text=str(scene.get("name") or "Боевая сцена"),
            font=theme.FONT_HEADING, bg=theme.PAGE, fg=theme.ACCENT_DARK,
            anchor="w", justify="left",
        )
        scene_title.grid(row=0, column=0, sticky="ew")
        scene_pencil = theme.IconButton(
            head, icon="pencil", tooltip="Изменить название",
            label="✎", command=lambda: self._rename_scene(scene_id),
            size=15, bg=theme.PAGE, activebackground=theme.PAGE_DEEP,
            highlightbackground=theme.PAGE, fg=theme.ACCENT,
        )
        scene_pencil.grid(row=0, column=1, padx=(6, 0))
        scene_count = tk.Label(
            head,
            text="{} участников".format(len(scene.get("creatures") or [])),
            font=theme.FONT_SMALL, bg=theme.PAGE, fg=theme.INK_SOFT,
        )
        scene_count.grid(row=0, column=2, sticky="e", padx=(10, 0), pady=(4, 0))

        def resize_scene_title(event=None):
            width = event.width if event is not None else head.winfo_width()
            reserved = (scene_pencil.winfo_reqwidth()
                        + scene_count.winfo_reqwidth() + 30)
            scene_title.configure(wraplength=max(140, width - reserved))

        head.bind("<Configure>", resize_scene_title, add="+")
        head.after_idle(resize_scene_title)

        actions = tk.Frame(self.body, bg=theme.PAGE)
        actions.pack(fill="x", pady=(6, 5))
        theme.GhostButton(
            actions,
            text="Скрыть порядок инициативы" if self.initiative_open
            else "Показать порядок инициативы",
            icon="d20",
            command=lambda: self._toggle_initiative(scene_id),
            font=theme.FONT_TINY, padx=8, pady=4,
        ).pack(side="left")
        theme.BookButton(
            actions, text="Добавить игрока", icon="users",
            command=lambda: self._add_player(scene_id),
            font=theme.FONT_BUTTON, padx=9, pady=5,
        ).pack(side="right")
        theme.BookButton(
            actions, text="Добавить существо", icon="plus",
            command=self._add_creature,
            font=theme.FONT_BUTTON, padx=9, pady=5,
        ).pack(side="right", padx=(0, 8))

        creatures = scene.get("creatures") or []
        if not creatures:
            empty = tk.Frame(self.body, bg=theme.PAGE)
            empty.pack(expand=True)
            tk.Label(
                empty, image=theme.icon_photo(
                    empty, "users", 34, "gold_dark"),
                bg=theme.PAGE,
            ).pack(pady=(0, 8))
            tk.Label(
                empty, text=EMPTY_CREATURES, font=theme.FONT_SUBTITLE,
                bg=theme.PAGE, fg=theme.INK_SOFT,
            ).pack()
            return

        if self.initiative_open:
            self._build_initiative_panel(scene)

        header = tk.Frame(self.body, bg=theme.PAGE)
        header.pack(fill="x", pady=(1, 2))
        tk.Label(
            header, text="Инициатива", font=theme.FONT_TINY,
            bg=theme.PAGE, fg=theme.INK_SOFT,
        ).pack(side="left", padx=(4, 0))
        tk.Label(
            header, text="Участник", font=theme.FONT_TINY,
            bg=theme.PAGE, fg=theme.INK_SOFT,
        ).pack(side="left", padx=(16, 0))
        inner = self._scroll_area()
        inner.grid_columnconfigure(0, weight=1)
        self._scene_list = inner
        self._scene_canvas = inner.master
        labels = scene_creature_labels(creatures)
        for index, creature in enumerate(creatures):
            self._participant_row(inner, scene_id, index, creature,
                                  labels[index])
        self._bind_wheel(inner, inner.master)
        self._ensure_scene_health(scene)

    def _participant_row(self, parent, scene_id, index, creature, label):
        dead = scene_creature_dead(creature)
        player = scene_creature_is_player(creature)
        shell = tk.Frame(parent, bg=theme.PAGE_DEEP)
        shell.grid(row=index, column=0, sticky="ew", pady=0)
        row = tk.Frame(shell, bg=theme.PAGE_LIGHT)
        row.pack(fill="x", padx=1, pady=1)
        accent = tk.Frame(
            row, bg=(theme.MOSS if player else theme.ACCENT),
            width=theme.scaled(self.root, 3),
        )
        accent.pack(side="left", fill="y")

        current = scene_creature_initiative(creature)
        participant_id = str(creature.get("id") or "")
        entry = tk.Entry(
            row, width=3, justify="center", font=theme.FONT_NUM,
            bg=theme.PAGE_ALT, fg=theme.INK, relief="flat",
            highlightthickness=1, highlightbackground=theme.GOLD_DARK,
            highlightcolor=theme.GOLD, insertbackground=theme.INK,
        )
        entry.insert(0, str(current))
        entry.pack(side="left", padx=(8, 10), pady=4)

        state = {"value": current}

        def apply_initiative(event=None, widget=entry):
            if not widget.winfo_exists():
                return
            raw = widget.get().strip()
            if not raw or not raw.isascii() or not raw.isdigit():
                widget.delete(0, "end")
                widget.insert(0, str(state["value"]))
                widget.bell()
                return
            number = int(raw)
            if number < 0 or number > 99:
                widget.delete(0, "end")
                widget.insert(0, str(state["value"]))
                widget.bell()
                return
            if number == state["value"]:
                return
            self.manager.set_scene_creature_initiative_by_id(
                scene_id, participant_id, number)
            state["value"] = number
            if self.current_scene_id == scene_id:
                self._refresh_scene_after_initiative(scene_id)

        entry.bind("<Return>", apply_initiative)
        entry.bind("<FocusOut>", apply_initiative)

        name_font = theme.FONT_BODY
        if dead:
            name_font = (theme.FONT_BODY[0], theme.FONT_BODY[1], "overstrike")
        name = tk.Label(
            row, text=label, font=name_font, bg=theme.PAGE_LIGHT,
            fg=theme.INK_SOFT if dead else theme.INK, anchor="w",
            cursor="hand2" if not player else "",
        )
        name.pack(side="left", fill="x", expand=True)
        if participant_id:
            self._scene_rows[participant_id] = shell
            self._scene_row_names[participant_id] = name
            self._scene_row_entries[participant_id] = entry
        if not player:
            name.bind(
                "<Button-1>",
                lambda event, item=creature: self._open_creature(
                    item.get("link"),
                    str(item.get("name") or "Существо")),
            )
        if player:
            tk.Label(
                row, image=theme.icon_photo(row, "users", 14, "moss"),
                bg=theme.PAGE_LIGHT,
            ).pack(side="left", padx=(0, 4))

        hp = theme.GhostButton(
            row, text=scene_creature_hp_text(creature), icon="shield",
            icon_color="accent",
            command=lambda: self._open_hp_dialog_by_id(
                scene_id, participant_id),
            font=theme.FONT_TINY, padx=8, pady=2,
        )
        hp.pack(side="right", padx=(6, 4))
        theme.IconButton(
            row, icon="trash", tooltip="Убрать участника", label="✕",
            command=lambda: self._delete_scene_creature_by_id(
                scene_id, participant_id),
            size=15, bg=theme.PAGE_LIGHT,
            activebackground=theme.PAGE_DEEP,
            highlightbackground=theme.PAGE_LIGHT, fg=theme.ACCENT,
        ).pack(side="right")
        if not player:
            theme.IconButton(
                row, icon="copy", tooltip="Дублировать существо", label="",
                command=lambda: self.add_creature(
                    scene_id, creature.get("link"),
                    _base_creature_name(creature.get("name"))),
                size=15, bg=theme.PAGE_LIGHT,
                activebackground=theme.PAGE_DEEP,
                highlightbackground=theme.PAGE_LIGHT, fg=theme.ACCENT,
            ).pack(side="right", padx=(0, 2))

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

