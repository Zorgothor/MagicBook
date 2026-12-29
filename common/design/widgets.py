"""Базовые книжные виджеты MagicBook."""

import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

from .tokens import *
from .tokens import _DISPLAY, _BODY


class Tooltip:
    """Простая подсказка для кнопок-иконок."""

    def __init__(self, widget, text):
        self.widget = widget
        self.text = str(text or "")
        self.tip = None
        self._after = None
        if not self.text:
            return
        widget.bind("<Enter>", self._schedule, add="+")
        widget.bind("<Leave>", self._hide, add="+")
        widget.bind("<ButtonPress>", self._hide, add="+")

    def _schedule(self, event=None):
        self._cancel()
        try:
            self._after = self.widget.after(480, self._show)
        except Exception:
            self._after = None

    def _cancel(self):
        if self._after is not None:
            try:
                self.widget.after_cancel(self._after)
            except Exception:
                pass
            self._after = None

    def _show(self):
        if self.tip is not None or not self.text:
            return
        try:
            x = self.widget.winfo_rootx() + self.widget.winfo_width() // 2
            y = self.widget.winfo_rooty() + self.widget.winfo_height() + 6
            tip = tk.Toplevel(self.widget)
            tip.wm_overrideredirect(True)
            tip.configure(bg=GOLD_DARK)
            label = tk.Label(
                tip, text=self.text, font=FONT_TINY,
                bg=COVER_DARK, fg=PAGE_LIGHT, padx=8, pady=4,
            )
            label.pack(padx=1, pady=1)
            tip.wm_geometry("+%d+%d" % (x, y))
            self.tip = tip
        except Exception:
            self.tip = None

    def _hide(self, event=None):
        self._cancel()
        tip = self.tip
        self.tip = None
        if tip is not None:
            try:
                tip.destroy()
            except Exception:
                pass


def configure_root(root):
    root.configure(bg=COVER_DARK)
    root.option_add("*Font", FONT_BODY)
    root.option_add("*TCombobox*Listbox.font", FONT_BODY)
    root.option_add("*TCombobox*Listbox.background", PAGE_LIGHT)
    root.option_add("*TCombobox*Listbox.foreground", INK)
    root.option_add("*TCombobox*Listbox.selectBackground", ACCENT)
    root.option_add("*TCombobox*Listbox.selectForeground", SELECT_FG)
    try:
        icon = tk.PhotoImage(data=ICON_BASE64)
        root.iconphoto(True, icon)
        root._book_icon = icon
    except Exception:
        pass
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except Exception:
        pass
    style.configure(
        "Book.Vertical.TScrollbar",
        background=GOLD_DARK,
        troughcolor=PAGE_DEEP,
        bordercolor=PAGE_DEEP,
        arrowcolor=PAGE,
        relief="flat",
        arrowsize=12,
        width=10,
    )
    style.map(
        "Book.Vertical.TScrollbar",
        background=[("active", GOLD)],
        arrowcolor=[("active", INK)],
    )
    style.configure(
        "Book.Horizontal.TScrollbar",
        background=GOLD_DARK,
        troughcolor=PAGE_DEEP,
        bordercolor=PAGE_DEEP,
        arrowcolor=PAGE,
        relief="flat",
        arrowsize=10,
        width=10,
    )
    style.map(
        "Book.Horizontal.TScrollbar",
        background=[("active", GOLD)],
        arrowcolor=[("active", INK)],
    )
    style.configure(
        "Book.TCombobox",
        fieldbackground=PAGE_LIGHT,
        background=PAGE_ALT,
        foreground=ACCENT_DARK,
        arrowcolor=GOLD_DARK,
        bordercolor=GOLD_DARK,
        lightcolor=GOLD_DARK,
        darkcolor=GOLD_DARK,
        padding=2,
    )
    style.map(
        "Book.TCombobox",
        fieldbackground=[("readonly", PAGE_LIGHT)],
        foreground=[("readonly", ACCENT_DARK)],
        selectbackground=[("readonly", PAGE_LIGHT)],
        selectforeground=[("readonly", ACCENT_DARK)],
    )


