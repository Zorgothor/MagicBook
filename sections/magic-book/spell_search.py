"""Общий поиск и добавление заклинаний."""

import queue
import threading

import tkinter as tk
from tkinter import ttk

import theme
from dnd_api import CONNECTION_ERROR_TEXT, fetch_spells
from spells import (ALL_FILTER, CURSE_FILTER, filter_spells,
                    level_sections, search_spells)
from ui_constants import DESCRIPTION_HINT


class SpellSearchMixin:
    def _open_spell_search(self):
        top = tk.Toplevel(self.root)
        theme.prepare_window(top)
        top.title("Добавить заклинание")
        top.geometry(theme.fit_geometry(top, 1040, 680))
        top.configure(bg=theme.COVER_DARK)
        top.transient(self.root)
        top.bind("<Escape>", lambda event: theme.close_window(top))

        cover, page = theme.book_page(top)

        head = tk.Frame(page, bg=theme.PAGE)
        head.pack(fill="x", padx=28, pady=(16, 2))
        head.grid_columnconfigure(1, weight=1)
        head_text = tk.Frame(head, bg=theme.PAGE)
        head_text.grid(row=0, column=0, sticky="w")
        theme.eyebrow(
            head_text, "Библиотека заклинаний", bg=theme.PAGE,
            color=theme.INK_SOFT,
        ).pack(anchor="w")
        tk.Label(
            head_text, text="Добавить заклинание", font=theme.FONT_NAME,
            bg=theme.PAGE, fg=theme.ACCENT_DARK, anchor="w",
        ).pack(anchor="w")
        theme.IconButton(
            head, icon="close", tooltip="Закрыть", label="✕",
            command=lambda: theme.close_window(top), size=17, bg=theme.PAGE,
            activebackground=theme.PAGE_DEEP, highlightbackground=theme.PAGE,
            fg=theme.ACCENT,
        ).grid(row=0, column=2, sticky="e")
        theme.hline(page, padx=28, pady=(8, 8))

        search_row = tk.Frame(page, bg=theme.PAGE)
        search_row.pack(fill="x", padx=28)
        theme.eyebrow(
            search_row, "Название", bg=theme.PAGE, color=theme.INK_SOFT,
        ).pack(anchor="w")
        query_var = tk.StringVar()
        field = tk.Frame(
            search_row, bg=theme.PAGE_LIGHT,
            highlightbackground=theme.GOLD_DARK, highlightthickness=1,
        )
        field.pack(fill="x", pady=(4, 4))
        tk.Label(
            field, image=theme.icon_photo(
                field, "search", 18, "soft"),
            bg=theme.PAGE_LIGHT,
        ).pack(side="left", padx=(9, 5))
        entry = tk.Entry(
            field,
            width=50,
            font=theme.FONT_ENTRY,
            textvariable=query_var,
            bg=theme.PAGE_LIGHT,
            fg=theme.INK,
            insertbackground=theme.INK,
            relief="flat",
            bd=0,
            highlightthickness=0,
        )
        entry.pack(side="left", fill="x", expand=True,
                   ipady=7, padx=(0, 8))

        status = tk.StringVar(value="Загрузка заклинаний с dnd.su…")
        tk.Label(
            search_row, textvariable=status, font=theme.FONT_TINY,
            bg=theme.PAGE, fg=theme.INK_SOFT, anchor="w", wraplength=900
        ).pack(fill="x")

        search_all_var = tk.BooleanVar(value=True)
        search_filter_vars = {}

        def on_search_all():
            if search_all_var.get():
                for variable in search_filter_vars.values():
                    variable.set(False)
            elif not any(v.get() for v in search_filter_vars.values()):
                search_all_var.set(True)
            refresh_suggestions()

        def on_search_section(section, variable):
            if variable.get():
                search_all_var.set(False)
            elif not any(v.get() for v in search_filter_vars.values()):
                search_all_var.set(True)
            refresh_suggestions()

        search_filter_card = tk.Frame(
            page, bg=theme.PAGE_ALT,
            highlightbackground=theme.GOLD_DARK, highlightthickness=1,
        )
        search_filter_card.pack(fill="x", padx=28, pady=(6, 0))
        search_filter_box = tk.Frame(search_filter_card, bg=theme.PAGE_ALT)
        search_filter_box.pack(fill="x", padx=12, pady=(7, 8))
        search_filter_head = tk.Frame(search_filter_box, bg=theme.PAGE_ALT)
        search_filter_head.pack(fill="x")
        theme.eyebrow(
            search_filter_head, "Фильтр по уровню", bg=theme.PAGE_ALT,
            color=theme.INK_SOFT,
        ).pack(side="left")

        def reset_search_filters():
            search_all_var.set(True)
            for variable in search_filter_vars.values():
                variable.set(False)
            refresh_suggestions()

        theme.GhostButton(
            search_filter_head, text="Сбросить", icon="close",
            command=reset_search_filters,
            font=theme.FONT_TINY, padx=8, pady=3,
            bg=theme.PAGE_ALT, activebackground=theme.PAGE_DEEP,
        ).pack(side="right")
        search_filters_toggle = theme.GhostButton(
            search_filter_head, text="Свернуть", icon="down",
            command=lambda: toggle_search_filters(),
            font=theme.FONT_TINY, padx=8, pady=3,
            bg=theme.PAGE_ALT, activebackground=theme.PAGE_DEEP,
        )
        search_filters_toggle.pack(side="right", padx=(0, 6))
        search_chips = tk.Frame(search_filter_box, bg=theme.PAGE_ALT)
        search_chips.pack(fill="x", pady=(4, 0))
        search_chip_rows = [tk.Frame(search_chips, bg=theme.PAGE_ALT),
                            tk.Frame(search_chips, bg=theme.PAGE_ALT)]
        search_chip_rows[0].pack(fill="x")
        search_chip_rows[1].pack(fill="x")

        def place_search_chip(widget, row):
            widget.pack(side="left", padx=(0, 7), pady=3)

        place_search_chip(theme.ToggleChip(
            search_chip_rows[0], text=ALL_FILTER,
            variable=search_all_var, command=on_search_all,
        ), search_chip_rows[0])
        for index, section in enumerate([CURSE_FILTER] + level_sections()):
            variable = tk.BooleanVar(value=False)
            search_filter_vars[section] = variable
            place_search_chip(theme.ToggleChip(
                search_chip_rows[0] if index < 4 else search_chip_rows[1],
                text=section, variable=variable,
                command=lambda s=section, v=variable: on_search_section(s, v),
            ), search_chip_rows[0] if index < 4 else search_chip_rows[1])

        search_filters_collapsed = {"value": False}

        def toggle_search_filters():
            search_filters_collapsed["value"] = not search_filters_collapsed["value"]
            if search_filters_collapsed["value"]:
                search_chips.pack_forget()
            else:
                search_chips.pack(fill="x", pady=(4, 0))
            search_filters_toggle.configure(text="Показать"
                    if search_filters_collapsed["value"] else "Свернуть")

        content = tk.Frame(page, bg=theme.PAGE)
        content.pack(fill="both", expand=True, padx=28, pady=(8, 6))

        left_shell = tk.Frame(content, bg=theme.PAGE_DEEP)
        left_shell.pack(side="left", fill="both", expand=True)
        left = tk.Frame(left_shell, bg=theme.PAGE_LIGHT)
        left.pack(fill="both", expand=True, padx=1, pady=1)
        theme.eyebrow(
            left, "Найденные заклинания", bg=theme.PAGE_LIGHT,
            color=theme.INK_SOFT,
        ).pack(anchor="w", padx=12, pady=(8, 3))
        listbox = tk.Listbox(
            left,
            width=34,
            font=theme.FONT_BODY,
            bg=theme.PAGE_LIGHT,
            fg=theme.INK,
            selectbackground=theme.SELECT_BG,
            selectforeground=theme.SELECT_FG,
            activestyle="none",
            bd=0,
            highlightthickness=0,
            selectmode="browse",
        )
        list_scroll = ttk.Scrollbar(
            left, orient="vertical", command=listbox.yview,
            style="Book.Vertical.TScrollbar"
        )
        listbox.configure(yscrollcommand=list_scroll.set)
        listbox.pack(side="left", fill="both", expand=True, padx=(8, 0),
                     pady=(0, 8))
        list_scroll.pack(side="right", fill="y", pady=(0, 8))

        right_shell = tk.Frame(content, bg=theme.PAGE_DEEP)
        right_shell.pack(side="right", fill="both", expand=True,
                         padx=(14, 0))
        right = tk.Frame(right_shell, bg=theme.PAGE_LIGHT)
        right.pack(fill="both", expand=True, padx=1, pady=1)
        theme.eyebrow(
            right, "Описание", bg=theme.PAGE_LIGHT,
            color=theme.INK_SOFT,
        ).pack(anchor="w", padx=12, pady=(8, 3))
        desc_view = self._make_description_panel(right)
        desc_view.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        self._set_message(desc_view, DESCRIPTION_HINT)

        suggestion_spells = []
        result_queue = queue.Queue()
        desc_token = {"value": 0}

        def fill_list(found):
            suggestion_spells.clear()
            listbox.delete(0, tk.END)
            for position, spell in enumerate(found):
                suggestion_spells.append(spell)
                index = listbox.size()
                listbox.insert(tk.END, spell.display_text)
                background = (theme.PAGE_LIGHT if position % 2 == 0
                              else theme.PAGE_ALT)
                listbox.itemconfig(
                    index,
                    background=background,
                    foreground=theme.INK,
                    selectbackground=theme.SELECT_BG,
                    selectforeground=theme.SELECT_FG,
                )
            try:
                update_add_button()
            except NameError:
                pass

        def refresh_suggestions(*args):
            if not self.fetched_spells:
                return
            query = query_var.get()
            selected = set()
            if not search_all_var.get():
                selected = {section for section, variable
                            in search_filter_vars.items() if variable.get()}
            self._set_message(desc_view, DESCRIPTION_HINT)
            if query.strip():
                found = filter_spells(
                    search_spells(self.fetched_spells, query), selected)
                fill_list(found)
                status.set(f"Найдено: {len(found)}" if found else "Ничего не найдено")
            else:
                found = sorted(self.fetched_spells, key=lambda s: s.name.lower())
                found = filter_spells(found, selected)
                fill_list(found)
                if found:
                    status.set(
                        f"Показано заклинаний: {len(found)}. "
                        "Начните вводить название."
                    )
                else:
                    status.set("Ничего не найдено")

        def on_select(event=None):
            selection = listbox.curselection()
            if not selection:
                update_add_button()
                return
            index = selection[0]
            if index >= len(suggestion_spells):
                update_add_button()
                return
            update_add_button()
            self._show_spell_description(suggestion_spells[index], desc_view, desc_token)

        def do_add(event=None):
            selection = listbox.curselection()
            if not selection:
                return
            spell = suggestion_spells[selection[0]]
            if self.manager.has_spell(self.current_character, spell):
                status.set("Заклинание уже добавлено")
                update_add_button()
                return
            self.manager.add_spell(self.current_character, spell)
            theme.close_window(top)
            self._refresh_spells()
            self._select_saved_spell(spell)

        bottom = tk.Frame(page, bg=theme.PAGE)
        bottom.pack(fill="x", padx=28, pady=(0, 18))
        add_button = theme.BookButton(
            bottom, text="Добавить в книгу", icon="plus", command=do_add,
        )
        add_button.pack(side="right")
        theme.GhostButton(bottom, text="Отмена", command=lambda: theme.close_window(top)).pack(
            side="right", padx=(0, 10)
        )

        def update_add_button():
            """Показывает, что выбранное заклинание уже есть у персонажа."""
            selection = listbox.curselection()
            spell = None
            if selection and selection[0] < len(suggestion_spells):
                spell = suggestion_spells[selection[0]]
            if spell is not None and self.manager.has_spell(self.current_character, spell):
                add_button.configure(
                    text="Заклинание уже добавлено",
                    state="disabled",
                    disabledforeground=theme.SELECT_FG,
                )
            else:
                add_button.configure(text="Добавить в книгу", state="normal")

        def apply_result(ok, spells):
            if ok and spells:
                self.fetched_spells = spells
                refresh_suggestions()
            else:
                status.set(CONNECTION_ERROR_TEXT)

        def poll_result():
            try:
                ok, spells = result_queue.get_nowait()
            except queue.Empty:
                try:
                    if top.winfo_exists():
                        top.after(150, poll_result)
                except Exception:
                    pass
                return
            try:
                if not top.winfo_exists():
                    return
            except Exception:
                return
            apply_result(ok, spells)

        def load_spells():
            try:
                ok, spells = fetch_spells()
            except Exception:
                ok, spells = False, []
            result_queue.put((ok, spells))

        query_var.trace_add("write", refresh_suggestions)
        listbox.bind("<<ListboxSelect>>", on_select)
        listbox.bind("<Double-Button-1>", do_add)

        if self.fetched_spells:
            refresh_suggestions()
        else:
            threading.Thread(target=load_spells, daemon=True).start()
            top.after(150, poll_result)

        top.lift()
        entry.focus_force()
        top.after(150, entry.focus_force)

    # ---------- Переходы ----------

