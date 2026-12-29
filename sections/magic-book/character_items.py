"""Магические предметы в листе персонажа (Windows)."""

import queue
import threading
import tkinter as tk
from tkinter import ttk

import theme
from item_charges import (
    MAX_CHARGES, charges_limit, clamp_charges, parse_current_value,
    parse_max_value,
)
from multi_filter import MultiFilter
from text_search import matches_name, normalize_name, search_rank


class CharacterItemsMixin:
    def _reset_character_items_state(self):
        self.character_items_query = ""
        self.character_item_filter_selected = {
            "type": set(), "rarity": set(), "attunement": set(),
        }
        self.character_item_filters_collapsed = False

    def _character_item_meta(self, instance):
        record = self.manager.get_magic_item(instance.item_id) or {}
        types = [str(value) for value in record.get("types") or []]
        rarities = [str(value) for value in record.get("rarities") or []]
        attunements = [str(value) for value in record.get("attunements") or []]
        name = str(record.get("name") or "").strip()
        if not name or not types or not rarities or not attunements:
            try:
                from magic_items_api import get_cached_item
                catalog_item = get_cached_item(instance.item_id)
                if catalog_item is not None:
                    if not name:
                        name = catalog_item.name
                    if not types:
                        types = list(catalog_item.types)
                    if not rarities:
                        rarities = list(catalog_item.rarities)
                    if not attunements:
                        attunements = list(catalog_item.attunements)
            except Exception:
                pass
        rarity_variants = self.manager.character_item_rarity_variants(
            instance)
        selected_rarity = str(
            getattr(instance, "rarity", "") or "").strip()
        effective_rarities = (
            [selected_rarity] if selected_rarity else list(rarities))
        name = name or instance.item_id
        return {
            "name": name,
            "types": types,
            "rarities": effective_rarities,
            "attunements": attunements,
            "type_text": ", ".join(types),
            "rarity_text": ", ".join(effective_rarities),
            "rarity_variants": rarity_variants,
            "selected_rarity": selected_rarity,
            "requires_attunement": any(
                value.casefold().startswith("требуется")
                for value in attunements),
        }

    def _character_items_with_meta(self):
        return [(instance, self._character_item_meta(instance))
                for instance in self.character_items]

    def _build_character_items_screen(self, name):
        if self.main_frame is not None:
            self.main_frame.destroy()
            self.main_frame = None
        if self.character_frame is not None:
            self.character_frame.destroy()
        self.current_character = name
        self.selected_spell = None
        if getattr(self, "_character_items_name", None) != name:
            self._reset_character_items_state()
            self._character_items_name = name
        self.character_frame, page = theme.book_page(self.root)
        self._build_character_header(
            page, name, "магические предметы персонажа",
            "Добавить предмет", self._open_magic_item_picker,
            "Книга заклинаний", self._switch_to_character_spells,
        )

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

        self.character_items = self.manager.get_character_items(name)
        meta_rows = self._character_items_with_meta()

        search_card = tk.Frame(
            page, bg=theme.PAGE_ALT,
            highlightbackground=theme.GOLD_DARK, highlightthickness=1,
        )
        search_card.pack(fill="x", padx=28)
        search_box = tk.Frame(search_card, bg=theme.PAGE_ALT)
        search_box.pack(fill="x", padx=12, pady=(8, 7))
        theme.eyebrow(
            search_box, "Поиск по названию", bg=theme.PAGE_ALT,
            color=theme.INK_SOFT,
        ).pack(anchor="w", pady=(0, 3))

        search_row = tk.Frame(search_box, bg=theme.PAGE_ALT)
        search_row.pack(fill="x")
        field = tk.Frame(
            search_row, bg=theme.PAGE_LIGHT,
            highlightbackground=theme.GOLD_DARK, highlightthickness=1,
        )
        field.pack(side="left", fill="x", expand=True)
        tk.Label(
            field, image=theme.icon_photo(field, "search", 16, "soft"),
            bg=theme.PAGE_LIGHT,
        ).pack(side="left", padx=(8, 4))
        self.character_items_search_var = tk.StringVar(
            value=self.character_items_query)
        search = tk.Entry(
            field, textvariable=self.character_items_search_var,
            font=theme.FONT_SMALL, bg=theme.PAGE_LIGHT, fg=theme.INK,
            relief="flat", highlightthickness=0, insertbackground=theme.INK,
        )
        search.pack(side="left", fill="x", expand=True,
                    ipady=5, padx=(0, 8))
        self.character_items_search_var.trace_add(
            "write", self._on_character_items_search)
        theme.GhostButton(
            search_row, text="Обновить", icon="refresh",
            command=self._refresh_character_items_screen,
            font=theme.FONT_TINY, padx=9, pady=5,
        ).pack(side="right", padx=(8, 0))
        theme.GhostButton(
            search_row, text="Сбросить", icon="close",
            command=self._reset_character_item_filters,
            font=theme.FONT_TINY, padx=9, pady=5,
        ).pack(side="right", padx=(8, 0))
        filters_toggle = theme.GhostButton(
            search_row, text="Свернуть", icon="down",
            command=lambda: toggle_filters(),
            font=theme.FONT_TINY, padx=9, pady=5,
        )
        filters_toggle.pack(side="right", padx=(8, 0))

        filters_frame = tk.Frame(search_box, bg=theme.PAGE_ALT)
        filters_frame.pack(fill="x", pady=(7, 0))
        self.character_items_filters = {
            "type": MultiFilter(
                filters_frame, "Тип", self._apply_character_item_filters),
            "rarity": MultiFilter(
                filters_frame, "Редкость",
                self._apply_character_item_filters),
            "attunement": MultiFilter(
                filters_frame, "Настройка",
                self._apply_character_item_filters),
        }
        option_keys = (
            ("type", "types"), ("rarity", "rarities"),
            ("attunement", "attunements"),
        )
        for filter_key, meta_key in option_keys:
            values = []
            for _instance, meta in meta_rows:
                for value in meta[meta_key]:
                    if value and value not in values:
                        values.append(value)
            widget = self.character_items_filters[filter_key]
            widget.set_options([(value, value) for value in values])
            widget.set_selected(
                self.character_item_filter_selected.get(filter_key, set()))
            self.character_item_filter_selected[filter_key] = set(
                widget.selected)

        def toggle_filters():
            self.character_item_filters_collapsed = (
                not self.character_item_filters_collapsed)
            if self.character_item_filters_collapsed:
                filters_frame.pack_forget()
            else:
                filters_frame.pack(fill="x", pady=(7, 0))
            filters_toggle.configure(
                text="Показать"
                if self.character_item_filters_collapsed else "Свернуть")

        if self.character_item_filters_collapsed:
            filters_frame.pack_forget()
            filters_toggle.configure(text="Показать")

        list_frame = tk.Frame(page, bg=theme.PAGE)
        list_frame.pack(fill="both", expand=True, padx=28, pady=(6, 0))
        list_frame.rowconfigure(0, weight=1)
        list_frame.columnconfigure(0, weight=1)

        theme.configure_magic_items_tree(self.root, rowheight=40)

        self.character_items_tree = ttk.Treeview(
            list_frame,
            columns=("name", "type", "rarity", "attunement", "charges",
                     "delete"),
            show="headings", selectmode="browse",
            style="MagicItems.Treeview",
        )
        self.character_items_tree.heading("name", text="ПРЕДМЕТ", anchor="w")
        self.character_items_tree.heading("type", text="ТИП", anchor="w")
        self.character_items_tree.heading(
            "rarity", text="РЕДКОСТЬ", anchor="w")
        self.character_items_tree.heading(
            "attunement", text="НАСТРОЙКА", anchor="center")
        self.character_items_tree.heading(
            "charges", text="ЗАРЯДЫ", anchor="center")
        self.character_items_tree.heading("delete", text="", anchor="center")
        self.character_items_tree.column(
            "name", width=380, minwidth=220, anchor="w", stretch=True)
        self.character_items_tree.column(
            "type", width=theme.scaled(self.root, 190),
            minwidth=theme.scaled(self.root, 120), anchor="w", stretch=True)
        self.character_items_tree.column(
            "rarity", width=theme.scaled(self.root, 150),
            minwidth=theme.scaled(self.root, 100), anchor="w", stretch=True)
        self.character_items_tree.column(
            "attunement", width=theme.scaled(self.root, 140),
            minwidth=theme.scaled(self.root, 110),
            anchor="center", stretch=False)
        self.character_items_tree.column(
            "charges", width=theme.scaled(self.root, 72),
            minwidth=theme.scaled(self.root, 64),
            anchor="center", stretch=False)
        self.character_items_tree.column(
            "delete", width=theme.scaled(self.root, 42),
            minwidth=theme.scaled(self.root, 42),
            anchor="center", stretch=False)
        self.character_items_tree.tag_configure(
            "even", background=theme.PAGE_LIGHT)
        self.character_items_tree.tag_configure(
            "odd", background=theme.PAGE_ALT)
        self.character_items_tree.grid(row=0, column=0, sticky="nsew")
        scroll = ttk.Scrollbar(
            list_frame, orient="vertical",
            command=self.character_items_tree.yview,
            style="Book.Vertical.TScrollbar",
        )
        scroll.grid(row=0, column=1, sticky="ns")

        def tree_scroll(first, last):
            scroll.set(first, last)
            self._position_charge_buttons()

        self.character_items_tree.configure(yscrollcommand=tree_scroll)
        self.character_items_tree.bind(
            "<ButtonRelease-1>", self._on_character_item_tree_click)
        self.character_items_tree.bind(
            "<Return>", self._open_selected_character_item)
        self.character_items_tree.bind(
            "<Configure>", lambda event: self._position_charge_buttons(),
            add="+")

        self.character_items_message = tk.Label(
            list_frame, text="", font=theme.FONT_SUBTITLE,
            bg=theme.PAGE, fg=theme.INK_SOFT, justify="center",
        )
        self.character_items_message_icon = tk.Label(list_frame, bg=theme.PAGE)
        self.character_rows = {}
        self.character_charge_buttons = {}
        self._refresh_character_items_tree()
        self._ensure_character_item_details()

    def _set_character_items_message(self, text):
        self.character_items_message.configure(text=text)
        lowered = str(text or "").lower()
        error = any(word in lowered for word in (
            "не удалось", "ничего не найдено", "ошиб"))
        name = "cloud_off" if error else "diamond"
        photo = theme.icon_photo(
            self.character_items_message, name, 34,
            "danger" if error else "gold_dark")
        if photo is not None:
            self.character_items_message_icon.configure(image=photo)
            self.character_items_message_icon.place(
                relx=0.5, rely=0.38, anchor="center")
        self.character_items_message.place(
            relx=0.5, rely=0.50, anchor="center")
        self.character_items_message.lift()
        self.character_items_message_icon.lift()

    def _hide_character_items_message(self):
        self.character_items_message.place_forget()
        self.character_items_message_icon.place_forget()

    def _refresh_character_items_tree(self):
        tree = getattr(self, "character_items_tree", None)
        if tree is None:
            return
        for button in getattr(
                self, "character_charge_buttons", {}).values():
            try:
                button.destroy()
            except Exception:
                pass
        self.character_charge_buttons = {}
        for combo in getattr(
                self, "character_rarity_combos", {}).values():
            try:
                combo.destroy()
            except Exception:
                pass
        self.character_rarity_combos = {}
        tree.delete(*tree.get_children())
        self.character_rows = {}
        if not self.character_items:
            self._set_character_items_message(
                "У персонажа пока нет магических предметов.\n\n"
                "Нажмите «Добавить предмет», чтобы выдать первый.")
            return
        types = self.character_item_filter_selected.get("type", set())
        rarities = self.character_item_filter_selected.get("rarity", set())
        attunements = self.character_item_filter_selected.get(
            "attunement", set())
        query = self.character_items_query
        visible = []
        for instance, meta in self._character_items_with_meta():
            if types and not any(value in meta["types"] for value in types):
                continue
            if rarities and not any(
                    value in meta["rarities"] for value in rarities):
                continue
            if attunements and not any(
                    value in meta["attunements"] for value in attunements):
                continue
            if not matches_name(meta["name"], query):
                continue
            visible.append((instance, meta))
        visible.sort(key=lambda pair: (
            search_rank(pair[1]["name"], query),
            normalize_name(pair[1]["name"]),
            pair[0].number,
            pair[0].id,
        ))
        if not visible:
            self._set_character_items_message("Ничего не найдено")
            return
        self._hide_character_items_message()
        has_charges = False
        for index, (instance, meta) in enumerate(visible):
            row_id = instance.id
            self.character_rows[row_id] = (instance, meta)
            display = self.manager.character_item_display_name(
                self.current_character, instance)
            charge_text = self.manager.character_item_charges_text(instance)
            tree.insert(
                "", "end", iid=row_id,
                values=(display, meta["type_text"], meta["rarity_text"],
                        "Требуется" if meta["requires_attunement"] else "—",
                        charge_text, "✕"),
                tags=("even" if index % 2 == 0 else "odd",),
            )
            if instance.charges_enabled:
                has_charges = True
                button = theme.GhostButton(
                    tree, text=charge_text,
                    command=lambda iid=row_id:
                        self._open_character_item_charges_dialog(iid),
                    font=theme.FONT_TINY, padx=2, pady=0, takefocus=0,
                )
                button.configure(
                    bg=theme.PAGE_ALT, fg=theme.ACCENT,
                    activebackground=theme.PAGE_DEEP,
                    activeforeground=theme.ACCENT,
                    highlightbackground=theme.GOLD_DARK,
                    highlightcolor=theme.GOLD, cursor="hand2",
                )
                self.character_charge_buttons[row_id] = button
            variants = list(meta.get("rarity_variants") or [])
            if variants:
                combo = ttk.Combobox(
                    tree, values=variants, state="readonly",
                    style="Book.TCombobox", font=theme.FONT_TINY,
                    takefocus=0, height=min(10, len(variants)),
                )
                current = str(getattr(instance, "rarity", "") or "").strip()
                combo.set(current if current in variants else "Выберите…")
                combo.bind(
                    "<<ComboboxSelected>>",
                    lambda event, iid=row_id, widget=combo,
                           options=tuple(variants):
                        self._on_character_item_rarity_selected(
                            iid, widget, options),
                )
                self.character_rarity_combos[row_id] = combo
        if has_charges or getattr(self, "character_rarity_combos", {}):
            try:
                self.root.after_idle(self._position_charge_buttons)
            except Exception:
                pass

    def _position_charge_buttons(self):
        tree = getattr(self, "character_items_tree", None)
        if tree is None:
            return
        try:
            if not tree.winfo_exists():
                return
        except Exception:
            return
        buttons = getattr(self, "character_charge_buttons", {}) or {}
        for row_id, button in list(buttons.items()):
            try:
                if not button.winfo_exists():
                    continue
                bbox = tree.bbox(row_id, "charges")
            except Exception:
                bbox = None
            if not bbox or len(bbox) != 4 or not bbox[2] or not bbox[3]:
                try:
                    button.place_forget()
                except Exception:
                    pass
                continue
            x, y, width, height = bbox
            size = max(20, min(width - 4, height - 4))
            bx = x + max(0, (width - size) // 2)
            by = y + max(0, (height - size) // 2)
            try:
                button.place(x=bx, y=by, width=size, height=size)
                button.lift()
            except Exception:
                pass
        combos = getattr(self, "character_rarity_combos", {}) or {}
        for row_id, combo in list(combos.items()):
            try:
                if not combo.winfo_exists():
                    continue
                bbox = tree.bbox(row_id, "rarity")
            except Exception:
                bbox = None
            if not bbox or len(bbox) != 4 or not bbox[2] or not bbox[3]:
                try:
                    combo.place_forget()
                except Exception:
                    pass
                continue
            x, y, width, height = bbox
            try:
                combo.place(
                    x=x + 2, y=y + 2,
                    width=max(64, width - 4),
                    height=max(22, height - 4),
                )
                combo.lift()
            except Exception:
                pass

    def _on_character_item_rarity_selected(self, row_id, combo, variants):
        entry = getattr(self, "character_rows", {}).get(row_id)
        if entry is None:
            return
        value = combo.get()
        if value not in variants:
            return
        instance = entry[0]
        updated = self.manager.set_character_item_rarity(
            self.current_character, instance.id, value)
        if updated is None:
            return
        name = self.current_character
        try:
            self.root.after_idle(
                lambda n=name: self._build_character_items_screen(n)
                if self.current_character == n
                and getattr(self, "character_view", "") == "items"
                else None)
        except Exception:
            pass

    def _on_character_items_search(self, *args):
        self.character_items_query = (
            self.character_items_search_var.get().strip())
        self._refresh_character_items_tree()

    def _apply_character_item_filters(self):
        for key, widget in self.character_items_filters.items():
            self.character_item_filter_selected[key] = set(widget.selected)
        self._refresh_character_items_tree()

    def _reset_character_item_filters(self):
        for key, widget in self.character_items_filters.items():
            widget.clear(notify=False)
            self.character_item_filter_selected[key] = set()
        self.character_items_query = ""
        self.character_items_search_var.set("")
        self._refresh_character_items_tree()

    def _refresh_character_items_screen(self):
        if self.current_character:
            self._build_character_screen(self.current_character)

    def _ensure_character_item_details(self):
        """Догружает описания предметов, чтобы парсер нашёл заряды."""
        loading = getattr(self, "_character_item_details_loading", None)
        if loading is None:
            loading = set()
            self._character_item_details_loading = loading
        attempted = getattr(self, "_character_item_details_attempted", None)
        if attempted is None:
            attempted = set()
            self._character_item_details_attempted = attempted
        missing = []
        for instance in getattr(self, "character_items", []) or []:
            key = instance.item_id
            if not key or key in loading or key in attempted:
                continue
            record = self.manager.get_magic_item(key) or {}
            if record.get("blocks"):
                continue
            if key not in missing:
                missing.append(key)
        if not missing:
            return
        for key in missing:
            loading.add(key)
        result_queue = queue.Queue()

        def worker():
            found = []
            for key in missing:
                try:
                    from magic_items_api import get_item_details
                    ok, details = get_item_details(key)
                except Exception:
                    ok, details = False, None
                if ok and details and details.get("blocks"):
                    found.append((key, details))
            result_queue.put(found)

        threading.Thread(target=worker, daemon=True).start()

        def poll():
            try:
                found = result_queue.get_nowait()
            except queue.Empty:
                try:
                    if self.root.winfo_exists():
                        self.root.after(200, poll)
                except Exception:
                    pass
                return
            for key in missing:
                loading.discard(key)
                attempted.add(key)
            changed = False
            for key, details in found:
                record = self.manager.get_magic_item(key) or {}
                self.manager.cache_magic_item(
                    key,
                    name="" if str(record.get("name") or "").strip()
                    else details.get("name") or "",
                    link=details.get("link") or record.get("link") or "",
                    types=record.get("types") or None,
                    rarities=record.get("rarities") or None,
                    attunements=record.get("attunements") or None,
                    blocks=details.get("blocks"),
                )
                changed = True
            if changed:
                self.manager.save()
                if (getattr(self, "character_view", "") == "items"
                        and self.current_character):
                    self._refresh_character_items_tree()
                for window in getattr(
                        self, "_magic_item_windows", {}).values():
                    try:
                        window.refresh_charges_state()
                    except Exception:
                        pass

        try:
            self.root.after(150, poll)
        except Exception:
            pass

    def _open_character_item_charges_dialog(self, instance_id):
        instance = self.manager.get_character_item(
            self.current_character, instance_id)
        if instance is None or not instance.charges_enabled:
            return
        existing = getattr(self, "_charges_dialog", None)
        if existing is not None:
            try:
                if existing.winfo_exists():
                    existing.deiconify()
                    existing.lift()
                    existing.focus_force()
                    return
            except Exception:
                pass
            self._charges_dialog = None
        display = self.manager.character_item_display_name(
            self.current_character, instance)
        max_charges = (min(MAX_CHARGES, int(instance.charges_max or 0))
                       if int(instance.charges_max or 0) > 0 else 0)
        state = {
            "value": clamp_charges(instance.charges_current, max_charges),
            "max": max_charges,
            "closed": False,
        }

        def validate_number_candidate(candidate):
            if candidate == "":
                return True
            return (len(candidate) <= 2 and candidate.isascii()
                    and candidate.isdigit())

        def reset_entry_style(widget):
            try:
                widget.configure(
                    highlightbackground=theme.GOLD_DARK,
                    highlightcolor=theme.GOLD)
            except Exception:
                pass

        def mark_entry_error(widget, label, text):
            label.configure(text=text)
            try:
                widget.configure(
                    highlightbackground=theme.DANGER,
                    highlightcolor=theme.DANGER)
            except Exception:
                pass

        top = tk.Toplevel(self.root)
        theme.prepare_window(top)
        top.title("Заряды предмета")
        top.configure(bg=theme.COVER_DARK)
        top.transient(self.root)
        top.resizable(False, False)
        cover, page = theme.book_page(top)
        head = tk.Frame(page, bg=theme.PAGE)
        head.pack(fill="x", padx=24, pady=(16, 2))
        head.grid_columnconfigure(0, weight=1)
        head_text = tk.Frame(head, bg=theme.PAGE)
        head_text.grid(row=0, column=0, sticky="w")
        theme.eyebrow(
            head_text, "Магические предметы", bg=theme.PAGE,
            color=theme.INK_SOFT,
        ).pack(anchor="w")
        tk.Label(
            head_text, text=display, font=theme.FONT_HEADING,
            bg=theme.PAGE, fg=theme.ACCENT_DARK, anchor="w",
        ).pack(anchor="w")
        theme.hline(page, padx=24, pady=(6, 8))

        vcmd = top.register(validate_number_candidate)
        max_row = tk.Frame(page, bg=theme.PAGE)
        max_row.pack(fill="x", padx=24)
        max_info_var = tk.StringVar(
            value=("Максимум зарядов: {}".format(state["max"])
                   if state["max"] > 0
                   else "Максимум зарядов не указан"))
        tk.Label(
            max_row, textvariable=max_info_var, font=theme.FONT_SMALL,
            bg=theme.PAGE, fg=theme.INK, anchor="w",
        ).pack(side="left", fill="x", expand=True)
        max_var = tk.StringVar(
            value=str(state["max"]) if state["max"] > 0 else "")
        max_entry = tk.Entry(
            max_row, textvariable=max_var, validate="key",
            validatecommand=(vcmd, "%P"), width=5, justify="center",
            font=theme.FONT_BODY, bg=theme.PAGE_LIGHT, fg=theme.INK,
            relief="flat", highlightthickness=1,
            highlightbackground=theme.GOLD_DARK, highlightcolor=theme.GOLD,
            insertbackground=theme.INK,
        )
        max_entry.pack(side="right", ipady=4)
        tk.Label(
            page, text="Пусто или 0 — максимум не указан",
            font=theme.FONT_TINY, bg=theme.PAGE, fg=theme.INK_SOFT,
            anchor="w",
        ).pack(fill="x", padx=24, pady=(2, 0))
        max_error = tk.Label(
            page, text="", font=theme.FONT_TINY,
            bg=theme.PAGE, fg=theme.DANGER,
        )
        max_error.pack(anchor="w", padx=24)

        theme.eyebrow(
            page, "Текущее количество зарядов", bg=theme.PAGE,
            color=theme.INK_SOFT,
        ).pack(anchor="w", padx=24, pady=(6, 0))
        controls = tk.Frame(page, bg=theme.PAGE)
        controls.pack(fill="x", padx=24, pady=(5, 2))
        entry_var = tk.StringVar(value=str(state["value"]))
        error = tk.Label(
            page, text="", font=theme.FONT_TINY,
            bg=theme.PAGE, fg=theme.DANGER,
        )
        error.pack(anchor="w", padx=24)

        entry = tk.Entry(
            controls, textvariable=entry_var, validate="key",
            validatecommand=(vcmd, "%P"), width=5, justify="center",
            font=theme.FONT_BODY, bg=theme.PAGE_LIGHT, fg=theme.INK,
            relief="flat", highlightthickness=1,
            highlightbackground=theme.GOLD_DARK, highlightcolor=theme.GOLD,
            insertbackground=theme.INK,
        )
        entry.pack(side="left", padx=8, ipady=6)

        def on_max_change(*args):
            parsed = parse_max_value(max_var.get())
            if parsed is None:
                mark_entry_error(
                    max_entry, max_error,
                    "Максимум: целое число от 1 до 99 или пусто.")
                return
            state["max"] = parsed
            max_error.configure(text="")
            reset_entry_style(max_entry)
            max_info_var.set(
                "Максимум зарядов: {}".format(parsed)
                if parsed > 0 else "Максимум зарядов не указан")
            limit = charges_limit(parsed)
            if state["value"] > limit:
                state["value"] = limit
                entry_var.set(str(limit))
            elif entry_var.get().strip():
                if parse_current_value(entry_var.get(), parsed) is None:
                    error.configure(
                        text="Не более {} зарядов.".format(limit))
                    try:
                        entry.configure(
                            highlightbackground=theme.DANGER,
                            highlightcolor=theme.DANGER)
                    except Exception:
                        pass

        def on_entry_change(*args):
            raw = entry_var.get().strip()
            limit = charges_limit(state["max"])
            if not raw or not raw.isascii() or not raw.isdigit():
                mark_entry_error(
                    entry, error,
                    "Введите целое число от 0 до {}.".format(limit))
                return
            number = parse_current_value(raw, state["max"])
            if number is None:
                mark_entry_error(
                    entry, error, "Не более {} зарядов.".format(limit))
                return
            state["value"] = number
            error.configure(text="")
            reset_entry_style(entry)

        def step(delta):
            limit = charges_limit(state["max"])
            candidate = parse_current_value(
                entry_var.get(), state["max"])
            base = candidate if candidate is not None else state["value"]
            new_value = max(0, min(limit, base + delta))
            state["value"] = new_value
            entry_var.set(str(new_value))
            error.configure(text="")
            reset_entry_style(entry)

        def close_dialog():
            if state["closed"]:
                return
            state["closed"] = True
            parsed_max = parse_max_value(max_var.get())
            if parsed_max is None:
                parsed_max = state["max"]
            limit = charges_limit(parsed_max)
            value = parse_current_value(entry_var.get(), parsed_max)
            if value is None:
                value = min(state["value"], limit)
            if parsed_max != max_charges:
                self.manager.set_character_item_charges_max(
                    self.current_character, instance_id, parsed_max)
            self.manager.set_character_item_charges_current(
                self.current_character, instance_id, value)
            try:
                top.grab_release()
            except Exception:
                pass
            theme.close_window(top)
            if getattr(self, "_charges_dialog", None) is top:
                self._charges_dialog = None
            if self.character_view == "items":
                self._refresh_character_items_tree()

        theme.IconButton(
            head, icon="close", tooltip="Закрыть", label="✕",
            command=close_dialog, size=16, bg=theme.PAGE,
            activebackground=theme.PAGE_DEEP,
            highlightbackground=theme.PAGE, fg=theme.ACCENT,
        ).grid(row=0, column=1, sticky="e")

        max_var.trace_add("write", on_max_change)
        entry_var.trace_add("write", on_entry_change)
        entry.focus_set()
        entry.select_range(0, "end")

        theme.GhostButton(
            controls, text="−", command=lambda: step(-1),
            font=theme.FONT_HEADING, padx=12, pady=4,
        ).pack(side="left")
        theme.GhostButton(
            controls, text="+", command=lambda: step(1),
            font=theme.FONT_HEADING, padx=12, pady=4,
        ).pack(side="left")
        entry.bind("<Return>", lambda event: close_dialog())
        top.protocol("WM_DELETE_WINDOW", close_dialog)
        top.bind("<Escape>", lambda event: close_dialog())
        buttons = tk.Frame(page, bg=theme.PAGE)
        buttons.pack(fill="x", padx=24, pady=(8, 16))
        theme.BookButton(
            buttons, text="Закрыть", icon="check", command=close_dialog,
            font=theme.FONT_BUTTON, padx=12, pady=7,
        ).pack(fill="x")
        top.update_idletasks()
        width = theme.scaled(top, 420)
        height = max(theme.scaled(top, 380), top.winfo_reqheight())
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
        self._charges_dialog = top

    def _toggle_character_item_charges(self, instance_id,
                                       character_name=None):
        name = character_name or self.current_character
        instance = self.manager.get_character_item(name, instance_id)
        if instance is None:
            return None
        updated = self.manager.set_character_item_charges_enabled(
            name, instance_id, not bool(instance.charges_enabled))
        if updated is None:
            return None
        if name == self.current_character and self.character_view == "items":
            self._refresh_character_items_tree()
        return bool(updated.charges_enabled)

    def _character_item_charges_enabled(self, instance_id,
                                        character_name=None):
        name = character_name or self.current_character
        instance = self.manager.get_character_item(name, instance_id)
        return bool(instance and instance.charges_enabled)

    def _on_character_item_tree_click(self, event):
        tree = self.character_items_tree
        row = tree.identify_row(event.y)
        if not row:
            return
        column = tree.identify_column(event.x)
        if column == "#6":
            self._confirm_delete_character_item(row)
            return
        if column == "#5":
            entry = self.character_rows.get(row)
            if entry is not None and entry[0].charges_enabled:
                self._open_character_item_charges_dialog(row)
            return
        tree.selection_set(row)
        self._open_selected_item_row(row)

    def _open_selected_character_item(self, event=None):
        selection = self.character_items_tree.selection()
        if selection:
            self._open_selected_item_row(selection[0])

    def _open_selected_item_row(self, row_id):
        entry = self.character_rows.get(row_id)
        if entry is None:
            return
        instance, _meta = entry
        self._open_character_item(instance)

    def _open_magic_item_picker(self):
        handler = getattr(self, "magic_items_picker", None)
        if callable(handler) and self.current_character:
            handler(self.current_character)

    def _confirm_delete_character_item(self, instance_id):
        question = "Удалить этот магический предмет у персонажа?"
        if not theme.confirm(
                self.root, "Удалить магический предмет", question,
                "Удалить"):
            return
        if self.manager.delete_character_item(
                self.current_character, instance_id):
            self._build_character_screen(self.current_character)

    def _open_character_item(self, instance):
        if instance is None:
            return
        self._open_character_item_card(instance.item_id, instance=instance)

    def _open_character_item_card(self, identifier, instance=None):
        from types import SimpleNamespace

        from description import item_id as normalize_item_id
        from magic_items_api import (
            get_cached_item, get_cached_item_details, get_item_details,
        )
        from magic_item_window import MagicItemWindow

        key = normalize_item_id(identifier)
        if not key:
            return
        character_name = self.current_character
        window_key = ("{}:{}".format(key, instance.id)
                      if instance is not None else key)
        windows = getattr(self, "_magic_item_windows", None)
        if windows is None:
            windows = {}
            self._magic_item_windows = windows
        existing = windows.get(window_key)
        if existing is not None:
            try:
                if existing.winfo_exists():
                    existing.deiconify()
                    existing.lift()
                    existing.focus_force()
                    try:
                        existing.refresh_charges_state()
                    except Exception:
                        pass
                    return
            except Exception:
                pass
            windows.pop(window_key, None)

        record = self.manager.get_magic_item(key) or {}
        catalog_item = get_cached_item(key)
        cached_details = get_cached_item_details(key) or {}
        blocks = list(record.get("blocks")
                      or cached_details.get("blocks") or [])
        name = (str(record.get("name") or "").strip()
                or getattr(catalog_item, "name", "")
                or str(identifier or "Магический предмет"))
        item_info = catalog_item
        if item_info is None and record:
            item_info = SimpleNamespace(
                name=name,
                type_text=", ".join(record.get("types") or []),
                rarity_text=", ".join(record.get("rarities") or []),
                attunement_text=", ".join(record.get("attunements") or []),
            )
        if (instance is not None and item_info is not None
                and str(getattr(instance, "rarity", "") or "").strip()):
            item_info = SimpleNamespace(
                name=name,
                type_text=getattr(item_info, "type_text", "") or "",
                rarity_text=str(instance.rarity).strip(),
                attunement_text=getattr(
                    item_info, "attunement_text", "") or "",
            )
        instance_id = instance.id if instance is not None else None
        window = MagicItemWindow(
            self.root, key, name=name, item=item_info, blocks=blocks or None,
            fetch=get_item_details,
            on_loaded=lambda title, link, loaded_blocks, iid=key:
                self._cache_character_item_details(
                    iid, title, link, loaded_blocks),
            on_creature=self._open_creature,
            on_bestiary=self._open_bestiary_link,
            on_item=lambda path, text="": self._open_character_item_card(path),
            charges_enabled=bool(
                instance.charges_enabled) if instance is not None else False,
            on_toggle_charges=(
                (lambda iid=instance_id, cname=character_name:
                    self._toggle_character_item_charges(iid, cname))
                if instance_id is not None else None),
            charges_lookup=(
                (lambda iid=instance_id, cname=character_name:
                    self._character_item_charges_enabled(iid, cname))
                if instance_id is not None else None),
            on_close=lambda item_id, wk=window_key: windows.pop(wk, None),
        )
        windows[window_key] = window

    def _cache_character_item_details(self, item_key, name, link, blocks):
        record = self.manager.get_magic_item(item_key) or {}
        self.manager.cache_magic_item(
            item_key,
            name="" if str(record.get("name") or "").strip() else name,
            link=link,
            types=record.get("types") or None,
            rarities=record.get("rarities") or None,
            attunements=record.get("attunements") or None,
            blocks=blocks,
        )
        self.manager.save()
        if getattr(self, "character_view", "") == "items":
            self._refresh_character_items_tree()
        for window in getattr(self, "_magic_item_windows", {}).values():
            try:
                window.refresh_charges_state()
            except Exception:
                pass
