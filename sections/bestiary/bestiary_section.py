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


class MultiFilter:
    """Раскрывающийся список с чекбоксами.

    Список остаётся открытым после выбора значения, чтобы можно было
    отметить несколько пунктов. Закрывается кликом вне списка, Escape
    или кнопкой «Готово».
    """

    ROW_HEIGHT = 26
    MAX_LIST_HEIGHT = 338

    def __init__(self, parent, label, on_change):
        self.on_change = on_change
        self.selected = set()
        self.values = []
        self._display = {}
        self.popup = None
        self._canvas = None
        self._hover_index = -1
        group = tk.Frame(parent, bg=theme.PAGE)
        group.pack(side="left", padx=(0, 14))
        tk.Label(
            group, text=label, font=theme.FONT_TINY,
            bg=theme.PAGE, fg=theme.INK_SOFT,
        ).pack(anchor="w")
        self.button = tk.Button(
            group, text=ALL_TEXT + "  ▾", font=theme.FONT_SMALL,
            bg=theme.PAGE_LIGHT, fg=theme.INK,
            activebackground=theme.PAGE_DEEP, activeforeground=theme.INK,
            relief="flat", bd=0, highlightthickness=1,
            highlightbackground=theme.GOLD_DARK, highlightcolor=theme.GOLD_DARK,
            padx=8, pady=5, width=18, anchor="w", cursor="hand2",
            command=self._on_button_click,
        )
        self.button.pack()
        self.button.bind("<Enter>", lambda event: self.button.configure(bg=theme.PAGE_DEEP))
        self.button.bind("<Leave>", lambda event: self.button.configure(bg=theme.PAGE_LIGHT))
        self.row_height = theme.scaled(self.button, type(self).ROW_HEIGHT)
        self.max_list_height = theme.scaled(
            self.button, type(self).MAX_LIST_HEIGHT)

    def set_options(self, options):
        self.close()
        valid = {value for value, _ in options}
        self.selected.intersection_update(valid)
        self.values = list(options)
        self._display = dict(options)
        self._refresh_text()

    def set_selected(self, values):
        """Программно устанавливает выбранные значения (для ссылок)."""
        self.close()
        valid = {value for value, _ in self.values}
        self.selected = {value for value in values if value in valid}
        self._refresh_text()

    def _on_button_click(self):
        if self.popup is not None:
            self.close()
            return
        # Открываем после отпускания кнопки мыши, чтобы случайный
        # клик по строке под курсором не выбрал её сразу.
        self.button.after(10, self._open_popup)

    def _refresh_text(self):
        count = len(self.selected)
        if count == 0:
            text = ALL_TEXT
        elif count == 1:
            value = next(iter(self.selected))
            text = self._display.get(value, str(value))
            if len(text) > 16:
                text = text[:15] + "…"
        else:
            text = "Выбрано: {}".format(count)
        try:
            self.button.configure(text=text + "  ▾")
        except Exception:
            pass

    # ---------- Окно фильтра ----------

    def _open_popup(self):
        if self.popup is not None or not self.values:
            return
        self.button.update_idletasks()
        popup = tk.Toplevel(self.button)
        self.popup = popup
        popup.withdraw()
        popup.overrideredirect(True)
        popup.configure(bg=theme.GOLD_DARK)
        popup.transient(self.button.winfo_toplevel())

        body = tk.Frame(popup, bg=theme.PAGE_LIGHT)
        body.pack(fill="both", expand=True, padx=1, pady=1)

        footer = tk.Frame(body, bg=theme.PAGE)
        footer.pack(side="bottom", fill="x", padx=8, pady=(2, 6))
        theme.GhostButton(
            footer, text="Снять выбор", command=self.clear,
            font=theme.FONT_TINY, padx=8, pady=3,
        ).pack(side="left")
        theme.GhostButton(
            footer, text="Готово", command=self.close,
            font=theme.FONT_TINY, padx=8, pady=3,
        ).pack(side="right")

        list_height = min(len(self.values) * self.row_height,
                          self.max_list_height)
        list_area = tk.Frame(body, bg=theme.PAGE_LIGHT, height=list_height)
        list_area.pack(fill="x")
        list_area.pack_propagate(False)
        canvas = tk.Canvas(
            list_area, bg=theme.PAGE_LIGHT, highlightthickness=0, bd=0,
            height=list_height,
        )
        self._canvas = canvas
        if len(self.values) * self.row_height > self.max_list_height:
            scrollbar = ttk.Scrollbar(
                list_area, orient="vertical", command=canvas.yview,
                style="Book.Vertical.TScrollbar",
            )
            scrollbar.pack(side="right", fill="y")
            canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True)
        canvas.configure(scrollregion=(0, 0, 1000, len(self.values) * self.row_height))
        canvas.bind("<Configure>", self._on_canvas_configure)
        canvas.bind("<Button-1>", self._on_canvas_click)
        canvas.bind("<Motion>", self._on_canvas_motion)
        canvas.bind("<Leave>", self._on_canvas_leave)
        canvas.bind("<MouseWheel>", self._on_wheel)
        footer.lift()

        width = max(self.button.winfo_width(), theme.scaled(self.button, 266))
        height = list_height + theme.scaled(self.button, 36)
        x = self.button.winfo_rootx()
        y = self.button.winfo_rooty() + self.button.winfo_height() + 2
        screen_width = popup.winfo_screenwidth()
        screen_height = popup.winfo_screenheight()
        if x + width > screen_width - 8:
            x = max(8, screen_width - width - 8)
        if y + height > screen_height - 8:
            above = self.button.winfo_rooty() - height - 2
            y = above if above >= 8 else max(8, screen_height - height - 8)
        popup.geometry("{}x{}+{}+{}".format(width, height, x, y))
        popup.deiconify()
        popup.update_idletasks()
        popup.lift()
        try:
            popup.grab_set()
        except Exception:
            pass
        popup.focus_force()
        popup.bind("<Escape>", lambda event: self.close())
        popup.bind("<Button-1>", self._on_popup_click, add="+")
        self._hover_index = -1
        self._draw_rows()

    def _on_canvas_configure(self, event):
        if self._canvas is None:
            return
        self._canvas.configure(
            scrollregion=(0, 0, event.width,
                          len(self.values) * self.row_height),
        )
        self._draw_rows()

    def _draw_rows(self):
        canvas = self._canvas
        if canvas is None:
            return
        canvas.delete("all")
        width = max(canvas.winfo_width(), 1)
        for index, (value, label) in enumerate(self.values):
            top = index * self.row_height
            selected = value in self.selected
            if selected:
                canvas.create_rectangle(
                    0, top, width, top + self.row_height,
                    fill=theme.PAGE_DEEP, outline="",
                )
            elif index == self._hover_index:
                canvas.create_rectangle(
                    0, top, width, top + self.row_height,
                    fill=theme.PAGE_ALT, outline="",
                )
            canvas.create_rectangle(
                10, top + 4, 28, top + 22,
                outline=theme.INK_SOFT,
                fill=theme.PAGE_DEEP if selected else theme.PAGE_LIGHT,
            )
            if selected:
                # Тёмная галочка хорошо видна на светлом фоне.
                canvas.create_line(
                    13, top + 13, 17, top + 18, 25, top + 7,
                    fill=theme.ACCENT_DARK, width=2,
                    capstyle="round", joinstyle="round",
                )
            canvas.create_text(
                36, top + self.row_height // 2,
                text=label, anchor="w", font=theme.FONT_SMALL,
                fill=theme.INK,
            )

    def _index_at(self, event):
        if self._canvas is None:
            return -1
        content_y = self._canvas.canvasy(event.y)
        index = int(content_y // self.row_height)
        if 0 <= index < len(self.values):
            return index
        return -1

    def _on_canvas_click(self, event):
        index = self._index_at(event)
        if index >= 0:
            self._toggle(self.values[index][0])

    def _on_canvas_motion(self, event):
        index = self._index_at(event)
        if index != self._hover_index:
            self._hover_index = index
            self._draw_rows()

    def _on_canvas_leave(self, event=None):
        if self._hover_index != -1:
            self._hover_index = -1
            self._draw_rows()

    def _on_wheel(self, event):
        if self._canvas is None:
            return
        direction = -1 if event.delta > 0 else 1
        self._canvas.yview_scroll(direction, "units")
        self._hover_index = -1

    def _toggle(self, value):
        if value in self.selected:
            self.selected.remove(value)
        else:
            self.selected.add(value)
        self._refresh_text()
        self._draw_rows()
        self.on_change()

    def clear(self, notify=True):
        self.selected.clear()
        self._refresh_text()
        self._draw_rows()
        if notify:
            self.on_change()

    def _on_popup_click(self, event):
        if self.popup is None:
            return
        x = event.x_root
        y = event.y_root
        left = self.popup.winfo_rootx()
        top = self.popup.winfo_rooty()
        if not (left <= x < left + self.popup.winfo_width()
                and top <= y < top + self.popup.winfo_height()):
            self.close()

    def close(self):
        popup = self.popup
        self.popup = None
        self._canvas = None
        self._hover_index = -1
        if popup is None:
            return
        try:
            popup.grab_release()
        except Exception:
            pass
        try:
            popup.destroy()
        except Exception:
            pass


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
        head.pack(fill="x", padx=22, pady=(8, 0))
        tk.Label(
            head, text=TITLE, font=theme.FONT_TITLE,
            bg=theme.PAGE, fg=theme.ACCENT_DARK,
        ).pack(side="left")
        tk.Label(
            head, textvariable=self.count_var, font=theme.FONT_TINY,
            bg=theme.PAGE, fg=theme.INK_SOFT,
        ).pack(side="right", pady=(8, 0))
        theme.hline(page, padx=22, pady=(4, 2))

        search_row = tk.Frame(page, bg=theme.PAGE)
        search_row.pack(fill="x", padx=22, pady=(2, 2))
        tk.Label(
            search_row, text="Поиск:", font=theme.FONT_TINY,
            bg=theme.PAGE, fg=theme.INK_SOFT,
        ).pack(side="left", padx=(0, 6))
        search = tk.Entry(
            search_row, textvariable=self.search_var, font=theme.FONT_SMALL,
            bg=theme.PAGE_LIGHT, fg=theme.INK, relief="flat",
            highlightthickness=1, highlightbackground=theme.GOLD_DARK,
            highlightcolor=theme.GOLD, insertbackground=theme.INK,
        )
        search.pack(side="left", fill="x", expand=True)
        self.search_var.trace_add("write", self._on_search)

        filters = tk.Frame(page, bg=theme.PAGE)
        filters.pack(fill="x", padx=22, pady=(2, 4))
        self.filters = {
            "letter": MultiFilter(filters, "Буква", self._apply_filters),
            "cr": MultiFilter(filters, "CR", self._apply_filters),
            "type": MultiFilter(filters, "Вид", self._apply_filters),
            "size": MultiFilter(filters, "Размер", self._apply_filters),
        }
        theme.GhostButton(
            filters, text="✕ Сбросить", command=self._reset_filters,
            font=theme.FONT_TINY, padx=10, pady=5,
        ).pack(side="right", padx=(8, 0))
        theme.GhostButton(
            filters, text="⟳ Обновить", command=lambda: self._load(True),
            font=theme.FONT_TINY, padx=10, pady=5,
        ).pack(side="right")

        self.notice_label = tk.Label(
            page, textvariable=self.notice_var, font=theme.FONT_TINY,
            bg=theme.PAGE, fg=theme.INK_SOFT, anchor="w", justify="left",
            wraplength=980,
        )
        self.notice_label.pack(fill="x", padx=24, pady=(0, 2))
        self.pick_label = tk.Label(
            page, textvariable=self.pick_var, font=theme.FONT_SMALL,
            bg=theme.PAGE_DEEP, fg=theme.ACCENT_DARK, anchor="w",
            padx=8, pady=4,
        )

        list_frame = tk.Frame(page, bg=theme.PAGE)
        list_frame.pack(fill="both", expand=True, padx=22, pady=(2, 0))
        list_frame.rowconfigure(0, weight=1)
        list_frame.columnconfigure(0, weight=1)

        style = ttk.Style(self.root)
        style.configure(
            "Bestiary.Treeview",
            background=theme.PAGE_LIGHT,
            fieldbackground=theme.PAGE_LIGHT,
            foreground=theme.INK,
            rowheight=28,
            font=theme.FONT_BODY,
            bordercolor=theme.GOLD_DARK,
        )
        style.configure(
            "Bestiary.Treeview.Heading",
            background=theme.PAGE_DEEP,
            foreground=theme.ACCENT_DARK,
            font=theme.FONT_SMALL,
            relief="flat",
        )
        style.map(
            "Bestiary.Treeview",
            background=[("selected", theme.ACCENT)],
            foreground=[("selected", theme.SELECT_FG)],
        )

        self.tree = ttk.Treeview(
            list_frame, columns=("name", "cr", "size", "add"), show="headings",
            selectmode="browse", style="Bestiary.Treeview",
        )
        self.tree.heading("name", text="СУЩЕСТВО", anchor="w")
        self.tree.heading("cr", text="CR", anchor="center")
        self.tree.heading("size", text="РАЗМЕР", anchor="w")
        self.tree.heading("add", text="＋", anchor="center")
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
            list_frame, text="", font=theme.FONT_BODY,
            bg=theme.PAGE, fg=theme.INK_SOFT, justify="center",
        )

        self.status_label = tk.Label(
            page, textvariable=self.status_var, font=theme.FONT_TINY,
            bg=theme.PAGE, fg=theme.INK_SOFT,
        )
        self.status_label.pack(side="bottom", anchor="w", padx=24, pady=(4, 10))
        tk.Label(
            page, text="＋ — в боевую сцену · щёлкните, чтобы открыть",
            font=theme.FONT_TINY, bg=theme.PAGE, fg=theme.INK_SOFT,
        ).pack(side="bottom", anchor="e", padx=24, pady=(4, 10))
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
            and (not self.search_query
                 or bestiary_api.normalize_name(creature.name).startswith(
                     bestiary_api.normalize_name(self.search_query)))
            and self._allowed(creature)
        ]
        self._fill_tree()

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
                values=(creature.name, creature.cr, creature.size_text, "＋"),
                tags=("even" if index % 2 == 0 else "odd",),
            )
        self.tree.yview_moveto(0.0)

    def _set_message(self, text):
        self.message.configure(text=text)
        self.message.place(relx=0.5, rely=0.45, anchor="center")
        self.message.lift()

    def _hide_message(self):
        self.message.place_forget()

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
