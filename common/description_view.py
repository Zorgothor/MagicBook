"""Книжный просмотр структурированного описания заклинания (Tkinter)."""

import re
import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

import theme
from description import (
    BLOCK_HEAD,
    BLOCK_HEADING,
    BLOCK_LIST,
    BLOCK_PARAGRAPH,
    BLOCK_PARAM,
    BLOCK_TABLE,
    blocks_to_text,
    roll_dice_details,
    split_dice_runs,
)

_BODY_FAMILY = theme.FONT_BODY[0]
_BODY_SIZE = theme.FONT_BODY[1]
FONT_TABLE = (_BODY_FAMILY, max(9, _BODY_SIZE - 1))
FONT_TABLE_BOLD = (_BODY_FAMILY, max(9, _BODY_SIZE - 1), "bold")
FONT_BODY_BOLD = (_BODY_FAMILY, _BODY_SIZE, "bold")
FONT_BODY_ITALIC = (_BODY_FAMILY, _BODY_SIZE, "italic")
FONT_BODY_BOLD_ITALIC = (_BODY_FAMILY, _BODY_SIZE, "bold italic")
FONT_SUP = (_BODY_FAMILY, max(7, _BODY_SIZE - 3))
FONT_SUP_BOLD = (_BODY_FAMILY, max(7, _BODY_SIZE - 3), "bold")
FONT_HEAD_LINE = (_BODY_FAMILY, max(9, _BODY_SIZE - 1), "italic")
FONT_SECTION = theme.FONT_HEADING


