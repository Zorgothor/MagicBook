"""Выпадающие списки фильтров с чекбоксами (общий виджет MagicBook)."""

import tkinter as tk
from tkinter import ttk

import theme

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
        self._root_bind_id = None
        group = tk.Frame(parent, bg=theme.PAGE)
        group.pack(side="left", padx=(0, 14))
        tk.Label(
            group, text=label, font=theme.FONT_TINY,
            bg=theme.PAGE, fg=theme.INK_SOFT,
        ).pack(anchor="w")
        self._down_icon = theme.icon_photo(
            group, "down", 13, "soft")
        self.button = tk.Button(
            group, text=ALL_TEXT, font=theme.FONT_SMALL,
            bg=theme.PAGE_LIGHT, fg=theme.INK,
            activebackground=theme.PAGE_DEEP, activeforeground=theme.INK,
            relief="flat", bd=0, highlightthickness=1,
            highlightbackground=theme.GOLD_DARK, highlightcolor=theme.GOLD,
            padx=8, pady=5, width=theme.scaled(group, 138),
            anchor="w", cursor="hand2",
            command=self._on_button_click,
            image=self._down_icon, compound="right",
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
            self.button.configure(text=text)
        except Exception:
            pass

    # ---------- Окно фильтра ----------

    def _open_popup(self):
        if self.popup is not None or not self.values:
            return
        self.button.update_idletasks()
        popup = tk.Toplevel(self.button)
        theme.prepare_window(popup)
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
        popup.focus_force()
        popup.bind("<Escape>", lambda event: self.close())
        root = self.button.winfo_toplevel()
        self._root_bind_id = root.bind(
            "<Button-1>", self._on_root_click, add="+")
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

    def _on_root_click(self, event):
        """Клик по основному окну закрывает список, не блокируя поле поиска."""
        if self.popup is None:
            return
        try:
            x = event.x_root
            y = event.y_root
            left = self.popup.winfo_rootx()
            top = self.popup.winfo_rooty()
            inside = (left <= x < left + self.popup.winfo_width()
                      and top <= y < top + self.popup.winfo_height())
        except Exception:
            inside = False
        if not inside:
            self.close()

    def close(self):
        popup = self.popup
        self.popup = None
        self._canvas = None
        self._hover_index = -1
        if self._root_bind_id is not None:
            try:
                self.button.winfo_toplevel().unbind(
                    "<Button-1>", self._root_bind_id)
            except Exception:
                pass
            self._root_bind_id = None
        if popup is None:
            return
        try:
            popup.grab_release()
        except Exception:
            pass
        try:
            theme.close_window(popup)
        except Exception:
            pass