def _corner_ornament(parent, x, y, anchor, bg=PAGE):
    size = scaled(parent, 17)
    canvas = tk.Canvas(
        parent, width=size, height=size, bg=bg,
        highlightthickness=0, bd=0,
    )
    if anchor in ("ne", "se"):
        canvas.place(relx=1.0, x=-abs(x), y=y, anchor=anchor)
    else:
        canvas.place(x=x, y=y, anchor=anchor)
    pad = max(1, scaled(parent, 2))
    arm = max(4, size - pad * 2)
    w = max(1, scaled(parent, 1))
    # Уголок рисуется как две золотые линии с маленьким ромбом.
    if anchor in ("nw", "sw"):
        x1, x2 = pad, pad + arm
    else:
        x1, x2 = size - pad, size - pad - arm
    if anchor in ("nw", "ne"):
        y1, y2 = pad, pad + arm
    else:
        y1, y2 = size - pad, size - pad - arm
    canvas.create_line(x1, y1, x2, y1, fill=GOLD_DARK, width=w)
    canvas.create_line(x1, y1, x1, y2, fill=GOLD_DARK, width=w)
    canvas.create_line(
        x1 + (1 if anchor in ("nw", "sw") else -1) * scaled(parent, 3),
        y1 + (1 if anchor in ("nw", "ne") else -1) * scaled(parent, 3),
        x1 + (1 if anchor in ("nw", "sw") else -1) * scaled(parent, 5),
        y1 + (1 if anchor in ("nw", "ne") else -1) * scaled(parent, 5),
        fill=GOLD, width=w,
    )
    return canvas


def book_page(master):
    """Кожаный переплёт, золотые филиграни и пергаментная страница."""
    cover = tk.Frame(master, bg=COVER_DARK)
    cover.pack(fill="both", expand=True)
    shadow = tk.Frame(cover, bg=SHADOW)
    shadow.pack(fill="both", expand=True, padx=12, pady=10)
    outer = tk.Frame(shadow, bg=COVER)
    outer.pack(fill="both", expand=True, padx=1, pady=1)
    fillet = tk.Frame(outer, bg=GOLD_DARK)
    fillet.pack(fill="both", expand=True, padx=6, pady=6)
    inner_fillet = tk.Frame(fillet, bg=GOLD)
    inner_fillet.pack(fill="both", expand=True, padx=1, pady=1)
    leather = tk.Frame(inner_fillet, bg=COVER)
    leather.pack(fill="both", expand=True, padx=2, pady=2)

    body = tk.Frame(leather, bg=COVER)
    body.pack(fill="both", expand=True, padx=(9, 6), pady=6)

    spine = tk.Frame(body, bg=COVER_MID, width=scaled(master, 15))
    spine.pack(side="left", fill="y")
    spine.pack_propagate(False)
    for position in (0.10, 0.50, 0.90):
        band = tk.Frame(spine, bg=GOLD_DARK, height=max(1, scaled(master, 2)))
        band.place(relx=0.14, rely=position, relwidth=0.72, anchor="w")
    rivet = tk.Label(
        spine, text="◆", font=(_DISPLAY, 7),
        bg=COVER_MID, fg=GOLD_DARK,
    )
    rivet.place(relx=0.5, rely=0.34, anchor="center")

    paper_shell = tk.Frame(body, bg=PAGE_EDGE)
    paper_shell.pack(side="left", fill="both", expand=True, padx=(3, 0))
    keyline = tk.Frame(paper_shell, bg=GOLD_DARK)
    keyline.pack(fill="both", expand=True, padx=1, pady=1)
    page = tk.Frame(keyline, bg=PAGE)
    page.pack(fill="both", expand=True, padx=1, pady=1)

    _corner_ornament(page, scaled(master, 4), scaled(master, 4), "nw")
    _corner_ornament(page, scaled(master, 4), scaled(master, 4), "sw")
    _corner_ornament(page, -scaled(master, 4), scaled(master, 4), "ne")
    _corner_ornament(page, -scaled(master, 4), scaled(master, 4), "se")
    return cover, page


def hline(master, color=GOLD_DARK, padx=18, pady=6, thickness=1):
    line = tk.Frame(master, bg=color, height=max(1, thickness))
    line.pack(fill="x", padx=padx, pady=pady)
    return line


class Ornament(tk.Frame):
    """Тонкая книжная линейка с ромбом посередине."""

    def __init__(self, master, bg=PAGE, color=GOLD_DARK, width=260,
                 height=13):
        super().__init__(master, bg=bg, height=scaled(master, height))
        self.pack_propagate(False)
        self._color = color
        self._bg = bg
        self.canvas = tk.Canvas(
            self, bg=bg, highlightthickness=0, bd=0,
            height=scaled(master, height), width=scaled(master, width),
        )
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", self._draw)

    def _draw(self, event=None):
        canvas = self.canvas
        canvas.delete("all")
        width = max(10, canvas.winfo_width())
        height = max(4, canvas.winfo_height())
        mid = height / 2
        center = width / 2
        gap = scaled(self, 14)
        w = max(1, scaled(self, 1))
        canvas.create_line(6, mid, center - gap, mid,
                           fill=self._color, width=w)
        canvas.create_line(center + gap, mid, width - 6, mid,
                           fill=self._color, width=w)
        d = max(3, scaled(self, 4))
        canvas.create_polygon(
            center, mid - d, center + d, mid, center, mid + d,
            center - d, mid, outline=self._color, fill=self._bg, width=w,
        )
        dot = max(1, scaled(self, 1))
        for x in (center - gap - 4 * dot, center + gap + 4 * dot):
            canvas.create_oval(x - dot, mid - dot, x + dot, mid + dot,
                               outline="", fill=self._color)