class WrappedText(tk.Text):
    """Текстовый блок, который сам подстраивает высоту под перенос строк."""

    def __init__(self, master, runs, on_creature=None, on_bestiary=None,
                 on_spell=None, on_item=None, **kwargs):
        super().__init__(
            master,
            wrap="word",
            height=1,
            width=1,
            font=theme.FONT_BODY,
            bg=theme.PAGE_LIGHT,
            fg=theme.INK,
            bd=0,
            highlightthickness=0,
            padx=0,
            pady=0,
            spacing1=0,
            spacing2=0,
            spacing3=0,
            cursor="arrow",
            takefocus=0,
            **kwargs,
        )
        self._pending = False
        self._runs = split_dice_runs(list(runs or []))
        self._dice_info = []
        self._dice_results = {}
        self._dice_seq = 0
        self._fonts = {}
        self._space = None
        self._on_creature = on_creature
        self._on_bestiary = on_bestiary
        self._on_spell = on_spell
        self._on_item = on_item
        self._creature_tags = set()
        self._bestiary_tags = set()
        self._spell_tags = set()
        self._item_tags = set()
        self.tag_configure("b", font=FONT_BODY_BOLD)
        self.tag_configure("i", font=FONT_BODY_ITALIC)
        self.tag_configure("bi", font=FONT_BODY_BOLD_ITALIC)
        self.tag_configure("sup", font=FONT_SUP, offset=4)
        self.tag_configure("supb", font=FONT_SUP_BOLD, offset=4)
        self.tag_configure("supi", font=FONT_SUP, offset=4)
        self.tag_configure("supbi", font=FONT_SUP_BOLD, offset=4)
        self.bind("<Motion>", self._on_motion, add="+")
        self.bind("<Leave>", self._reset_cursor, add="+")
        self._copy_menu = tk.Menu(
            self, tearoff=False, font=theme.FONT_SMALL,
            bg=theme.PAGE_LIGHT, fg=theme.INK,
            activebackground=theme.ACCENT, activeforeground=theme.SELECT_FG,
        )
        self._copy_menu.add_command(label="Копировать", command=self._copy_selection)
        self.bind("<Control-c>", self._copy_selection)
        self.bind("<Control-C>", self._copy_selection)
        self.bind("<Control-Insert>", self._copy_selection)
        # На русской раскладке Ctrl+C может приходить как Cyrillic_es,
        # поэтому обрабатываем Control+клавиша и по коду клавиши C.
        self.bind("<Control-KeyPress>", self._on_control_key, add="+")
        self.bind("<Button-1>", self._take_focus, add="+")
        self.bind("<Button-3>", self._show_copy_menu, add="+")

        self.configure(state="normal")
        for run in self._runs:
            text = str(run.get("text") or "")
            if not text:
                continue
            if run.get("dice"):
                self._insert_dice(run)
            else:
                self.insert("end", text, self._tags_for(run))
        self.configure(state="disabled")
        self.bind("<Configure>", self._schedule_fit)

    def _insert_dice(self, run):
        """Вставляет обозначение кости с подчёркиванием и обработчиком."""
        index = self._dice_seq
        self._dice_seq += 1
        tag = "dice:%d" % index
        end_mark = "diceend:%d" % index
        self._dice_info.append(run.get("dice") or {})
        self.tag_configure(tag, underline=True, foreground=theme.ACCENT_DARK)
        self.tag_bind(tag, "<Button-1>",
                      lambda event, i=index: self._roll_dice(i))
        self.insert("end", str(run.get("text") or ""),
                    tuple(self._tags_for(run)) + (tag,))
        self.mark_set(end_mark, "end-1c")
        self.mark_gravity(end_mark, "left")

    def _roll_dice(self, index):
        try:
            info = self._dice_info[index]
        except IndexError:
            return "break"
        details = roll_dice_details(info)
        value = details["total"]
        note = " крит!" if details.get("critical") else ""
        result_tag = "dice-result:%d" % index
        self.configure(state="normal")
        ranges = self.tag_ranges(result_tag)
        if ranges:
            self.delete(ranges[0], ranges[1])
        self.insert("diceend:%d" % index,
                    " (={}{})".format(value, note), (result_tag,))
        self.tag_configure(result_tag, foreground=theme.INK_SOFT)
        self._dice_results[index] = value
        self.configure(state="disabled")
        self._schedule_fit()
        return "break"

    def _prepare_creature(self, path):
        """Готовит тег ссылки на существо: подчёркивание и клик."""
        tag = "creature:" + path
        if tag in self._creature_tags:
            return tag
        self._creature_tags.add(tag)
        self.tag_configure(tag, underline=True, foreground=theme.ACCENT)
        self.tag_bind(tag, "<Button-1>", lambda event, p=path: self._click_creature(p))
        return tag

    def _prepare_bestiary(self, href):
        """Готовит тег ссылки на Бестиарий с параметрами фильтрации."""
        tag = "bestiary:" + href
        if tag in self._bestiary_tags:
            return tag
        self._bestiary_tags.add(tag)
        self.tag_configure(tag, underline=True, foreground=theme.ACCENT)
        self.tag_bind(tag, "<Button-1>",
                      lambda event, h=href: self._click_bestiary(h))
        return tag

    def _prepare_spell(self, path, name=""):
        """Готовит тег ссылки на заклинание: подчёркивание и клик."""
        tag = "spell:" + path
        if tag in self._spell_tags:
            return tag
        self._spell_tags.add(tag)
        self.tag_configure(tag, underline=True, foreground=theme.ACCENT)
        self.tag_bind(tag, "<Button-1>",
                      lambda event, p=path, n=name: self._click_spell(p, n))
        return tag

    def _prepare_item(self, path, name=""):
        """Готовит тег ссылки на магический предмет: подчёркивание и клик."""
        tag = "item:" + path
        if tag in self._item_tags:
            return tag
        self._item_tags.add(tag)
        self.tag_configure(tag, underline=True, foreground=theme.ACCENT)
        self.tag_bind(tag, "<Button-1>",
                      lambda event, p=path, n=name: self._click_item(p, n))
        return tag

    def _click_creature(self, path):
        if callable(self._on_creature):
            self._on_creature(path)
        return "break"

    def _click_spell(self, path, text=""):
        if callable(self._on_spell):
            self._on_spell(path, text)
        return "break"

    def _click_item(self, path, text=""):
        if callable(self._on_item):
            self._on_item(path, text)
        return "break"

    def _click_bestiary(self, href):
        if callable(self._on_bestiary):
            self._on_bestiary(href)
        return "break"

    def _on_motion(self, event):
        try:
            index = self.index("@%d,%d" % (event.x, event.y))
            tags = self.tag_names(index)
        except Exception:
            return None
        target = next(
            (tag for tag in tags
             if tag.startswith("creature:") or tag.startswith("spell:")
             or tag.startswith("item:")
             or tag.startswith("dice:")),
            None,
        )
        self._set_cursor("hand2" if target else "arrow")
        return None

    def _reset_cursor(self, event=None):
        self._set_cursor("arrow")

    def _take_focus(self, event=None):
        """Клик по тексту даёт ему фокус — иначе Ctrl+C не доходит."""
        try:
            self.focus_set()
        except Exception:
            pass
        return None

    def _on_control_key(self, event):
        keysym = str(getattr(event, "keysym", "") or "").lower()
        if keysym in ("c", "cyrillic_es") or getattr(event, "keycode", None) == 67:
            return self._copy_selection(event)
        return None

    def _copy_selection(self, event=None):
        """Копирует выделение, даже если Text находится в disabled."""
        try:
            ranges = self.tag_ranges("sel")
            if len(ranges) >= 2:
                value = self.get(ranges[0], ranges[1])
                if value:
                    self.clipboard_clear()
                    self.clipboard_append(value)
                    return "break"
        except Exception:
            pass
        return None

    def _show_copy_menu(self, event):
        try:
            self._copy_menu.tk_popup(event.x_root, event.y_root)
        finally:
            try:
                self._copy_menu.grab_release()
            except Exception:
                pass
        return "break"

    def _set_cursor(self, value):
        try:
            if self.cget("cursor") != value:
                self.configure(cursor=value)
        except Exception:
            pass

    def _tags_for(self, run):
        tags = []
        bold = bool(run.get("bold"))
        italic = bool(run.get("italic"))
        if run.get("sup"):
            if bold and italic:
                tags.append("supbi")
            elif bold:
                tags.append("supb")
            elif italic:
                tags.append("supi")
            else:
                tags.append("sup")
        elif bold and italic:
            tags.append("bi")
        elif bold:
            tags.append("b")
        elif italic:
            tags.append("i")
        creature = str(run.get("creature") or "").strip()
        if creature:
            tags.append(self._prepare_creature(creature))
        spell = str(run.get("spell") or "").strip()
        if spell and callable(self._on_spell):
            tags.append(self._prepare_spell(
                spell, str(run.get("text") or "").strip()))
        item = str(run.get("item") or "").strip()
        if item and callable(self._on_item):
            tags.append(self._prepare_item(
                item, str(run.get("text") or "").strip()))
        bestiary = str(run.get("bestiary") or "").strip()
        if bestiary:
            tags.append(self._prepare_bestiary(bestiary))
        return tuple(tags)

    def _schedule_fit(self, event=None):
        if event is not None:
            try:
                self._event_width = int(event.width)
            except Exception:
                pass
        if self._pending:
            return
        self._pending = True
        try:
            self.after_idle(self._fit)
        except Exception:
            self._pending = False

    def _fonts_for(self):
        """Шрифты для фрагментов: обычный, жирный, курсив и надстрочные."""
        if self._fonts:
            return self._fonts
        spec = theme.FONT_BODY
        family, size = spec[0], spec[1]
        self._fonts = {
            "plain": tkfont.Font(family=family, size=size),
            "bold": tkfont.Font(family=family, size=size, weight="bold"),
            "italic": tkfont.Font(family=family, size=size, slant="italic"),
            "bolditalic": tkfont.Font(
                family=family, size=size, weight="bold", slant="italic"
            ),
            "sup": tkfont.Font(family=family, size=max(6, int(size) - 3)),
            "supbold": tkfont.Font(
                family=family, size=max(6, int(size) - 3), weight="bold"
            ),
        }
        self._space = self._fonts["plain"].measure(" ")
        return self._fonts

    @staticmethod
    def _font_key(run):
        bold = bool(run.get("bold"))
        italic = bool(run.get("italic"))
        sup = bool(run.get("sup"))
        if sup:
            return "supbold" if bold else "sup"
        if bold and italic:
            return "bolditalic"
        if bold:
            return "bold"
        if italic:
            return "italic"
        return "plain"

    def _measure_lines(self, width):
        """Считает число визуальных строк по метрикам шрифтов.

        Встроенный count(..., "displaylines") в Tk занижает результат,
        пока виджет низкий, поэтому считаем переносы сами.
        """
        if width <= 1:
            return 1
        fonts = self._fonts_for()
        lines = 1
        x = 0.0
        pending_space = 0.0
        for run in self._runs:
            font = fonts[self._font_key(run)]
            text = str(run.get("text") or "")
            if not text:
                continue
            for index, part in enumerate(text.split("\n")):
                if index:
                    lines += 1
                    x = 0.0
                    pending_space = 0.0
                for token in re.findall(r"\S+|\s+", part):
                    if token.isspace():
                        pending_space += font.measure(token)
                        continue
                    word = font.measure(token)
                    if x > 0 and x + pending_space + word > width:
                        lines += 1
                        x = float(word)
                    else:
                        x += pending_space + word
                    pending_space = 0.0
        return max(1, lines)

    def _fit(self):
        self._pending = False
        try:
            if not self.winfo_exists():
                return
            width = getattr(self, "_event_width", 0) or self.winfo_width()
            lines = self._measure_lines(max(10, int(width) - 2))
            if self._dice_results:
                lines += 1
            if int(self.cget("height")) != lines:
                self.configure(height=lines)
        except Exception:
            pass

    def plain_text(self):
        return self.get("1.0", "end-1c")


