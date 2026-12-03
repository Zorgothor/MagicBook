"""Оформление MagicBook «под старую книгу заклинаний»."""

import ctypes
import os
import tkinter as tk
from tkinter import ttk

# ---------- Палитра ----------
COVER = "#3a2b1e"
COVER_DARK = "#241a12"
GOLD = "#c9ab72"
GOLD_DARK = "#9a7b44"
PAGE = "#f4e7cc"
PAGE_LIGHT = "#fbf3e1"
PAGE_ALT = "#f7eedb"
PAGE_DEEP = "#e9d8b4"
INK = "#3a2a1a"
INK_SOFT = "#7a654d"
ACCENT = "#7c2f27"
ACCENT_DARK = "#5b201a"
SELECT_BG = "#7c2f27"
SELECT_FG = "#fbf1dd"

# Иконка книги (PNG 64x64 в base64)
ICON_BASE64 = (
    "iVBORw0KGgoAAAANSUhEUgAAAEAAAABACAYAAACqaXHeAAABx0lEQVR4nO2bsU7DMBCGf5+88Q5ILAgJCZgYOvcBGJg68QAs3VCHUjJUbF14hk48QucO3SuxIfUd2JBAASzRyHFCqaNz/nxbYufU/3cuV1k+gBxTNaF3eviBhFmuN0GNpq3C6xph2i68yghTR/xsco0UGU6eK00wIQNSFV5lhNeAXkB8mZPaCWlwJhifAb4Hj97etwK8Htit65urY2jk/OLMa4IzwIZyv0y8u1c0YXD7CE3Mn+6+NPhSOde8XG+MFAfc5JB4R2hME06LzwgJPVhHYComlCEgR0COgBwBOQJybMzg0/EDmmKU3eszYLTjj2oSATkCcgTkCMgRKGcxz7jL4OWJqRWnlWVw8bP6uQn9wRiUKRAbQSK5H+tbYKGMkFA3ts90sFDCX1Z4n0ZYKMGJqWNEMm/A9B9lMP/yF1m9fG9erzxxW10G3ar3QVQFmkKgGJfrsf4EqTegCQTKibn6SRgQGxszeLcpmnWbouoRkCMgR0COgBwbM3hXBrOuDKpHQI6AHAE5AnIE5AjIEZAjocHiafBd5yRlwLBwsjokMBXxxRPwvzHsDRPG3aBvmQF701QOfdsc2Bsn22xE7dZZtuZpsPMJJZnHV4A1yMkAAAAASUVORK5CYII="
)

# ---------- Шрифты ----------
FONT_TITLE = ("Georgia", 24, "bold")
FONT_NAME = ("Georgia", 20, "bold")
FONT_HEADING = ("Georgia", 15, "bold")
FONT_CARD = ("Georgia", 13, "bold")
FONT_SUBTITLE = ("Georgia", 11, "italic")
FONT_BODY = ("Georgia", 11)
FONT_SMALL = ("Georgia", 10)
FONT_TINY = ("Georgia", 9, "italic")
FONT_BUTTON = ("Georgia", 11, "bold")
FONT_ENTRY = ("Georgia", 12)


def _clamp(value):
    return max(0, min(255, int(value)))


def _mix(color_a, color_b, amount):
    a = color_a.lstrip("#")
    b = color_b.lstrip("#")
    pa = [int(a[i:i + 2], 16) for i in (0, 2, 4)]
    pb = [int(b[i:i + 2], 16) for i in (0, 2, 4)]
    mixed = [_clamp(pa[i] + (pb[i] - pa[i]) * amount) for i in range(3)]
    return "#{:02x}{:02x}{:02x}".format(*mixed)


def lighten(color, amount=0.10):
    return _mix(color, "#ffffff", amount)


def darken(color, amount=0.10):
    return _mix(color, "#000000", amount)


def enable_windows_dpi_awareness():
    """Включает системный DPI-awareness до создания окна Tk.

    Без этого Windows растягивает готовое окно как картинку при
    масштабе 125/150/200%, и текст становится размытым.
    """
    if os.name != "nt":
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
        return
    except Exception:
        pass
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass


def dpi_scale(master):
    """Физический масштаб интерфейса относительно 96 DPI."""
    try:
        return max(1.0, float(master.winfo_fpixels("1i")) / 96.0)
    except Exception:
        return 1.0


def scaled(master, value):
    """Пиксельный размер с учётом DPI."""
    return int(round(float(value) * dpi_scale(master)))


def fit_geometry(master, width, height, margin_x=80, margin_y=100):
    """Размер окна с учётом DPI и доступного экрана."""
    max_width = max(320, int(master.winfo_screenwidth()) - margin_x)
    max_height = max(240, int(master.winfo_screenheight()) - margin_y)
    return "{}x{}".format(
        min(scaled(master, width), max_width),
        min(scaled(master, height), max_height),
    )


