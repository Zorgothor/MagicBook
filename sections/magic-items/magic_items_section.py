"""Раздел «Магические предметы»: каталог dnd.su с поиском и фильтрами."""

import queue
import threading
import tkinter as tk
from tkinter import ttk

import magic_items_api
import theme
from description import item_path
from magic_item_window import MagicItemWindow
from multi_filter import MultiFilter
from text_search import matches_name, normalize_name, search_rank

TITLE = "Магические предметы"
LOADING_TEXT = "Загрузка магических предметов с dnd.su…"
ONLINE_TEXT = "● Онлайн"
ERROR_TEXT = magic_items_api.CONNECTION_ERROR_TEXT


class MagicItemsSection:
    def __init__(self, parent):
        self.parent = parent
        self.root = parent.winfo_toplevel()
        self.data = None
        self.filtered = []
        self.loading = False
        self._row_map = {}
        self._detail_windows = {}
        self.status_var = tk.StringVar(value="Проверка связи…")
        self.count_var = tk.StringVar(value="")
        self.search_var = tk.StringVar(value="")
        self.search_query = ""
        self.creature_link_handler = None
        self.bestiary_link_handler = None
        self.assign_handler = None
        self.recipient_resolver = None
        self.details_loaded_handler = None
        self.assign_character = None
        self.assign_return_handler = None
        self.assign_var = tk.StringVar(value="")
        self._assigning = False
        self.filters = {}
        self.filters_collapsed = False
        self._build(parent)
        self._load(False)

    # ---------- Интерфейс ----------

    def _build(self, parent):
        cover, page = theme.book_page(parent)
        self.cover = cover

        head = tk.Frame(page, bg=theme.PAGE)
        head.pack(fill="x", padx=28, pady=(16, 0))
        head.grid_columnconfigure(0, weight=1)
        head_text = tk.Frame(head, bg=theme.PAGE)
        head_text.grid(row=0, column=0, sticky="w")
        theme.eyebrow(
            head_text, "Магические предметы — D&D 5E", bg=theme.PAGE,
            color=theme.INK_SOFT,
        ).pack(anchor="w")
        tk.Label(
            head_text, text=TITLE, font=theme.FONT_NAME,
            bg=theme.PAGE, fg=theme.ACCENT_DARK, anchor="w",
        ).pack(anchor="w")
        count = tk.Label(
            head, textvariable=self.count_var, font=theme.FONT_TINY,
            bg=theme.PAGE_DEEP, fg=theme.ACCENT_DARK,
            padx=10, pady=4,
        )
        count.grid(row=0, column=1, sticky="e", pady=(8, 0))
        theme.hline(page, padx=28, pady=(8, 6))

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
        search = tk.Entry(
            field, textvariable=self.search_var, font=theme.FONT_SMALL,
            bg=theme.PAGE_LIGHT, fg=theme.INK, relief="flat",
            highlightthickness=0, insertbackground=theme.INK,
        )
        search.pack(side="left", fill="x", expand=True,
                    ipady=5, padx=(0, 8))
        self.search_var.trace_add("write", self._on_search)
        theme.GhostButton(
            search_row, text="Обновить", icon="refresh",
            command=lambda: self._load(True),
            font=theme.FONT_TINY, padx=9, pady=5,
        ).pack(side="right", padx=(8, 0))
        theme.GhostButton(
            search_row, text="Сбросить", icon="close",
            command=self._reset_filters,
            font=theme.FONT_TINY, padx=9, pady=5,
        ).pack(side="right", padx=(8, 0))
        filters_toggle = theme.GhostButton(
            search_row, text="Свернуть", icon="down",
            command=lambda: toggle_filters(),
            font=theme.FONT_TINY, padx=9, pady=5,
        )
        filters_toggle.pack(side="right", padx=(8, 0))

        filters = tk.Frame(search_box, bg=theme.PAGE_ALT)
        filters.pack(fill="x", pady=(7, 0))
        self.filters = {
            "type": MultiFilter(filters, "Тип", self._apply_filters),
            "rarity": MultiFilter(filters, "Редкость", self._apply_filters),
            "attunement": MultiFilter(
                filters, "Настройка", self._apply_filters),
        }

        def toggle_filters():
            self.filters_collapsed = not self.filters_collapsed
            if self.filters_collapsed:
                filters.pack_forget()
            else:
                filters.pack(fill="x", pady=(7, 0))
            filters_toggle.configure(text="Показать"
                    if self.filters_collapsed else "Свернуть")

        if self.filters_collapsed:
            filters.pack_forget()
            filters_toggle.configure(text="Показать")

        self.assign_bar = tk.Frame(page, bg=theme.ACCENT)
        tk.Label(
            self.assign_bar, textvariable=self.assign_var,
            font=theme.FONT_SMALL, bg=theme.ACCENT, fg=theme.SELECT_FG,
            anchor="w",
        ).pack(side="left", padx=(10, 6), pady=5)
        theme.GhostButton(
            self.assign_bar, text="Вернуться к предметам персонажа",
            icon="back", command=self._return_to_character_items,
            font=theme.FONT_TINY, padx=8, pady=3,
        ).pack(side="right", padx=(6, 8), pady=4)

        list_frame = tk.Frame(page, bg=theme.PAGE)
        self._list_frame = list_frame
        list_frame.pack(fill="both", expand=True, padx=28, pady=(6, 0))
        list_frame.rowconfigure(0, weight=1)
        list_frame.columnconfigure(0, weight=1)

        theme.configure_magic_items_tree(self.root, rowheight=32)

        self.tree = ttk.Treeview(
            list_frame,
            columns=("name", "type", "rarity", "attunement", "add"),
            show="headings", selectmode="browse",
            style="MagicItems.Treeview",
        )
        self.tree.heading("name", text="ПРЕДМЕТ", anchor="w")
        self.tree.heading("type", text="ТИП", anchor="w")
        self.tree.heading("rarity", text="РЕДКОСТЬ", anchor="w")
        self.tree.heading("attunement", text="НАСТРОЙКА", anchor="center")
        self.tree.heading("add", text="+", anchor="center")
        self.tree.column("name", width=380, minwidth=220, anchor="w",
                         stretch=True)
        self.tree.column("type", width=theme.scaled(self.root, 190),
                         minwidth=theme.scaled(self.root, 120),
                         anchor="w", stretch=True)
        self.tree.column("rarity", width=theme.scaled(self.root, 150),
                         minwidth=theme.scaled(self.root, 100),
                         anchor="w", stretch=True)
        self.tree.column("attunement", width=theme.scaled(self.root, 140),
                         minwidth=theme.scaled(self.root, 110),
                         anchor="center", stretch=False)
        self.tree.column("add", width=theme.scaled(self.root, 42),
                         minwidth=theme.scaled(self.root, 42),
                         anchor="center", stretch=False)
        self.tree.tag_configure("even", background=theme.PAGE_LIGHT)
        self.tree.tag_configure("odd", background=theme.PAGE_ALT)
        self.tree.grid(row=0, column=0, sticky="nsew")
        scroll = ttk.Scrollbar(
            list_frame, orient="vertical", command=self.tree.yview,
            style="Book.Vertical.TScrollbar",
        )
        scroll.grid(row=0, column=1, sticky="ns")
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.bind("<ButtonRelease-1>", self._on_tree_click)
        self.tree.bind("<Return>", self._open_selected)

        self.message = tk.Label(
            list_frame, text="", font=theme.FONT_SUBTITLE,
            bg=theme.PAGE, fg=theme.INK_SOFT, justify="center",
        )
        self.message_icon = tk.Label(list_frame, bg=theme.PAGE)

        self.status_label = tk.Label(
            page, textvariable=self.status_var, font=theme.FONT_TINY,
            bg=theme.PAGE, fg=theme.INK_SOFT,
        )
        self.status_label.pack(side="bottom", anchor="w", padx=28, pady=(4, 12))
        tk.Label(
            page, text="Щёлкните, чтобы открыть предмет",
            font=theme.FONT_TINY, bg=theme.PAGE, fg=theme.INK_SOFT,
        ).pack(side="bottom", anchor="e", padx=28, pady=(4, 12))
        self.status_var.trace_add("write", self._sync_status_color)

    def _sync_status_color(self, *args):
        try:
            self.status_label.configure(
                fg=theme.ACCENT if self.status_var.get() == ERROR_TEXT
                else theme.INK_SOFT
            )
        except Exception:
            pass

    # ---------- Загрузка ----------

    def _load(self, force):
        if self.loading:
            return
        self.loading = True
        self.status_var.set(LOADING_TEXT)
        if self.data is None:
            self._set_message("Загрузка магических предметов с dnd.su…")
        else:
            self._hide_message()
        result_queue = queue.Queue()

        def worker():
            try:
                ok, data = magic_items_api.get_catalog(force=force)
            except Exception:
                ok, data = False, None
            result_queue.put((ok, data))

        threading.Thread(target=worker, daemon=True).start()
        self._poll(result_queue)

    def _poll(self, result_queue):
        try:
            ok, data = result_queue.get_nowait()
        except queue.Empty:
            try:
                self.root.after(200, lambda: self._poll(result_queue))
            except Exception:
                pass
            return
        self.loading = False
        if data is not None and data.items:
            self.data = data
            self._populate_filters()
            self._apply_filters()
            self.status_var.set(ONLINE_TEXT if ok else ERROR_TEXT)
            return
        self.status_var.set(ERROR_TEXT)
        self.count_var.set("")
        self._set_message(
            "Не удалось загрузить магические предметы.\n"
            "Проверьте соединение и нажмите «Обновить»."
        )

    # ---------- Фильтры ----------

    def _populate_filters(self):
        self.filters["type"].set_options(
            [(value, value) for value in self.data.type_order])
        self.filters["rarity"].set_options(
            [(value, value) for value in self.data.rarity_order])
        self.filters["attunement"].set_options(
            [(value, value) for value in self.data.attunement_order])

    def _apply_filters(self):
        if self.data is None:
            return
        types = self.filters["type"].selected
        rarities = self.filters["rarity"].selected
        attunements = self.filters["attunement"].selected
        self.filtered = [
            item for item in self.data.items
            if (not types or any(kind in item.types for kind in types))
            and (not rarities
                 or any(rarity in item.rarities for rarity in rarities))
            and (not attunements
                 or any(value in item.attunements for value in attunements))
            and matches_name(item.name, self.search_query)
        ]
        self.filtered.sort(key=self._search_sort_key)
        self._fill_tree()

    def _search_sort_key(self, item):
        return (search_rank(item.name, self.search_query),
                normalize_name(item.name), str(item.name or "").casefold())

    def _reset_filters(self):
        if self.data is None:
            return
        for item in self.filters.values():
            item.clear(notify=False)
        self.search_var.set("")
        self._apply_filters()

    def _fill_tree(self):
        self.tree.delete(*self.tree.get_children())
        self._row_map = {}
        self.count_var.set("Предметов: {}".format(len(self.filtered)))
        if not self.filtered:
            self._set_message("Ничего не найдено")
            return
        self._hide_message()
        for index, item in enumerate(self.filtered):
            row_id = str(index)
            self._row_map[row_id] = item
            self.tree.insert(
                "", "end", iid=row_id,
                values=(item.name, item.type_text, item.rarity_text,
                        "Требуется" if item.requires_attunement else "—",
                        "+"),
                tags=("even" if index % 2 == 0 else "odd",),
            )
        self.tree.yview_moveto(0.0)

    def _set_message(self, text):
        self.message.configure(text=text)
        lowered = str(text or "").lower()
        error = any(word in lowered for word in (
            "не удалось", "ничего не найдено", "ошиб"))
        name = "cloud_off" if error else "diamond"
        photo = theme.icon_photo(
            self.message, name, 34,
            "danger" if error else "gold_dark")
        if photo is not None:
            self.message_icon.configure(image=photo)
            self.message_icon.place(relx=0.5, rely=0.38, anchor="center")
        self.message.place(relx=0.5, rely=0.50, anchor="center")
        self.message.lift()
        self.message_icon.lift()

    def _hide_message(self):
        self.message.place_forget()
        self.message_icon.place_forget()

    # ---------- Поиск и открытие предмета ----------

    def _on_search(self, *args):
        self.search_query = self.search_var.get().strip().casefold()
        self._apply_filters()

    def _on_tree_click(self, event):
        row = self.tree.identify_row(event.y)
        if not row:
            return
        if self.tree.identify_column(event.x) == "#5":
            self._open_row(row, add=True)
            return
        self.tree.selection_set(row)
        self._open_row(row)

    def _open_selected(self, event=None):
        selection = self.tree.selection()
        if selection:
            self._open_row(selection[0])

    def _open_row(self, row_id, add=False):
        item = self._row_map.get(row_id)
        if item is None:
            return
        if add:
            self._assign_item(item)
            return
        self.open_item(item.id)

    # ---------- Выдача предмета персонажу ----------

    def start_assign(self, character_name, return_handler=None):
        name = str(character_name or "").strip()
        self.assign_character = name or None
        self.assign_return_handler = return_handler
        if self.assign_character:
            self.assign_var.set(
                "Выбор предмета для персонажа «{}»".format(
                    self.assign_character))
            if not self.assign_bar.winfo_manager():
                try:
                    self.assign_bar.pack(
                        fill="x", padx=28, pady=(4, 0),
                        before=self._list_frame)
                except Exception:
                    self.assign_bar.pack(fill="x", padx=28, pady=(4, 0))

    def cancel_assign(self):
        self.assign_character = None
        self.assign_return_handler = None
        self.assign_var.set("")
        try:
            self.assign_bar.pack_forget()
        except Exception:
            pass

    def _return_to_character_items(self):
        handler = self.assign_return_handler
        if callable(handler):
            handler()

    def _resolve_recipient(self):
        recipient = self.assign_character
        if not recipient and callable(self.recipient_resolver):
            try:
                recipient = self.recipient_resolver()
            except Exception:
                recipient = None
        return str(recipient or "").strip()

    def _assign_item(self, item):
        if item is None or self._assigning:
            return None
        recipient = self._resolve_recipient()
        if not recipient:
            theme.alert(
                self.root, "Выдать предмет",
                "Сначала откройте лист персонажа в «Книге заклинаний», "
                "чтобы выдать ему магический предмет.",
            )
            return None
        handler = self.assign_handler
        if not callable(handler):
            return None
        self._assigning = True
        try:
            result = handler(recipient, item)
            if result:
                name = getattr(item, "name", "") or str(
                    getattr(item, "id", "") or "")
                theme.alert(
                    self.root, "Готово",
                    "Магический предмет «{}» выдан персонажу «{}».".format(
                        name, recipient),
                )
            return result
        except Exception:
            return None
        finally:
            self._assigning = False

    def open_item(self, identifier):
        """Открывает карточку предмета по устойчивому id или ссылке."""
        item = magic_items_api.get_cached_item(identifier)
        key = (magic_items_api.normalize_item_id(identifier)
               or item_path(identifier)
               or str(identifier or "").strip())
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

        cached = magic_items_api.get_cached_item_details(key)
        blocks = cached.get("blocks") if cached else None
        name = item.name if item is not None else "Магический предмет"
        window = MagicItemWindow(
            self.root, key, name=name, item=item, blocks=blocks,
            fetch=magic_items_api.get_item_details,
            on_loaded=self._item_loaded,
            on_creature=self._open_creature_link,
            on_bestiary=self._open_bestiary_link,
            on_item=lambda path, text="": self.open_item(path),
            on_assign=(lambda item_ref=item: self._assign_item(item_ref))
                if item is not None else None,
            on_close=lambda item_id: self._detail_windows.pop(item_id, None),
        )
        self._detail_windows[key] = window
        try:
            window.lift()
            window.focus_force()
        except Exception:
            pass

    def _item_loaded(self, name, link, blocks):
        self.status_var.set(ONLINE_TEXT)
        handler = self.details_loaded_handler
        if callable(handler):
            try:
                handler(name, link, blocks)
            except Exception:
                pass

    def _open_creature_link(self, path):
        if callable(self.creature_link_handler):
            self.creature_link_handler(path)

    def _open_bestiary_link(self, href):
        if callable(self.bestiary_link_handler):
            self.bestiary_link_handler(href)


def build(parent):
    """Создаёт страницу раздела внутри переданного контейнера."""
    section = MagicItemsSection(parent)
    section.cover.magic_items_section = section
    parent.magic_items_section = section
    return section.cover
