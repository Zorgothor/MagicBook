import queue
import threading
import time
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

import theme
from characters import CharacterManager
from description import creature_links, plain_blocks
from description_view import DescriptionView
from dnd_api import (
    CONNECTION_ERROR_TEXT,
    check_internet,
    fetch_creature,
    fetch_spell_description,
    fetch_spells,
)
from spells import ALL_FILTER, CURSE_FILTER, filter_spells, level_sections, search_spells, sorted_sections

DESCRIPTION_HINT = "Выберите заклинание — и на этой странице появится его описание."
DESCRIPTION_LOADING = "Загрузка описания…"


class MagicBookApp:
    def __init__(self, root):
        self.root = root
        theme.configure_root(root)
        self.manager = CharacterManager()
        self.online = check_internet()
        self.fetched_spells = []
        self._links_by_name = {}
        self._refresh_started = False
        self.current_character = None
        self.selected_spell = None
        self._creature_windows = {}
        self.all_var = tk.BooleanVar(value=True)
        self.section_vars = {}
        self.list_spell_map = []
        self.main_frame = None
        self.character_frame = None
        self.status_var = tk.StringVar(
            value="● Онлайн" if self.online else CONNECTION_ERROR_TEXT
        )
        self._build_main_screen()
        self._prefetch_spells()

    # ---------- Общие помощники ----------

    def _make_description_panel(self, parent):
        view = DescriptionView(parent)
        view.set_creature_handler(self._open_creature)
        return view

    @staticmethod
    def _set_message(view, value):
        try:
            if not view.winfo_exists():
                return
            view.set_message(value)
        except Exception:
            pass

    @staticmethod
    def _set_description(view, title, blocks):
        try:
            if not view.winfo_exists():
                return
            view.set_blocks(title, blocks)
        except Exception:
            pass

    def _merge_links(self, spells):
        for spell in spells:
            link = getattr(spell, "link", "")
            if link:
                self._links_by_name.setdefault(spell.name.lower(), link)

    def _apply_links_to_saved(self):
        changed = False
        for character in self.manager.characters:
            for spell in character.spells:
                if not spell.link:
                    link = self._links_by_name.get(spell.name.lower(), "")
                    if link:
                        spell.link = link
                        changed = True
        if changed:
            self.manager.save()

    def _prefetch_spells(self):
        """Заранее загружает список заклинаний: поиск открывается мгновенно,
        а к сохранённым заклинаниям подтягиваются ссылки на dnd.su."""
        result_queue = queue.Queue()

        def worker():
            try:
                ok, spells = fetch_spells()
            except Exception:
                ok, spells = False, []
            result_queue.put((ok, spells))

        threading.Thread(target=worker, daemon=True).start()

        def poll():
            try:
                ok, spells = result_queue.get_nowait()
            except queue.Empty:
                try:
                    self.root.after(300, poll)
                except Exception:
                    pass
                return
            if not ok or not spells:
                if self.online:
                    self._refresh_saved_descriptions()
                return
            if not self.online:
                self.online = True
                self.status_var.set("● Онлайн")
            if not self.fetched_spells:
                self.fetched_spells = spells
            self._merge_links(spells)
            self._apply_links_to_saved()
            self._refresh_saved_descriptions()

        try:
            self.root.after(300, poll)
        except Exception:
            pass

    def _find_spell_by_link(self, link):
        for character in self.manager.characters:
            for spell in character.spells:
                if str(getattr(spell, "link", "") or "").strip() == link:
                    return spell
        return None

    # ---------- Призванные существа ----------

    def _stored_creature_links(self):
        """Пути существ из всех сохранённых описаний."""
        paths = []
        for blocks in self.manager.descriptions.values():
            for path in creature_links(blocks):
                if path not in paths:
                    paths.append(path)
        return paths

    def _ensure_creatures(self, paths, done=None, refresh=False):
        """Загружает характеристики существ.

        По умолчанию догружает только тех, кого ещё нет в книге. С refresh=True
        обновляет и сохранённые: старые версии приложения могли разобрать
        статблок не полностью, и такой кэш надо перечитать с сайта.
        """
        missing = []
        for path in paths or []:
            key = str(path or "").strip()
            if not key or key in missing:
                continue
            if refresh or not self.manager.has_creature(key):
                missing.append(key)
        if not missing:
            if callable(done):
                done()
            return

        result_queue = queue.Queue()

        def worker():
            found = []
            for path in missing:
                try:
                    ok, creature = fetch_creature(path)
                except Exception:
                    ok, creature = False, None
                if ok and creature:
                    found.append(creature)
                time.sleep(0.15)
            result_queue.put(found)

        threading.Thread(target=worker, daemon=True).start()

        def poll():
            try:
                found = result_queue.get_nowait()
            except queue.Empty:
                try:
                    self.root.after(250, poll)
                except Exception:
                    pass
                return
            changed = False
            for creature in found:
                self.manager.set_creature(
                    creature.get("link"),
                    creature.get("name"),
                    creature.get("blocks"),
                )
                changed = True
            if changed:
                self.manager.save()
            if callable(done):
                done()

        try:
            self.root.after(250, poll)
        except Exception:
            pass

    def _close_creature(self, path):
        window = self._creature_windows.pop(path, None)
        if window is None:
            return
        try:
            window.grab_release()
        except Exception:
            pass
        try:
            window.destroy()
        except Exception:
            pass

    def _open_creature(self, path):
        """Модальное окно с характеристиками призванного существа."""
        key = str(path or "").strip()
        if not key:
            return
        existing = self._creature_windows.get(key)
        if existing is not None:
            try:
                if existing.winfo_exists():
                    existing.deiconify()
                    existing.lift()
                    existing.focus_force()
                    return
            except Exception:
                pass
            self._creature_windows.pop(key, None)

        top = tk.Toplevel(self.root)
        self._creature_windows[key] = top
        top.title("Существо")
        top.geometry("820x700")
        top.configure(bg=theme.COVER)
        top.transient(self.root)
        top.protocol("WM_DELETE_WINDOW", lambda k=key: self._close_creature(k))
        top.bind("<Escape>", lambda event, k=key: self._close_creature(k))

        cover, page = theme.book_page(top)
        head = tk.Frame(page, bg=theme.PAGE)
        head.pack(fill="x", padx=22, pady=(14, 2))
        title_var = tk.StringVar(value="Существо")
        tk.Label(
            head, textvariable=title_var, font=theme.FONT_HEADING,
            bg=theme.PAGE, fg=theme.ACCENT_DARK
        ).pack(side="left")
        theme.GhostButton(
            head, text="✕", command=lambda k=key: self._close_creature(k),
            fg=theme.ACCENT, padx=10, pady=2,
        ).pack(side="right")
        theme.hline(page, padx=22, pady=(4, 6))

        view = self._make_description_panel(page)
        view.pack(fill="both", expand=True, padx=22, pady=(0, 16))

        record = self.manager.get_creature(key)
        cached_blocks = list((record or {}).get("blocks") or [])
        if cached_blocks:
            name = str(record.get("name") or "Существо")
            title_var.set(name)
            top.title(name)
            self._set_description(view, "", cached_blocks)
        else:
            self._set_message(view, "Загрузка характеристик…")
        try:
            top.grab_set()
        except Exception:
            pass

        if cached_blocks and not self.online:
            return

        result_queue = queue.Queue()

        def worker():
            try:
                ok, creature = fetch_creature(key)
            except Exception:
                ok, creature = False, None
            result_queue.put((ok, creature))

        threading.Thread(target=worker, daemon=True).start()

        def poll():
            try:
                ok, creature = result_queue.get_nowait()
            except queue.Empty:
                try:
                    if top.winfo_exists():
                        top.after(200, poll)
                except Exception:
                    pass
                return
            try:
                if not top.winfo_exists() or not view.winfo_exists():
                    return
            except Exception:
                return
            if ok and creature:
                self.manager.set_creature(
                    creature.get("link"), creature.get("name"), creature.get("blocks")
                )
                self.manager.save()
                name = str(creature.get("name") or "Существо")
                title_var.set(name)
                top.title(name)
                self._set_description(view, "", creature.get("blocks"))
            elif not cached_blocks:
                self._set_message(view, CONNECTION_ERROR_TEXT)

        top.after(200, poll)

    def _refresh_visible_description(self):
        spell = self.selected_spell
        view = getattr(self, "description_view", None)
        if spell is None or view is None:
            return
        blocks = self.manager.get_description(spell)
        if blocks:
            self._set_description(view, spell.name, blocks)

    def _refresh_saved_descriptions(self):
        """При запуске обновляет описания сохранённых заклинаний с dnd.su."""
        if self._refresh_started:
            return
        self._refresh_started = True

        spells = {}
        for character in self.manager.characters:
            for spell in character.spells:
                link = str(getattr(spell, "link", "") or "").strip()
                if link and link not in spells:
                    spells[link] = spell
        if not spells:
            return

        # Старые сохранения могли не содержать характеристик существ, а кэш,
        # разобранный прежней версией, мог быть неполным: перечитываем всех.
        self._ensure_creatures(self._stored_creature_links(), refresh=True)

        result_queue = queue.Queue()

        def worker():
            updated = []
            for link in spells:
                try:
                    ok, blocks = fetch_spell_description(link)
                except Exception:
                    ok, blocks = False, []
                if ok and blocks:
                    updated.append((link, blocks))
                time.sleep(0.15)
            result_queue.put(updated)

        threading.Thread(target=worker, daemon=True).start()

        def poll():
            try:
                updated = result_queue.get_nowait()
            except queue.Empty:
                try:
                    self.root.after(250, poll)
                except Exception:
                    pass
                return
            if not updated:
                return
            changed = False
            paths = []
            for link, blocks in updated:
                spell = self._find_spell_by_link(link)
                if spell is None:
                    continue
                self.manager.set_description(spell, blocks)
                changed = True
                for path in creature_links(blocks):
                    if path not in paths:
                        paths.append(path)
            if changed:
                self.manager.save()
                self._refresh_visible_description()
            self._ensure_creatures(paths)

        try:
            self.root.after(250, poll)
        except Exception:
            pass

    def _show_spell_description(self, spell, view, token):
        """Показывает описание заклинания, загружая его с dnd.su при необходимости."""
        token["value"] += 1
        request_id = token["value"]

        description = self.manager.get_description(spell)
        if description:
            self._set_description(view, spell.name, description)
            self._ensure_creatures(creature_links(description))
            return

        self._set_description(view, spell.name, plain_blocks(DESCRIPTION_LOADING))

        result_queue = queue.Queue()

        def worker():
            link = spell.link
            if not link:
                link = self._links_by_name.get(spell.name.lower(), "")
            if not link:
                try:
                    ok, spells = fetch_spells()
                except Exception:
                    ok, spells = False, []
                if ok:
                    self._merge_links(spells)
                    link = self._links_by_name.get(spell.name.lower(), "")
            if not link:
                result_queue.put(("", False, []))
                return
            try:
                ok, description = fetch_spell_description(link)
            except Exception:
                ok, description = False, []
            result_queue.put((link, ok, description))

        threading.Thread(target=worker, daemon=True).start()

        def poll():
            try:
                link, ok, description = result_queue.get_nowait()
            except queue.Empty:
                try:
                    self.root.after(150, poll)
                except Exception:
                    pass
                return
            if ok and description:
                spell.link = link
                if self.manager.is_spell_owned(spell):
                    self.manager.set_description(spell, description)
                    self.manager.save()
                    self._ensure_creatures(creature_links(description))
                if not self.online:
                    self.online = True
                    self.status_var.set("● Онлайн")
            if token["value"] != request_id:
                return
            if ok and description:
                self._set_description(view, spell.name, description)
            else:
                if not self.online:
                    self.status_var.set(CONNECTION_ERROR_TEXT)
                self._set_description(
                    view, spell.name, plain_blocks(CONNECTION_ERROR_TEXT)
                )

        try:
            self.root.after(150, poll)
        except Exception:
            pass

    # ---------- Главный экран ----------

    def _build_main_screen(self):
        if self.main_frame is not None:
            self.main_frame.destroy()
        if self.character_frame is not None:
            self.character_frame.destroy()
            self.character_frame = None
        self.main_frame, page = theme.book_page(self.root)

        header = tk.Frame(page, bg=theme.PAGE)
        header.pack(fill="x", pady=(26, 4))
        tk.Label(
            header, text="MagicBook", font=theme.FONT_TITLE,
            bg=theme.PAGE, fg=theme.ACCENT_DARK
        ).pack()
        tk.Label(
            header, text="Книга заклинаний", font=theme.FONT_SUBTITLE,
            bg=theme.PAGE, fg=theme.INK_SOFT
        ).pack(pady=(0, 6))
        theme.ornament(page).pack(pady=(2, 2))
        theme.hline(page)

        self.characters_frame = tk.Frame(page, bg=theme.PAGE)
        self.characters_frame.pack(fill="both", expand=True, padx=30, pady=(4, 0))
        self._refresh_characters()

        theme.hline(page, pady=(8, 4))
        bottom = tk.Frame(page, bg=theme.PAGE)
        bottom.pack(fill="x", padx=24, pady=(0, 18))
        theme.BookButton(bottom, text="+  Добавить персонажа", command=self._add_character).pack()
        tk.Label(
            bottom, textvariable=self.status_var, font=theme.FONT_TINY,
            bg=theme.PAGE, fg=theme.INK_SOFT
        ).pack(pady=(8, 0))

    def _refresh_characters(self):
        for widget in self.characters_frame.winfo_children():
            widget.destroy()
        names = self.manager.list_characters()
        if not names:
            tk.Label(
                self.characters_frame,
                text="Полка пока пуста.\n\nДобавьте первого персонажа — и он займёт здесь своё место.",
                font=theme.FONT_SUBTITLE,
                bg=theme.PAGE,
                fg=theme.INK_SOFT,
                justify="center",
            ).pack(expand=True)
            return
        shelf = tk.Frame(self.characters_frame, bg=theme.PAGE)
        shelf.pack(expand=True)
        tk.Label(
            shelf, text="ПОЛКА ГЕРОЕВ", font=theme.FONT_TINY,
            bg=theme.PAGE, fg=theme.INK_SOFT
        ).grid(row=0, column=0, columnspan=3, pady=(0, 2))
        for index, name in enumerate(names):
            card = theme.CharacterCard(shelf, name, self._open_character)
            card.grid(row=1 + index // 3, column=index % 3, padx=12, pady=(6, 12))
        rows = 1 + (len(names) + 2) // 3
        tk.Frame(shelf, bg=theme.GOLD_DARK, height=1).grid(
            row=rows, column=0, columnspan=3, sticky="ew", padx=18
        )

    def _add_character(self):
        name = simpledialog.askstring("Добавить персонажа", "Имя персонажа:", parent=self.root)
        if not name or not name.strip():
            return
        self.manager.create_character(name.strip())
        self._refresh_characters()

    # ---------- Экран персонажа ----------

    def _build_character_screen(self, name):
        if self.main_frame is not None:
            self.main_frame.destroy()
            self.main_frame = None
        if self.character_frame is not None:
            self.character_frame.destroy()
        self.current_character = name
        self.selected_spell = None
        self.character_frame, page = theme.book_page(self.root)

        header = tk.Frame(page, bg=theme.PAGE)
        header.pack(fill="x", padx=18, pady=(14, 2))
        header.grid_columnconfigure(1, weight=1)
        theme.GhostButton(header, text="‹  Назад", command=self._back_to_main).grid(
            row=0, column=0, sticky="w"
        )
        title_box = tk.Frame(header, bg=theme.PAGE)
        title_box.grid(row=0, column=1)
        tk.Label(
            title_box, text=name, font=theme.FONT_NAME,
            bg=theme.PAGE, fg=theme.ACCENT_DARK
        ).pack()
        tk.Label(
            title_box, text="заклинания персонажа", font=theme.FONT_TINY,
            bg=theme.PAGE, fg=theme.INK_SOFT
        ).pack()
        theme.BookButton(header, text="✦  Добавить заклинание", command=self._open_spell_search).grid(
            row=0, column=2, sticky="e"
        )

        theme.hline(page, padx=18, pady=(8, 4))

        filter_box = tk.Frame(page, bg=theme.PAGE)
        filter_box.pack(fill="x", padx=24)
        tk.Label(
            filter_box, text="ФИЛЬТР", font=theme.FONT_TINY,
            bg=theme.PAGE, fg=theme.INK_SOFT
        ).pack(anchor="w")
        chips = tk.Frame(filter_box, bg=theme.PAGE)
        chips.pack(fill="x", pady=(4, 0))

        self.section_vars = {}
        self.all_var.set(True)
        theme.ToggleChip(
            chips, text=ALL_FILTER, variable=self.all_var, command=self._on_all_changed
        ).grid(row=0, column=0, padx=4, pady=4, sticky="w")
        theme.GhostButton(
            chips, text="✕ Сбросить", command=self._reset_filters,
            font=theme.FONT_TINY, padx=10, pady=4,
        ).grid(row=0, column=1, padx=(8, 4), pady=4, sticky="w")

        for i, section in enumerate([CURSE_FILTER] + level_sections(), start=2):
            var = tk.BooleanVar(value=False)
            self.section_vars[section] = var
            chip = theme.ToggleChip(
                chips, text=section, variable=var,
                command=lambda s=section, v=var: self._on_section_changed(s, v),
            )
            chip.grid(row=i // 6, column=i % 6, padx=4, pady=4, sticky="w")

        content = tk.Frame(page, bg=theme.PAGE)
        content.pack(fill="both", expand=True, padx=24, pady=(8, 0))

        left = tk.Frame(content, bg=theme.PAGE)
        left.pack(side="left", fill="both", expand=True)
        self.listbox = tk.Listbox(
            left,
            font=theme.FONT_BODY,
            bg=theme.PAGE_LIGHT,
            fg=theme.INK,
            selectbackground=theme.SELECT_BG,
            selectforeground=theme.SELECT_FG,
            activestyle="none",
            bd=0,
            highlightthickness=1,
            highlightbackground=theme.GOLD_DARK,
            highlightcolor=theme.GOLD_DARK,
            width=30,
            selectmode="browse",
        )
        list_scroll = ttk.Scrollbar(
            left, orient="vertical", command=self.listbox.yview,
            style="Book.Vertical.TScrollbar"
        )
        self.listbox.configure(yscrollcommand=list_scroll.set)
        self.listbox.pack(side="left", fill="both", expand=True)
        list_scroll.pack(side="right", fill="y")
        self.listbox.bind("<<ListboxSelect>>", self._on_saved_spell_selected)
        self.listbox.bind("<Delete>", lambda event: self._delete_selected_spell())

        right = tk.Frame(content, bg=theme.PAGE)
        right.pack(side="right", fill="both", expand=True, padx=(14, 0))
        right_header = tk.Frame(right, bg=theme.PAGE)
        right_header.pack(fill="x", pady=(0, 4))
        tk.Label(
            right_header, text="ОПИСАНИЕ", font=theme.FONT_TINY,
            bg=theme.PAGE, fg=theme.INK_SOFT
        ).pack(side="left")
        theme.GhostButton(
            right_header, text="✕ Удалить заклинание", command=self._delete_selected_spell,
            fg=theme.ACCENT, font=theme.FONT_TINY, padx=10, pady=4,
        ).pack(side="right")
        self.description_view = self._make_description_panel(right)
        self.description_view.pack(fill="both", expand=True)
        self._desc_token = {"value": 0}
        self._set_message(self.description_view, DESCRIPTION_HINT)

        status = tk.Frame(page, bg=theme.PAGE)
        status.pack(fill="x", padx=24, pady=(8, 12))
        tk.Label(
            status, textvariable=self.status_var, font=theme.FONT_TINY,
            bg=theme.PAGE, fg=theme.INK_SOFT
        ).pack(side="left")
        theme.GhostButton(
            status, text="✕ Удалить персонажа", command=self._delete_character,
            fg=theme.ACCENT, font=theme.FONT_TINY, padx=10, pady=4,
        ).pack(side="right")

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

    def _refresh_spells(self):
        self.selected_spell = None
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
                self._insert_list_row("", None, theme.PAGE)
            index = self.listbox.size()
            self.listbox.insert(tk.END, f"✦  {section}")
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
                background = theme.PAGE_LIGHT if row_in_section % 2 == 0 else "#f7eedb"
                self._insert_list_row(spell.display_text, spell, background)
                row_in_section += 1

        if not visible:
            self.listbox.insert(tk.END, "Заклинаний нет. Нажмите «✦ Добавить заклинание».")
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
            return
        index = selection[0]
        if index >= len(self.list_spell_map):
            return
        spell = self.list_spell_map[index]
        if spell is not None:
            self.selected_spell = spell
            self._show_spell_description(spell, self.description_view, self._desc_token)

    def _select_saved_spell(self, spell):
        for index, candidate in enumerate(self.list_spell_map):
            if candidate is spell:
                self.listbox.selection_clear(0, tk.END)
                self.listbox.selection_set(index)
                self.listbox.see(index)
                self.selected_spell = spell
                self._show_spell_description(spell, self.description_view, self._desc_token)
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
        if not messagebox.askyesno("Удалить заклинание", question, parent=self.root):
            return
        self.manager.delete_spell(self.current_character, spell)
        self.selected_spell = None
        self._refresh_spells()
        self._set_message(self.description_view, DESCRIPTION_HINT)

    def _delete_character(self):
        name = self.current_character
        if not name:
            return
        question = (
            f"Удалить персонажа «{name}»?\n\n"
            "Все его заклинания тоже будут удалены."
        )
        if not messagebox.askyesno("Удалить персонажа", question, parent=self.root):
            return
        self.manager.delete_character(name)
        self.current_character = None
        self.selected_spell = None
        self._build_main_screen()

    # ---------- Добавление заклинания ----------

    def _open_spell_search(self):
        top = tk.Toplevel(self.root)
        top.title("Добавить заклинание")
        top.geometry("1000x640")
        top.configure(bg=theme.COVER)
        top.transient(self.root)
        top.bind("<Escape>", lambda event: top.destroy())

        cover, page = theme.book_page(top)

        head = tk.Frame(page, bg=theme.PAGE)
        head.pack(fill="x", padx=24, pady=(18, 2))
        tk.Label(
            head, text="Добавить заклинание", font=theme.FONT_HEADING,
            bg=theme.PAGE, fg=theme.ACCENT_DARK
        ).pack(side="left")
        theme.ornament(head, text="✦ ✦ ✦").pack(side="right")
        theme.hline(page, padx=24, pady=(6, 8))

        search_row = tk.Frame(page, bg=theme.PAGE)
        search_row.pack(fill="x", padx=24)
        tk.Label(
            search_row, text="НАЗВАНИЕ", font=theme.FONT_TINY,
            bg=theme.PAGE, fg=theme.INK_SOFT
        ).pack(anchor="w")
        query_var = tk.StringVar()
        entry = tk.Entry(
            search_row,
            width=50,
            font=theme.FONT_ENTRY,
            textvariable=query_var,
            bg="#fffaf0",
            fg=theme.INK,
            insertbackground=theme.INK,
            relief="flat",
            bd=0,
            highlightthickness=1,
            highlightbackground=theme.GOLD_DARK,
            highlightcolor=theme.ACCENT,
        )
        entry.pack(fill="x", pady=(4, 4), ipady=6)

        status = tk.StringVar(value="Загрузка заклинаний с dnd.su…")
        tk.Label(
            search_row, textvariable=status, font=theme.FONT_TINY,
            bg=theme.PAGE, fg=theme.INK_SOFT, anchor="w", wraplength=900
        ).pack(fill="x")

        content = tk.Frame(page, bg=theme.PAGE)
        content.pack(fill="both", expand=True, padx=24, pady=(8, 6))

        left = tk.Frame(content, bg=theme.PAGE)
        left.pack(side="left", fill="both", expand=True)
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
            highlightthickness=1,
            highlightbackground=theme.GOLD_DARK,
            highlightcolor=theme.GOLD_DARK,
            selectmode="browse",
        )
        list_scroll = ttk.Scrollbar(
            left, orient="vertical", command=listbox.yview,
            style="Book.Vertical.TScrollbar"
        )
        listbox.configure(yscrollcommand=list_scroll.set)
        listbox.pack(side="left", fill="both", expand=True)
        list_scroll.pack(side="right", fill="y")

        right = tk.Frame(content, bg=theme.PAGE)
        right.pack(side="right", fill="both", expand=True, padx=(14, 0))
        tk.Label(
            right, text="ОПИСАНИЕ", font=theme.FONT_TINY,
            bg=theme.PAGE, fg=theme.INK_SOFT
        ).pack(anchor="w", pady=(0, 4))
        desc_view = self._make_description_panel(right)
        desc_view.pack(fill="both", expand=True)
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
                background = theme.PAGE_LIGHT if position % 2 == 0 else "#f7eedb"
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
            self._set_message(desc_view, DESCRIPTION_HINT)
            if query.strip():
                found = search_spells(self.fetched_spells, query)
                fill_list(found)
                status.set(f"Найдено: {len(found)}" if found else "Ничего не найдено")
            else:
                found = sorted(self.fetched_spells, key=lambda s: s.name.lower())
                fill_list(found)
                status.set(
                    f"Загружено заклинаний: {len(self.fetched_spells)}. "
                    "Начните вводить название."
                )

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
            top.destroy()
            self._refresh_spells()
            self._select_saved_spell(spell)

        bottom = tk.Frame(page, bg=theme.PAGE)
        bottom.pack(fill="x", padx=24, pady=(0, 18))
        add_button = theme.BookButton(bottom, text="Добавить в книгу", command=do_add)
        add_button.pack(side="right")
        theme.GhostButton(bottom, text="Отмена", command=top.destroy).pack(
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

    def _open_character(self, name):
        self._build_character_screen(name)

    def _back_to_main(self):
        self.current_character = None
        self.selected_spell = None
        self._build_main_screen()