def configure_root(root):
    root.configure(bg=COVER)
    root.option_add("*Font", FONT_BODY)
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
        arrowsize=14,
    )
    style.map(
        "Book.Vertical.TScrollbar",
        background=[("active", GOLD)],
        arrowcolor=[("active", INK)],
    )


def book_page(master):
    """Создаёт кожаный переплёт с золотой рамкой и пергаментной страницей."""
    cover = tk.Frame(master, bg=COVER)
    cover.pack(fill="both", expand=True)
    outer = tk.Frame(cover, bg=GOLD_DARK)
    outer.pack(fill="both", expand=True, padx=10, pady=10)
    middle = tk.Frame(outer, bg=GOLD)
    middle.pack(fill="both", expand=True, padx=1, pady=1)
    page = tk.Frame(middle, bg=PAGE)
    page.pack(fill="both", expand=True, padx=2, pady=2)
    return cover, page


def hline(master, color=GOLD, padx=18, pady=6):
    line = tk.Frame(master, bg=color, height=1)
    line.pack(fill="x", padx=padx, pady=pady)
    return line


def ornament(master, text="✦   ✦   ✦", bg=PAGE):
    return tk.Label(master, text=text, font=FONT_SMALL, bg=bg, fg=GOLD_DARK)


class BookButton(tk.Button):
    """Плоская кнопка в стиле книжного переплёта с подсветкой при наведении."""

    def __init__(self, master, **kwargs):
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
        kwargs.setdefault("highlightthickness", 0)
        self._base_bg = kwargs["bg"]
        super().__init__(master, **kwargs)
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)

    def _on_enter(self, event=None):
        try:
            self.configure(bg=lighten(self._base_bg, 0.12))
        except Exception:
            pass

    def _on_leave(self, event=None):
        try:
            self.configure(bg=self._base_bg)
        except Exception:
            pass


class GhostButton(BookButton):
    """Второстепенная кнопка: тёмный текст на светлом пергаменте."""

    def __init__(self, master, **kwargs):
        kwargs.setdefault("bg", PAGE_DEEP)
        kwargs.setdefault("fg", INK)
        kwargs.setdefault("activebackground", PAGE_DEEP)
        kwargs.setdefault("activeforeground", INK)
        kwargs.setdefault("font", FONT_SMALL)
        kwargs.setdefault("padx", 12)
        kwargs.setdefault("pady", 6)
        super().__init__(master, **kwargs)


class ToggleChip(tk.Label):
    """Кликабельная фишка фильтра."""

    def __init__(self, master, text, variable, command=None, **kwargs):
        kwargs.setdefault("font", FONT_SMALL)
        kwargs.setdefault("padx", 12)
        kwargs.setdefault("pady", 5)
        super().__init__(
            master,
            text=text,
            bd=0,
            cursor="hand2",
            highlightthickness=1,
            highlightbackground=GOLD_DARK,
            **kwargs,
        )
        self._variable = variable
        self._command = command
        self._hover = False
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
                self.configure(bg=ACCENT, fg=SELECT_FG, highlightbackground=ACCENT_DARK)
            else:
                bg = lighten(PAGE_DEEP, 0.35) if self._hover else PAGE_DEEP
                self.configure(bg=bg, fg=INK, highlightbackground=GOLD_DARK)
        except Exception:
            pass


class CharacterCard(tk.Frame):
    """Карточка персонажа на главной «полке»."""

    def __init__(self, master, name, command):
        super().__init__(
            master,
            bg=PAGE_LIGHT,
            highlightbackground=GOLD_DARK,
            highlightthickness=1,
            cursor="hand2",
        )
        self._name = name
        self._command = command
        self.configure(width=scaled(self, 250), height=scaled(self, 118))
        self.pack_propagate(False)
        self._inner = tk.Frame(self, bg=PAGE_LIGHT)
        self._inner.pack(fill="both", expand=True, padx=2, pady=2)
        self._title = tk.Label(
            self._inner, text=name, font=FONT_CARD, bg=PAGE_LIGHT, fg=INK, cursor="hand2",
            wraplength=scaled(self, 200), justify="center"
        )
        self._title.pack(padx=16, pady=(28, 4))
        self._hint = tk.Label(
            self._inner,
            text="открыть книгу  →",
            font=FONT_TINY,
            bg=PAGE_LIGHT,
            fg=INK_SOFT,
            cursor="hand2",
        )
        self._hint.pack(pady=(0, 0))
        for widget in (self, self._inner, self._title, self._hint):
            widget.bind("<Button-1>", self._click)
            widget.bind("<Enter>", self._enter)
            widget.bind("<Leave>", self._leave)

    def _click(self, event=None):
        self._command(self._name)

    def _enter(self, event=None):
        for widget in (self, self._inner, self._title, self._hint):
            widget.configure(bg=PAGE_DEEP)

    def _leave(self, event=None):
        for widget in (self, self._inner, self._title, self._hint):
            widget.configure(bg=PAGE_LIGHT)
