"""Раздел «Бестиарий»: просмотр существ dnd.su без сохранения данных."""

import queue
import threading
import tkinter as tk
from tkinter import ttk

import bestiary_api
import bestiary_links
import theme
from creature_window import CreatureWindow
from description_view import DescriptionView

TITLE = "Бестиарий"
LOADING_TEXT = "Загрузка бестиария с dnd.su…"
ONLINE_TEXT = "● Онлайн"
ERROR_TEXT = bestiary_api.CONNECTION_ERROR_TEXT

ALL_TEXT = "Все"


from filters import MultiFilter

class BestiarySection:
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
        self.notice_var = tk.StringVar(value="")
        self.pick_var = tk.StringVar(value="")
        self.search_var = tk.StringVar(value="")
        self.search_query = ""
        self.scene_adder = None
        self._pick_callback = None
        self.filters = {}
        self.filters_collapsed = False
        self._allowed_links = None
        self._allowed_names = frozenset()
        self._pending_link = None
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
            head_text, "Бестиарий — D&D 5E", bg=theme.PAGE,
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
            "letter": MultiFilter(filters, "Буква", self._apply_filters),
            "cr": MultiFilter(filters, "CR", self._apply_filters),
            "type": MultiFilter(filters, "Вид", self._apply_filters),
            "size": MultiFilter(filters, "Размер", self._apply_filters),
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

        self.notice_label = tk.Label(
            page, textvariable=self.notice_var, font=theme.FONT_TINY,
            bg=theme.PAGE, fg=theme.INK_SOFT, anchor="w", justify="left",
            wraplength=980,
        )
        self.notice_label.pack(fill="x", padx=30, pady=(2, 0))
        self.pick_label = tk.Label(
            page, textvariable=self.pick_var, font=theme.FONT_SMALL,
            bg=theme.ACCENT, fg=theme.SELECT_FG, anchor="w",
            padx=10, pady=5,
        )

        list_frame = tk.Frame(page, bg=theme.PAGE)
        list_frame.pack(fill="both", expand=True, padx=28, pady=(6, 0))
        list_frame.rowconfigure(0, weight=1)
        list_frame.columnconfigure(0, weight=1)

        style = ttk.Style(self.root)
        style.configure(
            "Bestiary.Treeview",
            background=theme.PAGE_LIGHT,
            fieldbackground=theme.PAGE_LIGHT,
            foreground=theme.INK,
            rowheight=theme.scaled(self.root, 32),
            font=theme.FONT_BODY,
            bordercolor=theme.GOLD_DARK,
        )
        style.configure(
            "Bestiary.Treeview.Heading",
            background=theme.ACCENT_DARK,
            foreground=theme.SELECT_FG,
            font=theme.FONT_TINY,
            relief="flat",
            padding=(8, 7),
        )
        style.map(
            "Bestiary.Treeview",
            background=[("selected", theme.ACCENT)],
            foreground=[("selected", theme.SELECT_FG)],
        )
        style.map(
            "Bestiary.Treeview.Heading",
            background=[("active", theme.ACCENT)],
        )

        self.tree = ttk.Treeview(
            list_frame, columns=("name", "cr", "size", "add"), show="headings",
            selectmode="browse", style="Bestiary.Treeview",
        )
        self.tree.heading("name", text="СУЩЕСТВО", anchor="w")
        self.tree.heading("cr", text="CR", anchor="center")
        self.tree.heading("size", text="РАЗМЕР", anchor="w")
        self.tree.heading("add", text="+", anchor="center")
        self.tree.column("name", width=500, minwidth=240, anchor="w", stretch=True)
        self.tree.column("cr", width=theme.scaled(self.root, 80),
                         minwidth=theme.scaled(self.root, 60),
                         anchor="center", stretch=False)
        self.tree.column("size", width=theme.scaled(self.root, 210),
                         minwidth=theme.scaled(self.root, 120),
                         anchor="w", stretch=True)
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
        self.message_icon = tk.Label(
            list_frame, bg=theme.PAGE,
        )

        self.status_label = tk.Label(
            page, textvariable=self.status_var, font=theme.FONT_TINY,
            bg=theme.PAGE, fg=theme.INK_SOFT,
        )
        self.status_label.pack(side="bottom", anchor="w", padx=28, pady=(4, 12))
        tk.Label(
            page, text="+ — в боевую сцену · щёлкните, чтобы открыть",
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
            self._set_message("Загрузка бестиария с dnd.su…")
        else:
            self._hide_message()
        result_queue = queue.Queue()

        def worker():
            try:
                ok, data = bestiary_api.get_bestiary(force=force)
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
        if data is not None and data.creatures:
            self.data = data
            self._populate_filters()
            self._apply_filters()
            self.status_var.set(ONLINE_TEXT if ok else ERROR_TEXT)
            self._process_pending_link()
            return
        self.status_var.set(ERROR_TEXT)
        self.count_var.set("")
        self._set_message(
            "Не удалось загрузить бестиарий.\n"
            "Проверьте соединение и нажмите «Обновить»."
        )

    # ---------- Фильтры ----------

    def _populate_filters(self):
        self.filters["letter"].set_options(
            [(letter, letter.upper()) for letter in self.data.letters])
        self.filters["cr"].set_options(
            [(cr, "CR " + cr) for cr in self.data.cr_values])
        self.filters["type"].set_options(
            [(kind, kind) for kind in self.data.type_order])
        self.filters["size"].set_options(
            [(size, size) for size in self.data.size_order])

    def _apply_filters(self):
        if self.data is None:
            return
        letters = self.filters["letter"].selected
        cr_values = self.filters["cr"].selected
        kinds = self.filters["type"].selected
        sizes = self.filters["size"].selected
        self.filtered = [
            creature for creature in self.data.creatures
            if (not letters or creature.letter in letters)
            and (not cr_values or creature.cr in cr_values)
            and (not kinds or any(kind in creature.types for kind in kinds))
            and (not sizes or any(size in creature.sizes for size in sizes))
            and bestiary_api.matches_name(
                creature.name, self.search_query)
            and self._allowed(creature)
        ]
        self.filtered.sort(key=self._search_sort_key)
        self._fill_tree()

    def _search_sort_key(self, creature):
        query = bestiary_api.normalize_name(self.search_query)
        name = bestiary_api.normalize_name(creature.name)
        if not query or name == query:
            rank = 0
        elif name.startswith(query):
            rank = 1
        elif query in name:
            rank = 2
        else:
            rank = 3
        return (rank, name, str(creature.name or "").casefold())

    def _allowed(self, creature):
        if self._allowed_links is None:
            return True
        if creature.link in self._allowed_links:
            return True
        return bestiary_api.normalize_name(creature.name) in self._allowed_names

    def _reset_filters(self):
        if self.data is None:
            return
        for item in self.filters.values():
            item.clear(notify=False)
        self._allowed_links = None
        self._allowed_names = frozenset()
        self.notice_var.set("")
        self.search_var.set("")
        self._apply_filters()

    # ---------- Переходы по ссылкам D&D.su ----------

    def open_external_link(self, href):
        href = str(href or "").strip()
        if not href:
            return
        self._pending_link = href
        if self.data is None:
            self._load(False)
        else:
            self._process_pending_link()

    def open_external_creature(self, path):
        path = str(path or "").strip()
        if not path:
            return
        if self.data is None:
            self._pending_link = path
            self._load(False)
        else:
            self._open_creature(path)

    def _process_pending_link(self):
        href = self._pending_link
        self._pending_link = None
        if not href or self.data is None:
            return
        parsed = bestiary_links.parse_bestiary_link(href, self.data)
        if parsed.creature and not parsed.filters and not parsed.has_extra:
            self._open_creature(parsed.creature)
            return
        for name, item in self.filters.items():
            item.set_selected(parsed.filters.get(name, ()))
        self._allowed_links = None
        self._allowed_names = frozenset()
        self.notice_var.set("")
        self.search_var.set("")
        self._apply_filters()
        if parsed.creature:
            self._open_creature(parsed.creature)
        if parsed.has_extra:
            extra = bestiary_links.describe_unsupported(parsed.unsupported)
            self.notice_var.set(
                "Дополнительные условия сайта: " + extra
                + ". Применяем их через исходную страницу dnd.su…"
            )
            self._resolve_extra(href)

    def _resolve_extra(self, href):
        result = queue.Queue()

        def worker():
            try:
                ok, links, names = bestiary_api.fetch_filtered_links(
                    bestiary_links.filtered_page_url(href)
                )
            except Exception:
                ok, links, names = False, frozenset(), frozenset()
            result.put((ok, links, names))

        threading.Thread(target=worker, daemon=True).start()

        def poll():
            try:
                ok, links, names = result.get_nowait()
            except queue.Empty:
                try:
                    self.root.after(200, poll)
                except Exception:
                    pass
                return
            if ok:
                self._allowed_links = links
                self._allowed_names = names
                self.notice_var.set(
                    "Учтены дополнительные условия сайта. "
                    "Показаны существа, подходящие под ссылку."
                )
            else:
                self.notice_var.set(
                    "Не удалось применить дополнительные условия сайта; "
                    "показаны результаты только по нашим фильтрам."
                )
            self._apply_filters()

        self.root.after(200, poll)

    def _fill_tree(self):
        self.tree.delete(*self.tree.get_children())
        self._row_map = {}
        self.count_var.set("Существ: {}".format(len(self.filtered)))
        if not self.filtered:
            self._set_message("Ничего не найдено")
            return
        self._hide_message()
        for index, creature in enumerate(self.filtered):
            row_id = str(index)
            self._row_map[row_id] = creature
            self.tree.insert(
                "", "end", iid=row_id,
                values=(creature.name, creature.cr, creature.size_text, "+"),
                tags=("even" if index % 2 == 0 else "odd",),
            )
        self.tree.yview_moveto(0.0)

    def _set_message(self, text):
        self.message.configure(text=text)
        lowered = str(text or "").lower()
        error = any(word in lowered for word in (
            "не удалось", "ничего не найдено", "ошиб"))
        name = "cloud_off" if error else "paw"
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

    # ---------- Просмотр существа ----------

    def _on_search(self, *args):
        self.search_query = self.search_var.get().strip().casefold()
        self._apply_filters()

    def start_pick(self, callback):
        """Режим выбора существа для боевой сцены."""
        self.cancel_pick()
        self._pick_callback = callback
        self.pick_var.set("Выберите существо для боевой сцены")
        self.pick_label.pack(fill="x", padx=24, pady=(0, 2),
                             before=self.message.master)

    def cancel_pick(self):
        self._pick_callback = None
        self.pick_var.set("")
        try:
            self.pick_label.pack_forget()
        except Exception:
            pass

    @property
    def pick_active(self):
        return self._pick_callback is not None

    def _pick_row(self, row_id):
        creature = self._row_map.get(row_id)
        callback = self._pick_callback
        if creature is None or callback is None:
            return
        self.cancel_pick()
        callback(creature.link, creature.name)

    def _add_to_scene(self, link, name):
        if callable(self.scene_adder):
            self.scene_adder(link, name)

    def _on_tree_click(self, event):
        row = self.tree.identify_row(event.y)
        if not row:
            return
        if self.tree.identify_column(event.x) == "#4":
            if self.pick_active:
                self._pick_row(row)
            else:
                self._open_row(row, add=True)
            return
        self.tree.selection_set(row)
        self._open_row(row)

    def _open_selected(self, event=None):
        selection = self.tree.selection()
        if selection:
            self._open_row(selection[0])

    def _open_row(self, row_id, add=False):
        creature = self._row_map.get(row_id)
        if creature is None:
            return
        if self.pick_active:
            self._pick_row(row_id)
            return
        if add:
            self._add_to_scene(creature.link, creature.name)
            return
        self._open_creature(creature.link)

    def _open_creature(self, path):
        key = str(path or "").strip()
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
            self.root, key, name="Существо",
            fetch=bestiary_api.fetch_creature_details,
            on_loaded=self._creature_loaded,
            on_error=self._creature_error,
            on_creature=self._open_creature,
            on_bestiary=self.open_external_link,
            on_add_to_scene=self._add_to_scene,
            on_open_bestiary=self._open_in_bestiary_list,
            on_close=lambda item: self._detail_windows.pop(item, None),
        )
        self._detail_windows[key] = window
        try:
            window.lift()
            window.focus_force()
        except Exception:
            pass

    def _open_in_bestiary_list(self, path, name=""):
        for row_id, creature in self._row_map.items():
            if creature.link == path or (
                name and bestiary_api.normalize_name(creature.name)
                == bestiary_api.normalize_name(name.split("[", 1)[0])
            ):
                self.tree.selection_set(row_id)
                self.tree.see(row_id)
                return

    def _creature_loaded(self, name, link, blocks):
        self.status_var.set(ONLINE_TEXT)

    def _creature_error(self):
        self.status_var.set(ERROR_TEXT)

    def _close_creature(self, key):
        window = self._detail_windows.get(key)
        if window is not None:
            window.close()


def build(parent):
    """Создаёт страницу раздела внутри переданного контейнера."""
    section = BestiarySection(parent)
    section.cover.bestiary_section = section
    parent.bestiary_section = section
    return section.cover