def ornament(master, text="", bg=PAGE):
    widget = Ornament(master, bg=bg)
    widget.pack(fill="x", padx=18, pady=2)
    return widget


def eyebrow(master, text, bg=PAGE, color=GOLD_DARK):
    return tk.Label(
        master, text=str(text).upper(), font=FONT_EYEBROW,
        bg=bg, fg=color,
    )


def configure_magic_items_tree(master, rowheight=32):
    """Единый стиль таблиц магических предметов (каталог и персонаж)."""
    style = ttk.Style(master)
    style.configure(
        "MagicItems.Treeview",
        background=PAGE_LIGHT,
        fieldbackground=PAGE_LIGHT,
        foreground=INK,
        rowheight=scaled(master, rowheight),
        font=FONT_BODY,
        bordercolor=GOLD_DARK,
    )
    style.configure(
        "MagicItems.Treeview.Heading",
        background=ACCENT_DARK,
        foreground=SELECT_FG,
        font=FONT_TINY,
        relief="flat",
        padding=(8, 7),
    )
    style.map(
        "MagicItems.Treeview",
        background=[("selected", ACCENT)],
        foreground=[("selected", SELECT_FG)],
    )
    style.map(
        "MagicItems.Treeview.Heading",
        background=[("active", ACCENT)],
    )


class BookButton(tk.Button):
    """Главная кнопка: бордовый переплёт с золотой окантовкой."""

    def __init__(self, master, **kwargs):
        icon = kwargs.pop("icon", None)
        icon_color = kwargs.pop("icon_color", SELECT_FG)
        icon_size = kwargs.pop("icon_size", 16)
        kwargs.setdefault("font", FONT_BUTTON)
        kwargs.setdefault("bg", ACCENT)
        kwargs.setdefault("fg", SELECT_FG)
        kwargs.setdefault("activebackground", ACCENT_DARK)
        kwargs.setdefault("activeforeground", SELECT_FG)
        kwargs.setdefault("relief", "flat")
        kwargs.setdefault("bd", 0)
        kwargs.setdefault("padx", 18)
        kwargs.setdefault("pady", 9)
        kwargs.setdefault("cursor", "hand2")
        kwargs.setdefault("highlightthickness", 1)
        kwargs.setdefault("highlightbackground", GOLD_DARK)
        kwargs.setdefault("highlightcolor", GOLD)
        self._base_bg = kwargs["bg"]
        super().__init__(master, **kwargs)
        self._icon = None
        if icon:
            self._icon = icon_photo(master, icon, icon_size, icon_color)
            if self._icon is not None:
                self.configure(image=self._icon, compound="left")
                try:
                    self.configure(padx=max(10, int(kwargs["padx"]) - 3))
                except Exception:
                    pass
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)

    def _on_enter(self, event=None):
        try:
            self.configure(bg=lighten(self._base_bg, 0.10))
        except Exception:
            pass

    def _on_leave(self, event=None):
        try:
            self.configure(bg=self._base_bg)
        except Exception:
            pass


class GhostButton(BookButton):
    """Второстепенная кнопка на пергаменте."""

    def __init__(self, master, **kwargs):
        kwargs.setdefault("bg", PAGE_ALT)
        kwargs.setdefault("fg", INK)
        kwargs.setdefault("activebackground", PAGE_DEEP)
        kwargs.setdefault("activeforeground", INK)
        kwargs.setdefault("font", FONT_SMALL)
        kwargs.setdefault("padx", 12)
        kwargs.setdefault("pady", 6)
        kwargs.setdefault("highlightbackground", GOLD_DARK)
        kwargs.setdefault("icon_color", "accent")
        super().__init__(master, **kwargs)


