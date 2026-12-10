"""Оформление MagicBook: гримуар для современного мастера.

Палитра вдохновлена тёплой бумагой, телячьей кожей и латунью старых
книг. Все размеры, шрифты и цвета собраны здесь, чтобы разделы не
расходились по стилю.
"""

import base64
import ctypes
import os
import sys
import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

try:
    import icons as _icons
except Exception:  # pragma: no cover - иконки не критичны для логики
    _icons = None

# ---------- Палитра ----------
COVER = "#201811"
COVER_DARK = "#120d08"
COVER_MID = "#2b2118"
COVER_LIGHT = "#3a2c20"
GOLD = "#c9a45c"
GOLD_LIGHT = "#e7d09a"
GOLD_DARK = "#8c6b3a"
PAGE = "#efe2c6"
PAGE_LIGHT = "#f9f1de"
PAGE_ALT = "#f3e7cd"
PAGE_DEEP = "#e3cfa7"
PAGE_EDGE = "#d3ba8b"
INK = "#2b2016"
INK_SOFT = "#6f5a40"
INK_FAINT = "#937d60"
ACCENT = "#7c2a24"
ACCENT_DARK = "#521814"
ACCENT_LIGHT = "#a64a3b"
SELECT_BG = "#6d241f"
SELECT_FG = "#fbf1dc"
SHADOW = "#0b0704"
MOSS = "#516b45"
DANGER = "#8f2f26"
WARNING = "#a06a24"

# Иконка книги (PNG 64x64 в base64)
ICON_BASE64 = (
    "iVBORw0KGgoAAAANSUhEUgAAAEAAAABACAYAAACqaXHeAAABx0lEQVR4nO2bsU7DMBCGf5+88Q5ILAgJCZgYOvcBGJg68QAs3VCHUjJUbF14hk48QucO3SuxIfUd2JBAASzRyHFCqaNz/nxbYufU/3cuV1k+gBxTNaF3eviBhFmuN0GNpq3C6xph2i68yghTR/xsco0UGU6eK00wIQNSFV5lhNeAXkB8mZPaCWlwJhifAb4Hj97etwK8Htit65urY2jk/OLMa4IzwIZyv0y8u1c0YXD7CE3Mn+6+NPhSOde8XG+MFAfc5JB4R2hME06LzwgJPVhHYComlCEgR0COgBwBOQJybMzg0/EDmmKU3eszYLTjj2oSATkCcgTkCMgRKGcxz7jL4OWJqRWnlWVw8bP6uQn9wRiUKRAbQSK5H+tbYKGMkFA3ts90sFDCX1Z4n0ZYKMGJqWNEMm/A9B9lMP/yF1m9fG9erzxxW10G3ar3QVQFmkKgGJfrsf4EqTegCQTKibn6SRgQGxszeLcpmnWbouoRkCMgR0COgBwbM3hXBrOuDKpHQI6AHAE5AnIE5AjIEZAjocHiafBd5yRlwLBwsjokMBXxxRPwvzHsDRPG3aBvmQF701QOfdsc2Bsn22xE7dZZtuZpsPMJJZnHV4A1yMkAAAAASUVORK5CYII="
)

# ---------- Шрифты ----------
_DISPLAY = "Philosopher"
_BODY = "PT Serif"
_FONTS_REGISTERED = False


def _register_fonts():
    """Подключает Philosopher и PT Serif из assets/fonts.

    На Windows шрифты регистрируются приватно для процесса: пользователю
    не нужно ничего устанавливать. Если файлов нет, Tk аккуратно
    откатится на Georgia/Palatino.
    """
    global _FONTS_REGISTERED
    if _FONTS_REGISTERED or os.name != "nt":
        return
    base = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    folder = os.path.join(base, "assets", "fonts")
    files = (
        "Philosopher-Regular.ttf", "Philosopher-Bold.ttf",
        "Philosopher-Italic.ttf", "PT_Serif-Web-Regular.ttf",
        "PT_Serif-Web-Bold.ttf", "PT_Serif-Web-Italic.ttf",
    )
    added = 0
    for name in files:
        path = os.path.join(folder, name)
        if not os.path.exists(path):
            continue
        try:
            added += int(ctypes.windll.gdi32.AddFontResourceExW(
                path, 0x10, 0) or 0)
        except Exception:
            pass
    _FONTS_REGISTERED = added > 0


_register_fonts()
_HAS_FONTS = _FONTS_REGISTERED

FONT_DISPLAY = (_DISPLAY if _HAS_FONTS else "Georgia", 30, "bold")
FONT_TITLE = (_DISPLAY if _HAS_FONTS else "Georgia", 27, "bold")
FONT_NAME = (_DISPLAY if _HAS_FONTS else "Georgia", 21, "bold")
FONT_HEADING = (_DISPLAY if _HAS_FONTS else "Georgia", 16, "bold")
FONT_CARD = (_BODY if _HAS_FONTS else "Georgia", 13, "bold")
FONT_SUBTITLE = (_BODY if _HAS_FONTS else "Georgia", 11, "italic")
FONT_BODY = (_BODY if _HAS_FONTS else "Georgia", 11)
FONT_SMALL = (_BODY if _HAS_FONTS else "Georgia", 10)
FONT_TINY = (_BODY if _HAS_FONTS else "Georgia", 9)
FONT_BUTTON = (_BODY if _HAS_FONTS else "Georgia", 10, "bold")
FONT_ENTRY = (_BODY if _HAS_FONTS else "Georgia", 12)
FONT_NAV = (_BODY if _HAS_FONTS else "Georgia", 10, "bold")
FONT_EYEBROW = (_BODY if _HAS_FONTS else "Georgia", 9, "bold")
FONT_NUM = (_BODY if _HAS_FONTS else "Georgia", 11, "bold")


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
    """Включает системный DPI-awareness до создания окна Tk."""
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


# ---------- Иконки ----------
_ICON_CACHE = {}
_ICON_COLORS = {
    "ink": INK, "soft": INK_SOFT, "faint": INK_FAINT,
    "gold": GOLD, "gold_light": GOLD_LIGHT, "gold_dark": GOLD_DARK,
    "light": SELECT_FG, "accent": ACCENT, "danger": DANGER,
    "moss": MOSS, "warning": WARNING,
}


def icon_photo(master, name, size=18, color=INK):
    """Возвращает Tk-фото иконки в нужном размере и цвете."""
    if _icons is None:
        return None
    color = _ICON_COLORS.get(color, color)
    px = max(10, scaled(master, size))
    key = (id(master.tk), name, px, color)
    photo = _ICON_CACHE.get(key)
    if photo is None:
        try:
            data = _icons.png(name, px, color)
            photo = tk.PhotoImage(master=master, data=data)
        except Exception:
            return None
        _ICON_CACHE[key] = photo
    return photo


