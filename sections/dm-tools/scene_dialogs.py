"""Диалоги боевых сцен: игроки, названия, HP, выбор сцены."""

import tkinter as tk

import theme
from scene_model import *
from scene_model import _scene_int, _base_creature_name


class SceneDialogsMixin:
    def _ask_confirm(self, title, text):
        result = {"value": False}
        top = tk.Toplevel(self.root)
        theme.prepare_window(top)
        top.title(title)
        top.configure(bg=theme.COVER_DARK)
        top.transient(self.root)
        top.resizable(False, False)
        top.protocol("WM_DELETE_WINDOW", lambda: theme.close_window(top))
        top.bind("<Escape>", lambda event: theme.close_window(top))
        cover, page = theme.book_page(top)
        theme.eyebrow(
            page, "Подтверждение", bg=theme.PAGE, color=theme.INK_SOFT,
        ).pack(fill="x", padx=24, pady=(16, 0))
        tk.Label(
            page, text=title, font=theme.FONT_HEADING,
            bg=theme.PAGE, fg=theme.ACCENT_DARK, anchor="w",
        ).pack(fill="x", padx=24, pady=(2, 4))
        theme.hline(page, padx=24, pady=(0, 10))
        tk.Label(
            page, text=text, font=theme.FONT_BODY, bg=theme.PAGE,
            fg=theme.INK, justify="left", wraplength=theme.scaled(top, 380),
        ).pack(fill="x", padx=24, pady=(0, 14))
        buttons = tk.Frame(page, bg=theme.PAGE)
        buttons.pack(fill="x", padx=24, pady=(0, 18))
        theme.GhostButton(
            buttons, text="Нет", command=lambda: theme.close_window(top),
            font=theme.FONT_BUTTON, padx=14, pady=7,
        ).pack(side="right")

        def confirm():
            result["value"] = True
            theme.close_window(top)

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
        theme.prepare_window(top)
        top.title("Добавить игрока")
        top.configure(bg=theme.COVER_DARK)
        top.transient(self.root)
        top.resizable(False, False)
        top.protocol("WM_DELETE_WINDOW", lambda: theme.close_window(top))
        top.bind("<Escape>", lambda event: theme.close_window(top))
        cover, page = theme.book_page(top)
        head = tk.Frame(page, bg=theme.PAGE)
        head.pack(fill="x", padx=24, pady=(16, 2))
        head.grid_columnconfigure(0, weight=1)
        head_text = tk.Frame(head, bg=theme.PAGE)
        head_text.grid(row=0, column=0, sticky="w")
        theme.eyebrow(
            head_text, "Новый участник", bg=theme.PAGE,
            color=theme.INK_SOFT,
        ).pack(anchor="w")
        tk.Label(
            head_text, text="Добавить игрока", font=theme.FONT_HEADING,
            bg=theme.PAGE, fg=theme.ACCENT_DARK, anchor="w",
        ).pack(anchor="w")
        theme.IconButton(
            head, icon="close", tooltip="Закрыть", label="✕",
            command=lambda: theme.close_window(top), size=16, bg=theme.PAGE,
            activebackground=theme.PAGE_DEEP, highlightbackground=theme.PAGE,
            fg=theme.ACCENT,
        ).grid(row=0, column=1, sticky="e")
        theme.hline(page, padx=24, pady=(6, 8))

        def field(label, initial):
            theme.eyebrow(
                page, label, bg=theme.PAGE, color=theme.INK_SOFT,
            ).pack(anchor="w", padx=24)
            entry = tk.Entry(
                page, font=theme.FONT_BODY, bg=theme.PAGE_LIGHT,
                fg=theme.INK, relief="flat", highlightthickness=1,
                highlightbackground=theme.GOLD_DARK,
                highlightcolor=theme.GOLD, insertbackground=theme.INK,
            )
            entry.pack(fill="x", padx=24, pady=(5, 8), ipady=6)
            theme.limit_entry(entry, 64)
            entry.insert(0, str(initial or "")[:64])
            return entry

        name_entry = field("Имя игрока", "")
        hp_entry = field("Максимальное HP", "10")
        error = tk.Label(
            page, text="", font=theme.FONT_TINY,
            bg=theme.PAGE, fg=theme.DANGER,
        )
        error.pack(anchor="w", padx=24)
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
            theme.close_window(top)

        name_entry.bind("<Return>", submit)
        hp_entry.bind("<Return>", submit)
        buttons = tk.Frame(page, bg=theme.PAGE)
        buttons.pack(fill="x", padx=20, pady=(6, 14))
        theme.GhostButton(
            buttons, text="Отмена", command=lambda: theme.close_window(top),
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

    def _ask_text(self, title, label, initial="", allow_empty=False,
                  confirm="Сохранить"):
        result = {"value": None}
        top = tk.Toplevel(self.root)
        theme.prepare_window(top)
        top.title(title)
        top.configure(bg=theme.COVER_DARK)
        top.transient(self.root)
        top.resizable(False, False)
        top.protocol("WM_DELETE_WINDOW", lambda: theme.close_window(top))
        top.bind("<Escape>", lambda event: theme.close_window(top))
        cover, page = theme.book_page(top)
        head = tk.Frame(page, bg=theme.PAGE)
        head.pack(fill="x", padx=24, pady=(16, 2))
        head.grid_columnconfigure(0, weight=1)
        head_text = tk.Frame(head, bg=theme.PAGE)
        head_text.grid(row=0, column=0, sticky="w")
        theme.eyebrow(
            head_text, "Боевая сцена", bg=theme.PAGE,
            color=theme.INK_SOFT,
        ).pack(anchor="w")
        tk.Label(
            head_text, text=title, font=theme.FONT_HEADING,
            bg=theme.PAGE, fg=theme.ACCENT_DARK, anchor="w",
        ).pack(anchor="w")
        theme.IconButton(
            head, icon="close", tooltip="Закрыть", label="✕",
            command=lambda: theme.close_window(top), size=16, bg=theme.PAGE,
            activebackground=theme.PAGE_DEEP, highlightbackground=theme.PAGE,
            fg=theme.ACCENT,
        ).grid(row=0, column=1, sticky="e")
        theme.hline(page, padx=24, pady=(6, 8))
        theme.eyebrow(
            page, label, bg=theme.PAGE, color=theme.INK_SOFT,
        ).pack(anchor="w", padx=24)
        entry = tk.Entry(
            page, font=theme.FONT_BODY, bg=theme.PAGE_LIGHT, fg=theme.INK,
            relief="flat", highlightthickness=1,
            highlightbackground=theme.GOLD_DARK, highlightcolor=theme.GOLD,
            insertbackground=theme.INK,
        )
        entry.pack(fill="x", padx=24, pady=(6, 8), ipady=6)
        theme.limit_entry(entry, 64)
        entry.insert(0, str(initial or "")[:64])
        entry.focus_set()
        entry.select_range(0, "end")

        def submit(event=None):
            value = entry.get().strip()
            if not value and not allow_empty:
                top.bell()
                return
            result["value"] = value
            theme.close_window(top)

        entry.bind("<Return>", submit)
        buttons = tk.Frame(page, bg=theme.PAGE)
        buttons.pack(fill="x", padx=20, pady=(0, 14))
        theme.GhostButton(
            buttons, text="Отмена", command=lambda: theme.close_window(top),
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
        if not theme.confirm(
                self.root, "Удалить боевую сцену",
                "Удалить сцену «{}»?\n\nЕё участники и сохранённое "
                "здоровье будут удалены.".format(name), "Удалить"):
            return
        if self.manager.delete_scene(scene_id):
            self.current_scene_id = None
            self._show_main()

    def _open_hp_dialog(self, scene_id, index, show_initiative=False):
        scene = self.manager.get_scene(scene_id)
        if scene is None:
            return
        creatures = scene.get("creatures") or []
        if index < 0 or index >= len(creatures):
            return
        creature = creatures[index]
        max_hp = _scene_int(creature.get("max_hp"))
        if max_hp <= 0 and not show_initiative:
            return
        hp = (max(0, min(_scene_int(creature.get("hp"), max_hp), max_hp))
              if max_hp > 0 else 0)
        initiative = scene_creature_initiative(creature)
        participant_id = str(creature.get("id") or "")
        label = scene_creature_labels(creatures)[index]

        top = tk.Toplevel(self.root)

        theme.prepare_window(top)
        top.title("Здоровье и инициатива" if show_initiative
                  else "Изменить здоровье")
        top.configure(bg=theme.COVER_DARK)
        top.transient(self.root)
        top.resizable(False, False)
        top.bind("<Escape>", lambda event: theme.close_window(top))
        cover, page = theme.book_page(top)
        head = tk.Frame(page, bg=theme.PAGE)
        head.pack(fill="x", padx=24, pady=(16, 2))
        head.grid_columnconfigure(0, weight=1)
        head_text = tk.Frame(head, bg=theme.PAGE)
        head_text.grid(row=0, column=0, sticky="w")
        theme.eyebrow(
            head_text, "Здоровье и инициатива" if show_initiative
            else "Здоровье", bg=theme.PAGE, color=theme.INK_SOFT,
        ).pack(anchor="w")
        tk.Label(
            head_text, text=label, font=theme.FONT_HEADING,
            bg=theme.PAGE, fg=theme.ACCENT_DARK, anchor="w",
        ).pack(anchor="w")
        theme.IconButton(
            head, icon="close", tooltip="Закрыть", label="✕",
            command=lambda: theme.close_window(top), size=16, bg=theme.PAGE,
            activebackground=theme.PAGE_DEEP, highlightbackground=theme.PAGE,
            fg=theme.ACCENT,
        ).grid(row=0, column=1, sticky="e")
        theme.hline(page, padx=24, pady=(6, 8))
        if max_hp > 0:
            tk.Label(
                page, text="Текущее здоровье: {}/{} HP".format(hp, max_hp),
                font=theme.FONT_SMALL, bg=theme.PAGE, fg=theme.INK,
            ).pack(anchor="w", padx=24)
            entry = tk.Entry(
                page, font=theme.FONT_BODY, bg=theme.PAGE_LIGHT, fg=theme.INK,
                relief="flat", highlightthickness=1,
                highlightbackground=theme.GOLD_DARK, highlightcolor=theme.GOLD,
                insertbackground=theme.INK, justify="center",
            )
            entry.pack(fill="x", padx=24, pady=(6, 8), ipady=6)
            entry.insert(0, "1")
            entry.focus_set()
            entry.select_range(0, "end")

            buttons = tk.Frame(page, bg=theme.PAGE)
            buttons.pack(fill="x", padx=20, pady=(0, 14))
            theme.BookButton(
                buttons, text="Урон", icon="swords",
                command=lambda: apply_hp("damage"),
                font=theme.FONT_BUTTON, padx=12, pady=7,
            ).pack(side="left", fill="x", expand=True)
            theme.GhostButton(
                buttons, text="Лечение", icon="heart",
                command=lambda: apply_hp("heal"),
                font=theme.FONT_BUTTON, padx=12, pady=7,
            ).pack(side="left", fill="x", expand=True, padx=(8, 0))

            def apply_hp(action):
                raw = entry.get().strip()
                if not raw or not raw.isascii() or not raw.isdigit():
                    entry.configure(
                        highlightbackground=theme.ACCENT,
                        highlightcolor=theme.ACCENT)
                    top.bell()
                    return
                amount = int(raw)
                current = max(0, min(_scene_int(creature.get("hp"), max_hp),
                                     max_hp))
                if action == "damage":
                    value = max(0, current - amount)
                else:
                    value = min(max_hp, current + amount)
                self.manager.set_scene_creature_hp(scene_id, index, value)
                top.grab_release()
                theme.close_window(top)
                if self.current_scene_id == scene_id:
                    self.open_scene(scene_id)
        else:
            tk.Label(
                page, text="Здоровье не задано",
                font=theme.FONT_SMALL, bg=theme.PAGE, fg=theme.INK_SOFT,
            ).pack(anchor="w", padx=24, pady=(0, 8))

        if show_initiative:
            theme.hline(page, padx=24, pady=(2, 6))
            tk.Label(
                page, text="Инициатива (0–99)",
                font=theme.FONT_SMALL, bg=theme.PAGE, fg=theme.INK,
            ).pack(anchor="w", padx=24)
            initiative_entry = tk.Entry(
                page, font=theme.FONT_BODY, bg=theme.PAGE_LIGHT, fg=theme.INK,
                relief="flat", highlightthickness=1,
                highlightbackground=theme.GOLD_DARK, highlightcolor=theme.GOLD,
                insertbackground=theme.INK, justify="center",
            )
            initiative_entry.pack(fill="x", padx=24, pady=(6, 8), ipady=6)
            initiative_entry.insert(0, str(initiative))

            def apply_initiative(event=None):
                raw = initiative_entry.get().strip()
                if not raw or not raw.isascii() or not raw.isdigit():
                    initiative_entry.configure(
                        highlightbackground=theme.ACCENT,
                        highlightcolor=theme.ACCENT)
                    top.bell()
                    return
                value = int(raw)
                if value < 0 or value > 99:
                    initiative_entry.configure(
                        highlightbackground=theme.ACCENT,
                        highlightcolor=theme.ACCENT)
                    top.bell()
                    return
                if not participant_id:
                    return
                if self.manager.set_scene_creature_initiative_by_id(
                        scene_id, participant_id, value) is not None:
                    initiative_entry.configure(
                        highlightbackground=theme.GOLD_DARK,
                        highlightcolor=theme.GOLD)
                    if self.current_scene_id == scene_id:
                        self._refresh_scene_after_initiative(scene_id)

            initiative_entry.bind("<Return>", apply_initiative)
            theme.GhostButton(
                page, text="Применить инициативу", icon="check",
                command=apply_initiative,
                font=theme.FONT_BUTTON, padx=12, pady=7,
            ).pack(fill="x", padx=24, pady=(0, 12))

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

    def choose_scene(self, link, name, on_open_scene=None):
        scenes = self.manager.list_scenes()
        top = tk.Toplevel(self.root)
        theme.prepare_window(top)
        top.title("Добавить в боевую сцену")
        top.geometry(theme.fit_geometry(top, 560, 520))
        top.configure(bg=theme.COVER_DARK)
        top.transient(self.root)
        top.bind("<Escape>", lambda event: theme.close_window(top))

        cover, page = theme.book_page(top)
        head = tk.Frame(page, bg=theme.PAGE)
        head.pack(fill="x", padx=24, pady=(16, 2))
        head.grid_columnconfigure(0, weight=1)
        head_text = tk.Frame(head, bg=theme.PAGE)
        head_text.grid(row=0, column=0, sticky="w")
        theme.eyebrow(
            head_text, "Бестиарий → сцена", bg=theme.PAGE,
            color=theme.INK_SOFT,
        ).pack(anchor="w")
        tk.Label(
            head_text, text="Добавить в боевую сцену", font=theme.FONT_HEADING,
            bg=theme.PAGE, fg=theme.ACCENT_DARK,
        ).pack(anchor="w")
        theme.IconButton(
            head, icon="close", tooltip="Закрыть", label="✕",
            command=lambda: theme.close_window(top), size=16, bg=theme.PAGE,
            activebackground=theme.PAGE_DEEP, highlightbackground=theme.PAGE,
            fg=theme.ACCENT,
        ).grid(row=0, column=1, sticky="e")
        theme.hline(page, padx=24, pady=(6, 8))

        body = tk.Frame(page, bg=theme.PAGE)
        body.pack(fill="both", expand=True, padx=24, pady=(0, 16))

        if not scenes:
            tk.Label(
                body, text="Сейчас нет боевых сцен", font=theme.FONT_SUBTITLE,
                bg=theme.PAGE, fg=theme.INK_SOFT,
            ).pack(pady=(30, 16))
            add = theme.BookButton(
                body, text="Добавить сцену", icon="plus")
            add.pack()

            def create_and_add():
                scene = self.manager.create_scene()
                self._add_with_health(scene.get("id"), link, name)
                theme.close_window(top)
                theme.alert(
                    self.root, "Готово",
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
                body, text=label, icon="map",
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
            theme.close_window(top)
            theme.alert(
                self.root, "Готово",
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