class IconButton(BookButton):
    """Кнопка только с векторной иконкой и подсказкой."""

    def __init__(self, master, icon="gear", command=None, tooltip="",
                 label="", size=18, color=None, **kwargs):
        if color is None:
            color = kwargs.get("fg", INK)
        kwargs.setdefault("bg", PAGE_ALT)
        kwargs.setdefault("activebackground", PAGE_DEEP)
        kwargs.setdefault("highlightbackground", GOLD_DARK)
        kwargs.setdefault("highlightcolor", GOLD)
        kwargs.setdefault("padx", 5)
        kwargs.setdefault("pady", 4)
        kwargs.setdefault("takefocus", 0)
        if "text" not in kwargs:
            kwargs["text"] = label
        super().__init__(
            master, command=command, image=None,
            **kwargs
        )
        self._icon_name = icon
        self._icon_size = size
        self._icon_color = color
        self._icon_photo = icon_photo(master, icon, size, color)
        if self._icon_photo is not None:
            self.configure(image=self._icon_photo, compound="none")
        self._tooltip = Tooltip(self, tooltip)
        self.bind("<Button-1>", lambda event: self.focus_set(), add="+")


class ToggleChip(tk.Label):
    """Кликабельная фишка фильтра или книжная закладка."""

    def __init__(self, master, text, variable, command=None, icon=None,
                 icon_color="ink", active_icon_color="light", **kwargs):
        self._normal_bg = kwargs.pop("normal_bg", PAGE_DEEP)
        self._normal_fg = kwargs.pop("normal_fg", INK)
        self._hover_bg = kwargs.pop("hover_bg", lighten(PAGE_DEEP, 0.35))
        self._selected_bg = kwargs.pop("selected_bg", ACCENT)
        self._selected_fg = kwargs.pop("selected_fg", SELECT_FG)
        self._border = kwargs.pop("border", GOLD_DARK)
        self._selected_border = kwargs.pop("selected_border", ACCENT_DARK)
        self._icon_name = icon
        self._icon_color = icon_color
        self._active_icon_color = active_icon_color
        kwargs.setdefault("font", FONT_SMALL)
        kwargs.setdefault("padx", 12)
        kwargs.setdefault("pady", 5)
        kwargs.setdefault("bg", self._normal_bg)
        kwargs.setdefault("fg", self._normal_fg)
        super().__init__(
            master,
            text=text,
            bd=0,
            cursor="hand2",
            highlightthickness=1,
            highlightbackground=self._border,
            **kwargs,
        )
        self._variable = variable
        self._command = command
        self._hover = False
        self._icon_photo = None
        self._icon_photo_active = None
        if icon:
            self._icon_photo = icon_photo(
                master, icon, 17, icon_color)
            self._icon_photo_active = icon_photo(
                master, icon, 17, active_icon_color)
            if self._icon_photo is not None:
                self.configure(image=self._icon_photo, compound="left")
                try:
                    self.configure(padx=max(8, int(kwargs["padx"]) - 2))
                except Exception:
                    pass
        self.bind("<Button-1>", self._toggle)
        self.bind("<Enter>", self._enter)
        self.bind("<Leave>", self._leave)
        self._variable.trace_add("write", self._sync)
        self._sync()

    def _toggle(self, event=None):
        self._variable.set(not self._variable.get())
        if self._command:
            self._command()

    def _enter(self, event=None):
        self._hover = True
        self._sync()

    def _leave(self, event=None):
        self._hover = False
        self._sync()

    def _sync(self, *args):
        try:
            if not self.winfo_exists():
                return
            if self._variable.get():
                self.configure(
                    bg=self._selected_bg, fg=self._selected_fg,
                    highlightbackground=self._selected_border,
                )
                if self._icon_photo_active is not None:
                    self.configure(image=self._icon_photo_active)
            else:
                bg = self._hover_bg if self._hover else self._normal_bg
                self.configure(
                    bg=bg, fg=self._normal_fg,
                    highlightbackground=self._border,
                )
                if self._icon_photo is not None:
                    self.configure(image=self._icon_photo)
        except Exception:
            pass


class NavTab(ToggleChip):
    """Закладка раздела в верхней коже книги."""

    def __init__(self, master, text, variable, command=None, icon=None,
                 **kwargs):
        kwargs.setdefault("font", FONT_NAV)
        kwargs.setdefault("padx", 16)
        kwargs.setdefault("pady", 8)
        kwargs.setdefault("normal_bg", COVER)
        kwargs.setdefault("normal_fg", GOLD_LIGHT)
        kwargs.setdefault("hover_bg", COVER_MID)
        kwargs.setdefault("selected_bg", ACCENT)
        kwargs.setdefault("selected_fg", SELECT_FG)
        kwargs.setdefault("border", GOLD_DARK)
        kwargs.setdefault("selected_border", GOLD)
        kwargs.setdefault("icon_color", "gold")
        kwargs.setdefault("active_icon_color", "light")
        super().__init__(master, text, variable, command=command,
                         icon=icon, **kwargs)


