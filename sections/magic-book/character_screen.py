"""Экран персонажа, фильтры и список его заклинаний."""

import tkinter as tk
from tkinter import ttk

import theme
from spells import (ALL_FILTER, CURSE_FILTER, filter_spells,
                    level_sections, sorted_sections)
from ui_constants import DESCRIPTION_HINT


class CharacterScreenMixin:
    def _build_character_screen(self, name):
        if getattr(self, "character_view", "spells") == "items":
            self._build_character_items_screen(name)
            return
        self._build_character_spells_screen(name)

    def _switch_to_character_items(self):
        if not self.current_character:
            return
        self.character_view = "items"
        self._build_character_screen(self.current_character)

    def _switch_to_character_spells(self):
        if not self.current_character:
            return
        self.character_view = "spells"
        self._build_character_screen(self.current_character)

    def _build_character_header(self, page, name, subtitle, action_text,
                                action_command, toggle_text, toggle_command):
        header = tk.Frame(page, bg=theme.PAGE)
        header.pack(fill="x", padx=28, pady=(14, 2))
        header.grid_columnconfigure(0, weight=1, uniform="side")
        header.grid_columnconfigure(2, weight=1, uniform="side")
        back_button = theme.GhostButton(
            header, text="Назад", icon="back", command=self._back_to_main,
            font=theme.FONT_SMALL, padx=10, pady=6,
        )
        back_button.grid(row=0, column=0, sticky="w")
        title_box = tk.Frame(header, bg=theme.PAGE)
        title_box.grid(row=0, column=1)
        theme.eyebrow(
            title_box, "Лист персонажа", bg=theme.PAGE,
            color=theme.INK_SOFT,
        ).pack()
        name_row = tk.Frame(title_box, bg=theme.PAGE)
        name_row.pack()
        title_label = tk.Label(
            name_row, text=name, font=theme.FONT_NAME,
            bg=theme.PAGE, fg=theme.ACCENT_DARK, justify="center",
        )
        title_label.pack(side="left")
        theme.IconButton(
            name_row, icon="pencil", tooltip="Изменить имя",
            label="✎", command=self._rename_character,
            size=15, bg=theme.PAGE, activebackground=theme.PAGE_DEEP,
            highlightbackground=theme.PAGE, fg=theme.ACCENT,
        ).pack(side="left", padx=(4, 0))
        tk.Label(
            title_box, text=subtitle, font=theme.FONT_TINY,
            bg=theme.PAGE, fg=theme.INK_SOFT,
        ).pack()
        add_button = theme.BookButton(
            header, text=action_text, icon="plus",
            command=action_command,
        )
        add_button.grid(row=0, column=2, sticky="e")

        def resize_title(event=None):
            width = event.width if event is not None else header.winfo_width()
            side = max(back_button.winfo_reqwidth(),
                       add_button.winfo_reqwidth()) + 24
            available = max(180, width - 2 * side)
            title_label.configure(wraplength=available)

        header.bind("<Configure>", resize_title, add="+")
        header.after_idle(resize_title)

        toggle_row = tk.Frame(page, bg=theme.PAGE)
        toggle_row.pack(fill="x", padx=28, pady=(4, 0))
        theme.GhostButton(
            toggle_row, text=toggle_text, icon="tab",
            command=toggle_command,
            font=theme.FONT_SMALL, padx=10, pady=5,
        ).pack(side="left")

        theme.hline(page, padx=28, pady=(8, 4))
        return header

    def _build_character_spells_screen(self, name):
        if self.main_frame is not None:
            self.main_frame.destroy()
            self.main_frame = None
        if self.character_frame is not None:
            self.character_frame.destroy()
        self.current_character = name
        self.selected_spell = None
        self.character_frame, page = theme.book_page(self.root)
        self._build_character_header(
            page, name, "заклинания персонажа",
            "Добавить заклинание", self._open_spell_search,
            "Магические предметы", self._switch_to_character_items,
        )

        filter_card = tk.Frame(
            page, bg=theme.PAGE_ALT,
            highlightbackground=theme.GOLD_DARK, highlightthickness=1,
        )
        filter_card.pack(fill="x", padx=28)
        filter_box = tk.Frame(filter_card, bg=theme.PAGE_ALT)
        filter_box.pack(fill="x", padx=12, pady=(7, 8))
        filter_head = tk.Frame(filter_box, bg=theme.PAGE_ALT)
        filter_head.pack(fill="x")
        theme.eyebrow(
            filter_head, "Фильтр по уровню", bg=theme.PAGE_ALT,
            color=theme.INK_SOFT,
        ).pack(side="left")
        theme.GhostButton(
            filter_head, text="Сбросить", icon="close",
            command=self._reset_filters,
            font=theme.FONT_TINY, padx=8, pady=3,
            bg=theme.PAGE_ALT, activebackground=theme.PAGE_DEEP,
        ).pack(side="right")
        filters_toggle = theme.GhostButton(
            filter_head, text="Свернуть", icon="down",
            command=lambda: toggle_filters(),
            font=theme.FONT_TINY, padx=8, pady=3,
            bg=theme.PAGE_ALT, activebackground=theme.PAGE_DEEP,
        )
        filters_toggle.pack(side="right", padx=(0, 6))
        chips = tk.Frame(filter_box, bg=theme.PAGE_ALT)
        chips.pack(fill="x", pady=(4, 0))

        self.section_vars = {}
        self.all_var.set(True)
        chip_rows = [tk.Frame(chips, bg=theme.PAGE_ALT),
                     tk.Frame(chips, bg=theme.PAGE_ALT)]
        chip_rows[0].pack(fill="x")
        chip_rows[1].pack(fill="x")

        def place_chip(widget, row):
            widget.pack(side="left", padx=(0, 7), pady=3)

        place_chip(theme.ToggleChip(
            chip_rows[0], text=ALL_FILTER, variable=self.all_var,
            command=self._on_all_changed,
        ), chip_rows[0])

        for i, section in enumerate([CURSE_FILTER] + level_sections()):
            var = tk.BooleanVar(value=False)
            self.section_vars[section] = var
            chip = theme.ToggleChip(
                chip_rows[0] if i < 4 else chip_rows[1],
                text=section, variable=var,
                command=lambda s=section, v=var: self._on_section_changed(s, v),
            )
            place_chip(chip, chip_rows[0] if i < 4 else chip_rows[1])

        def toggle_filters():
            self.character_filters_collapsed = not self.character_filters_collapsed
            if self.character_filters_collapsed:
                chips.pack_forget()
            else:
                chips.pack(fill="x", pady=(4, 0))
            filters_toggle.configure(text="Показать"
                    if self.character_filters_collapsed else "Свернуть")

        if self.character_filters_collapsed:
            chips.pack_forget()
            filters_toggle.configure(text="Показать")

        status = tk.Frame(page, bg=theme.PAGE)
        status.pack(side="bottom", fill="x", padx=28, pady=(8, 12))
        tk.Label(
            status, textvariable=self.status_var, font=theme.FONT_TINY,
            bg=theme.PAGE, fg=theme.INK_SOFT,
        ).pack(side="left")
        theme.GhostButton(
            status, text="Удалить персонажа", icon="trash",
            command=self._delete_character,
            fg=theme.ACCENT, icon_color="accent",
            font=theme.FONT_TINY, padx=8, pady=3,
        ).pack(side="right")

        content = tk.Frame(page, bg=theme.PAGE)
        content.pack(fill="both", expand=True, padx=28, pady=(10, 0))

        left_shell = tk.Frame(content, bg=theme.PAGE_DEEP)
        left_shell.pack(side="left", fill="both", expand=True)
        left = tk.Frame(left_shell, bg=theme.PAGE_LIGHT)
        left.pack(fill="both", expand=True, padx=1, pady=1)
        left_head = tk.Frame(left, bg=theme.PAGE_LIGHT)
        left_head.pack(fill="x", padx=12, pady=(8, 3))
        theme.eyebrow(
            left_head, "Заклинания", bg=theme.PAGE_LIGHT,
            color=theme.INK_SOFT,
        ).pack(side="left")
        tk.Label(
            left_head, text="книга героя", font=theme.FONT_TINY,
            bg=theme.PAGE_LIGHT, fg=theme.INK_FAINT,
        ).pack(side="right")
        list_holder = tk.Frame(left, bg=theme.PAGE_LIGHT)
        list_holder.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        self.listbox = tk.Listbox(
            list_holder,
            font=theme.FONT_BODY,
            bg=theme.PAGE_LIGHT,
            fg=theme.INK,
            selectbackground=theme.SELECT_BG,
            selectforeground=theme.SELECT_FG,
            activestyle="none",
            bd=0,
            highlightthickness=0,
            width=30,
            selectmode="browse",
        )
        list_scroll = ttk.Scrollbar(
            list_holder, orient="vertical", command=self.listbox.yview,
            style="Book.Vertical.TScrollbar"
        )
        self.listbox.configure(yscrollcommand=list_scroll.set)
        self.listbox.pack(side="left", fill="both", expand=True)
        list_scroll.pack(side="right", fill="y")
        self.listbox.bind("<<ListboxSelect>>", self._on_saved_spell_selected)
        self.listbox.bind("<Delete>", lambda event: self._delete_selected_spell())

        right_shell = tk.Frame(content, bg=theme.PAGE_DEEP)
        right_shell.pack(side="right", fill="both", expand=True,
                         padx=(14, 0))
        right = tk.Frame(right_shell, bg=theme.PAGE_LIGHT)
        right.pack(fill="both", expand=True, padx=1, pady=1)
        right_header = tk.Frame(right, bg=theme.PAGE_LIGHT)
        right_header.pack(fill="x", padx=12, pady=(8, 3))
        theme.eyebrow(
            right_header, "Описание", bg=theme.PAGE_LIGHT,
            color=theme.INK_SOFT,
        ).pack(side="left")
        self.delete_spell_button = theme.GhostButton(
            right_header, text="Удалить", icon="trash",
            command=self._delete_selected_spell,
            fg=theme.ACCENT, icon_color="accent",
            font=theme.FONT_TINY, padx=8, pady=3,
        )
        self.description_view = self._make_description_panel(right)
        self.description_view.pack(fill="both", expand=True, padx=8,
                                   pady=(0, 8))
        self._desc_token = {"value": 0}
        self._set_message(self.description_view, DESCRIPTION_HINT)

        self._refresh_spells()

    def _on_all_changed(self, *args):
        if self.all_var.get():
            for var in self.section_vars.values():
                var.set(False)
        else:
            if not any(var.get() for var in self.section_vars.values()):
                self.all_var.set(True)
        self._refresh_spells()

    def _on_section_changed(self, section, var):
        if var.get():
            self.all_var.set(False)
        elif not any(v.get() for v in self.section_vars.values()):
            self.all_var.set(True)
        self._refresh_spells()

    def _reset_filters(self):
        self.all_var.set(True)
        for var in self.section_vars.values():
            var.set(False)
        self._refresh_spells()

    def _update_delete_button(self):
        """Кнопка удаления нужна только при выбранном заклинании."""
        button = getattr(self, "delete_spell_button", None)
        if button is None:
            return
        if self.selected_spell is None:
            button.pack_forget()
        elif not button.winfo_manager():
            button.pack(side="right")

    def _refresh_spells(self):
        self.selected_spell = None
        self._update_delete_button()
        if getattr(self, "description_view", None) is not None:
            self._set_message(self.description_view, DESCRIPTION_HINT)
        spells = self.manager.get_spells(self.current_character)
        selected = set()
        if not self.all_var.get():
            selected = {s for s, v in self.section_vars.items() if v.get()}
        visible = filter_spells(spells, selected)
        self.listbox.delete(0, tk.END)
        self.list_spell_map = []
        grouped = {}
        for spell in visible:
            grouped.setdefault(spell.section, []).append(spell)

        row_in_section = 0
        for section in sorted_sections(grouped.keys()):
            if self.list_spell_map:
                self._insert_list_row("", None, theme.PAGE_LIGHT)
            index = self.listbox.size()
            self.listbox.insert(tk.END, f"◆  {section}")
            self.listbox.itemconfig(
                index,
                foreground=theme.ACCENT_DARK,
                background=theme.PAGE_DEEP,
                selectbackground=theme.PAGE_DEEP,
                selectforeground=theme.ACCENT_DARK,
            )
            self.list_spell_map.append(None)
            row_in_section = 0
            for spell in grouped[section]:
                background = (theme.PAGE_LIGHT if row_in_section % 2 == 0
                          else theme.PAGE_ALT)
                self._insert_list_row(spell.display_text, spell, background)
                row_in_section += 1

        if not visible:
            self.listbox.insert(tk.END, "Заклинаний нет. Нажмите «Добавить заклинание».")
            self.list_spell_map.append(None)

    def _insert_list_row(self, text, spell, background):
        index = self.listbox.size()
        self.listbox.insert(tk.END, text)
        self.listbox.itemconfig(
            index,
            background=background,
            foreground=theme.INK,
            selectbackground=theme.SELECT_BG,
            selectforeground=theme.SELECT_FG,
        )
        self.list_spell_map.append(spell)

    def _on_saved_spell_selected(self, event=None):
        selection = self.listbox.curselection()
        if not selection:
            self.selected_spell = None
            self._update_delete_button()
            self._set_message(self.description_view, DESCRIPTION_HINT)
            return
        index = selection[0]
        if index >= len(self.list_spell_map):
            return
        spell = self.list_spell_map[index]
        if spell is None:
            self.selected_spell = None
            self._update_delete_button()
            self._set_message(self.description_view, DESCRIPTION_HINT)
            return
        self.selected_spell = spell
        self._show_spell_description(spell, self.description_view, self._desc_token)
        self._update_delete_button()

    def _select_saved_spell(self, spell):
        for index, candidate in enumerate(self.list_spell_map):
            if candidate is spell:
                self.listbox.selection_clear(0, tk.END)
                self.listbox.selection_set(index)
                self.listbox.see(index)
                self.selected_spell = spell
                self._show_spell_description(spell, self.description_view, self._desc_token)
                self._update_delete_button()
                return

    # ---------- Удаление ----------

    def _delete_selected_spell(self):
        spell = self.selected_spell
        if spell is None:
            return
        question = (
            f"Удалить «{spell.name}» из книги персонажа "
            f"«{self.current_character}»?"
        )
        if not theme.confirm(self.root, "Удалить заклинание", question,
                             "Удалить"):
            return
        self.manager.delete_spell(self.current_character, spell)
        self.selected_spell = None
        self._refresh_spells()
        self._set_message(self.description_view, DESCRIPTION_HINT)

    def _rename_character(self):
        name = self.current_character
        if not name:
            return
        value = theme.ask_string(
            self.root, "Изменить имя персонажа", "Новое имя персонажа",
            initial=name, confirm="Сохранить",
        )
        if value is None:
            return
        value = value.strip()
        if not value or value == name:
            return
        if not self.manager.rename_character(name, value):
            theme.alert(
                self.root, "Изменить имя персонажа",
                "Персонаж с именем «{}» уже существует.".format(value),
            )
            return
        self.current_character = value
        self._build_character_screen(value)

    def _delete_character(self):
        name = self.current_character
        if not name:
            return
        question = (
            f"Удалить персонажа «{name}»?\n\n"
            "Все его заклинания тоже будут удалены."
        )
        if not theme.confirm(self.root, "Удалить персонажа", question,
                             "Удалить"):
            return
        self.manager.delete_character(name)
        self.current_character = None
        self.character_view = "spells"
        self.selected_spell = None
        self._build_main_screen()

    # ---------- Добавление заклинания ----------