class DescriptionView(tk.Frame):
    """Прокручиваемая пергаментная страница с описанием заклинания."""

    def __init__(self, master):
        super().__init__(
            master,
            bg=theme.PAGE_LIGHT,
            highlightbackground=theme.GOLD_DARK,
            highlightthickness=1,
            bd=0,
        )
        self.pad = 20
        self._width = 0
        self._texts = []
        self._wrapped = []
        self._cells = []
        self._tables = []
        self._title = ""
        self._blocks = []
        self._message = ""
        self._on_creature = None
        self._on_bestiary = None
        self._on_spell = None
        self._on_item = None
        self._copy_bind_root = self.winfo_toplevel()
        self._copy_bind_id = self._copy_bind_root.bind(
            "<Control-KeyPress>", self._copy_selected_text, add="+"
        )
        self.bind("<Destroy>", self._unbind_copy, add="+")

        self.canvas = tk.Canvas(
            self, bg=theme.PAGE_LIGHT, bd=0, highlightthickness=0, takefocus=0
        )
        self.scroll = ttk.Scrollbar(
            self,
            orient="vertical",
            command=self.canvas.yview,
            style="Book.Vertical.TScrollbar",
        )
        self.canvas.configure(yscrollcommand=self.scroll.set)
        self.scroll.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)

        self.inner = tk.Frame(self.canvas, bg=theme.PAGE_LIGHT)
        self.window = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.inner.bind("<Configure>", self._on_inner_configure)
        self.canvas.bind("<Configure>", self._on_canvas_configure)
        self._wheel_widgets = set()
        self._scroll_update_pending = False

        self.set_message("")

    # ---------- Прокрутка ----------

    def _walk(self):
        yield self.canvas
        yield self.inner
        stack = [self.inner]
        while stack:
            parent = stack.pop()
            for child in parent.winfo_children():
                yield child
                stack.append(child)

    def _bind_wheel(self):
        """Привязывает колесо ко всем текущим виджетам описания.

        Содержимое пересоздаётся при каждом выборе заклинания, поэтому
        привязку нужно обновлять, а не делать один раз при создании панели.
        """
        alive = set()
        for widget in self._walk():
            try:
                key = str(widget)
            except Exception:
                continue
            alive.add(key)
            if key in self._wheel_widgets:
                continue
            self._wheel_widgets.add(key)
            for sequence in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
                try:
                    widget.bind(sequence, self._on_wheel, add="+")
                except Exception:
                    pass
        self._wheel_widgets &= alive

    def _on_wheel(self, event):
        try:
            if getattr(event, "num", None) == 4:
                step = -1
            elif getattr(event, "num", None) == 5:
                step = 1
            else:
                delta = getattr(event, "delta", 0)
                if not delta:
                    return None
                step = -1 if delta > 0 else 1
            self.canvas.yview_scroll(step * 3, "units")
            return "break"
        except Exception:
            return None

    def _on_inner_configure(self, event=None):
        self._schedule_scroll_update()

    def _schedule_scroll_update(self):
        if self._scroll_update_pending:
            return
        self._scroll_update_pending = True
        try:
            self.after_idle(self._update_scrollregion)
        except Exception:
            self._scroll_update_pending = False

    def _update_scrollregion(self):
        self._scroll_update_pending = False
        try:
            if not self.canvas.winfo_exists():
                return
            width = max(1, self.canvas.winfo_width())
            viewport = max(1, self.canvas.winfo_height())
            content = max(self.inner.winfo_reqheight(),
                          self.inner.winfo_height())
            if content <= viewport + 1:
                self.canvas.configure(scrollregion=(0, 0, width, viewport))
                self.canvas.yview_moveto(0)
                if self.scroll.winfo_manager():
                    self.scroll.pack_forget()
            else:
                if not self.scroll.winfo_manager():
                    self.scroll.pack(side="right", fill="y")
                self.canvas.configure(scrollregion=(0, 0, width, content))
        except Exception:
            pass

    def _on_canvas_configure(self, event):
        width = max(40, event.width)
        self._width = width
        try:
            self.canvas.itemconfigure(self.window, width=width)
        except Exception:
            pass
        self._apply_width()
        self._schedule_fit_all()
        self._schedule_scroll_update()

    def _apply_width(self):
        width = self._width or self.canvas.winfo_width()
        if width <= 10:
            return
        available = max(80, width - 2 * self.pad - 6)
        for label, inset in self._wrapped:
            try:
                label.configure(wraplength=max(60, available - inset))
            except Exception:
                pass
        for label, columns in self._cells:
            try:
                label.configure(wraplength=max(44, int(available / max(1, columns)) - 22))
            except Exception:
                pass

    def _schedule_fit_all(self):
        for text in list(self._texts):
            text._schedule_fit()

    # ---------- Содержимое ----------

    def _clear(self):
        for child in list(self.inner.winfo_children()):
            try:
                child.destroy()
            except Exception:
                pass
        self._texts = []
        self._wrapped = []
        self._cells = []
        self._tables = []
        try:
            self.canvas.yview_moveto(0)
        except Exception:
            pass

    def _add_wrapped(self, text, font, color, top=0, bottom=4, inset=0, **kwargs):
        kwargs.setdefault("justify", "left")
        kwargs.setdefault("anchor", "w")
        label = tk.Label(
            self.inner,
            text=text,
            font=font,
            bg=theme.PAGE_LIGHT,
            fg=color,
            wraplength=360,
            **kwargs,
        )
        label.pack(fill="x", padx=(self.pad + inset, self.pad), pady=(top, bottom))
        self._wrapped.append((label, inset))
        return label

    def _add_text(self, runs, top=0, bottom=8, inset=0):
        widget = WrappedText(
            self.inner, runs,
            on_creature=self._on_creature,
            on_bestiary=self._on_bestiary,
            on_spell=self._on_spell,
            on_item=self._on_item,
        )
        widget.pack(fill="x", padx=(self.pad + inset, self.pad), pady=(top, bottom))
        self._texts.append(widget)
        return widget

    def _unbind_copy(self, event=None):
        if event is not None and event.widget is not self:
            return
        try:
            self._copy_bind_root.unbind(
                "<Control-KeyPress>", self._copy_bind_id
            )
        except Exception:
            pass

    def _copy_selected_text(self, event):
        """Запасной путь: копирует выделение, даже если фокус не в Text."""
        for text in list(self._texts):
            try:
                if text.winfo_exists() and text.tag_ranges("sel"):
                    result = text._on_control_key(event)
                    if result == "break":
                        return result
            except Exception:
                pass
        return None

    def set_creature_handler(self, handler):
        """Обработчик клика по имени призванного существа."""
        self._on_creature = handler

    def set_bestiary_handler(self, handler):
        """Обработчик клика по ссылке на Бестиарий с фильтрами."""
        self._on_bestiary = handler

    def set_spell_handler(self, handler):
        """Обработчик клика по ссылке на заклинание."""
        self._on_spell = handler

    def set_item_handler(self, handler):
        """Обработчик клика по ссылке на магический предмет."""
        self._on_item = handler

    def set_message(self, text):
        self._message = str(text or "")
        self._title = ""
        self._blocks = []
        self._clear()
        if self._message:
            lowered = self._message.lower()
            error = any(word in lowered for word in (
                "не удалось", "ошиб", "соединен", "нет сети", "недоступ"))
            icon_name = "cloud_off" if error else "book"
            icon = theme.icon_photo(
                self.inner, icon_name, 34,
                "danger" if error else "gold_dark")
            if icon is not None:
                tk.Label(
                    self.inner, image=icon, bg=theme.PAGE_LIGHT,
                ).pack(pady=(18, 6))
            self._add_wrapped(
                self._message, theme.FONT_SUBTITLE, theme.INK_SOFT,
                top=2, bottom=14, justify="center", anchor="center",
            )
        self._apply_width()
        self._bind_wheel()
        self._schedule_scroll_update()

    def set_blocks(self, title, blocks):
        self._message = ""
        self._title = str(title or "")
        self._blocks = list(blocks or [])
        self._clear()
        if self._title:
            self._add_wrapped(
                "ИЗ КНИГИ ЗАКЛИНАНИЙ", theme.FONT_EYEBROW,
                theme.INK_SOFT, top=12, bottom=2,
            )
            title_label = self._add_wrapped(
                self._title, theme.FONT_NAME, theme.ACCENT_DARK,
                top=0, bottom=4,
            )
            if title_label is not None:
                line = tk.Frame(self.inner, bg=theme.GOLD, height=1)
                line.pack(fill="x", padx=self.pad, pady=(0, 10))
        for block in self._blocks:
            if not isinstance(block, dict):
                continue
            kind = block.get("type")
            if kind == BLOCK_HEAD:
                self._add_wrapped(
                    "".join(run.get("text", "") for run in block.get("runs") or []),
                    FONT_HEAD_LINE,
                    theme.INK_SOFT,
                    top=0,
                    bottom=8,
                )
            elif kind == BLOCK_PARAM:
                label = list(block.get("label") or [])
                value = list(block.get("value") or [])
                runs = label + ([{"text": " "}] if label and value else []) + value
                self._add_text(runs, top=0, bottom=2)
            elif kind == BLOCK_PARAGRAPH:
                self._add_text(block.get("runs") or [], top=0, bottom=8)
            elif kind == BLOCK_HEADING:
                self._add_wrapped(
                    str(block.get("text") or ""),
                    FONT_SECTION,
                    theme.ACCENT_DARK,
                    top=12,
                    bottom=2,
                )
                rule = tk.Frame(self.inner, bg=theme.GOLD, height=1)
                rule.pack(fill="x", padx=self.pad, pady=(0, 7))
            elif kind == BLOCK_LIST:
                for item in block.get("items") or []:
                    runs = [{"text": "•   "}] + list(item or [])
                    self._add_text(runs, top=0, bottom=4, inset=12)
            elif kind == BLOCK_TABLE:
                self._add_table(block.get("rows") or [], bool(block.get("header")))
        self._apply_width()
        self._bind_wheel()
        self._schedule_scroll_update()

    def _add_table(self, rows, header):
        rows = [row for row in rows if isinstance(row, list)]
        if not rows:
            return
        columns = max(len(row) for row in rows)
        frame = tk.Frame(self.inner, bg=theme.GOLD_DARK, padx=1, pady=1)
        for column in range(columns):
            frame.grid_columnconfigure(column, weight=1, uniform="dnd")

        centered = []
        for column in range(columns):
            body = [row[column] for row in rows[1:] if column < len(row)]
            centered.append(bool(body) and all(len(cell) <= 4 for cell in body))

        for row_index, row in enumerate(rows):
            is_header = header and row_index == 0
            for column in range(columns):
                value = str(row[column]) if column < len(row) else ""
                if is_header:
                    background = theme.ACCENT_DARK
                    font = FONT_TABLE_BOLD
                    anchor = "center" if centered[column] else "w"
                else:
                    background = theme.PAGE_LIGHT if row_index % 2 else theme.PAGE_ALT
                    font = FONT_TABLE
                    anchor = "center" if centered[column] else "w"
                cell = tk.Label(
                    frame,
                    text=value,
                    font=font,
                    bg=background,
                    fg=theme.SELECT_FG if is_header else theme.INK,
                    justify="center" if anchor == "center" else "left",
                    anchor=anchor,
                    wraplength=150,
                    padx=8,
                    pady=4,
                )
                cell.grid(
                    row=row_index,
                    column=column,
                    sticky="nsew",
                    padx=(1 if column else 0, 0),
                    pady=(1 if row_index else 0, 0),
                )
                self._cells.append((cell, columns))
        frame.pack(fill="x", padx=self.pad, pady=(2, 12))
        self._tables.append(frame)

    # ---------- Для тестов ----------

    def get_plain_text(self):
        if self._message:
            return self._message
        parts = []
        if self._title:
            parts.append(self._title)
        parts.append(blocks_to_text(self._blocks))
        return "\n".join(part for part in parts if part)

    def get_blocks(self):
        return list(self._blocks)