class CharacterCard(tk.Frame):
    """Карточка персонажа на полке героев."""

    def __init__(self, master, name, command):
        super().__init__(
            master, bg=PAGE_DEEP,
            highlightthickness=0, bd=0, cursor="hand2",
        )
        self._name = name
        self._command = command
        width = scaled(self, 210)
        height = scaled(self, 132)
        self.configure(width=width, height=height)
        self.pack_propagate(False)
        self._inner = tk.Frame(self, bg=PAGE_LIGHT)
        self._inner.pack(fill="both", expand=True, padx=1, pady=1)
        bar = tk.Frame(self._inner, bg=ACCENT, width=scaled(self, 5))
        bar.pack(side="left", fill="y")
        self._content = tk.Frame(self._inner, bg=PAGE_LIGHT)
        self._content.pack(side="left", fill="both", expand=True,
                           padx=scaled(self, 15), pady=scaled(self, 12))
        top = tk.Frame(self._content, bg=PAGE_LIGHT)
        top.pack(fill="x")
        self._icon = tk.Label(
            top, image=icon_photo(self, "book", 24, "gold_dark"),
            bg=PAGE_LIGHT,
        )
        self._icon.pack(side="left")
        self._kicker = tk.Label(
            top, text="ФОЛИАНТ", font=FONT_EYEBROW,
            bg=PAGE_LIGHT, fg=INK_FAINT,
        )
        self._kicker.pack(side="right", pady=(scaled(self, 4), 0))
        title_font = tkfont.Font(
            family=FONT_CARD[0], size=FONT_CARD[1], weight="bold")
        title_text = self._fit_title(name, title_font, scaled(self, 160), 2)
        self._title = tk.Label(
            self._content, text=title_text, font=FONT_CARD,
            bg=PAGE_LIGHT, fg=INK, cursor="hand2",
            justify="left", anchor="nw", height=2,
        )
        self._title.pack(fill="x", pady=(scaled(self, 4), scaled(self, 2)))
        Tooltip(self._title, name)
        hint_row = tk.Frame(self._content, bg=PAGE_LIGHT)
        hint_row.pack(fill="x", side="bottom")
        self._hint = tk.Label(
            hint_row, text="Открыть книгу", font=FONT_TINY,
            bg=PAGE_LIGHT, fg=ACCENT, cursor="hand2",
        )
        self._hint.pack(side="left")
        self._arrow = tk.Label(
            hint_row, image=icon_photo(self, "arrow_right", 14, "accent"),
            bg=PAGE_LIGHT, cursor="hand2",
        )
        self._arrow.pack(side="left", padx=(scaled(self, 6), 0))
        self._bg_widgets = (self._inner, self._content, top, self._icon,
                            self._kicker, self._title, hint_row,
                            self._hint, self._arrow)
        self._all = (self,) + self._bg_widgets
        for widget in self._all:
            widget.bind("<Button-1>", self._click)
            widget.bind("<Enter>", self._enter)
            widget.bind("<Leave>", self._leave)

    @staticmethod
    def _fit_title(text, font, width, max_lines):
        """Укладывает имя в max_lines и добавляет … при обрезке."""
        words = str(text or "").split()
        if not words:
            return ""
        lines = []
        current = ""
        for word in words:
            candidate = word if not current else current + " " + word
            if font.measure(candidate) <= width:
                current = candidate
            else:
                if current:
                    lines.append(current)
                current = word
        if current:
            lines.append(current)
        if len(lines) <= max_lines:
            return "\n".join(lines)
        head = lines[:max_lines - 1]
        tail = lines[max_lines - 1]
        ellipsis = "…"
        while tail and font.measure(tail + ellipsis) > width:
            tail = tail[:-1]
        tail = tail.rstrip() + ellipsis
        return "\n".join(head + [tail])

    def _click(self, event=None):
        self._command(self._name)

    def _enter(self, event=None):
        self.configure(bg=GOLD)
        for widget in self._bg_widgets:
            try:
                widget.configure(bg=PAGE_ALT)
            except Exception:
                pass

    def _leave(self, event=None):
        self.configure(bg=PAGE_DEEP)
        for widget in self._bg_widgets:
            try:
                widget.configure(bg=PAGE_LIGHT)
            except Exception:
                pass
