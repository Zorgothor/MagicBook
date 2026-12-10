"""Полка героев и главный экран книги."""

import tkinter as tk

import theme


class ShelfMixin:
    def _build_main_screen(self):
        if self.main_frame is not None:
            self.main_frame.destroy()
        if self.character_frame is not None:
            self.character_frame.destroy()
            self.character_frame = None
        self.main_frame, page = theme.book_page(self.root)

        hero = tk.Frame(page, bg=theme.PAGE)
        hero.pack(fill="x", padx=40, pady=(18, 0))
        theme.eyebrow(hero, "Полка героев", bg=theme.PAGE,
                      color=theme.INK_SOFT).pack(anchor="w")
        tk.Label(
            hero, text="Герои вашей книги", font=theme.FONT_NAME,
            bg=theme.PAGE, fg=theme.ACCENT_DARK, anchor="w",
        ).pack(anchor="w", pady=(2, 0))
        tk.Label(
            hero,
            text="Выберите персонажа, чтобы открыть его заклинания.",
            font=theme.FONT_BODY, bg=theme.PAGE, fg=theme.INK_SOFT,
            anchor="w",
        ).pack(anchor="w", pady=(3, 0))
        theme.hline(page, padx=40, pady=(10, 2))

        self.characters_frame = tk.Frame(page, bg=theme.PAGE)
        self.characters_frame.pack(fill="both", expand=True, padx=40,
                                   pady=(4, 0))
        self._refresh_characters()

        theme.hline(page, padx=40, pady=(8, 4))
        bottom = tk.Frame(page, bg=theme.PAGE)
        bottom.pack(fill="x", padx=40, pady=(0, 18))
        theme.BookButton(
            bottom, text="Добавить персонажа", icon="plus",
            command=self._add_character,
        ).pack()
        status = tk.Frame(bottom, bg=theme.PAGE)
        status.pack(pady=(8, 0))
        tk.Label(
            status, textvariable=self.status_var, font=theme.FONT_TINY,
            bg=theme.PAGE, fg=theme.INK_SOFT,
        ).pack()

    def _refresh_characters(self):
        for widget in self.characters_frame.winfo_children():
            widget.destroy()
        names = self.manager.list_characters()
        if not names:
            empty = tk.Frame(self.characters_frame, bg=theme.PAGE)
            empty.pack(expand=True)
            tk.Label(
                empty, image=theme.icon_photo(
                    self.characters_frame, "book", 42, "gold_dark"),
                bg=theme.PAGE,
            ).pack(pady=(0, 8))
            tk.Label(
                empty,
                text="Полка пока пуста.\n\nДобавьте первого персонажа — "
                     "и он займёт здесь своё место.",
                font=theme.FONT_SUBTITLE,
                bg=theme.PAGE,
                fg=theme.INK_SOFT,
                justify="center",
            ).pack(expand=True)
            return
        shelf = tk.Frame(self.characters_frame, bg=theme.PAGE)
        shelf.pack(expand=True)
        for index, name in enumerate(names):
            card = theme.CharacterCard(shelf, name, self._open_character)
            card.grid(row=index // 3, column=index % 3,
                      padx=10, pady=(6, 12))
        rows = (len(names) + 2) // 3
        tk.Frame(shelf, bg=theme.GOLD_DARK, height=1).grid(
            row=rows, column=0, columnspan=3, sticky="ew", padx=18, pady=(2, 0)
        )

    def _add_character(self):
        name = theme.ask_string(
            self.root, "Добавить персонажа", "Имя персонажа")
        if not name or not name.strip():
            return
        self.manager.create_character(name.strip())
        self._refresh_characters()

    # ---------- Экран персонажа ----------

