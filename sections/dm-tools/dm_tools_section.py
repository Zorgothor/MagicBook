"""Раздел «Инструменты Мастера».

Пока пустой: раздел существует отдельно от Книги заклинаний, со своей
папкой и точкой входа. Наполнение появится позже.
"""

import tkinter as tk

import theme

TITLE = "Инструменты Мастера"
EMPTY_TEXT = "Раздел пока пуст."


def build(parent):
    """Создаёт страницу раздела внутри переданного контейнера."""
    cover, page = theme.book_page(parent)
    tk.Label(
        page, text=TITLE, font=theme.FONT_TITLE,
        bg=theme.PAGE, fg=theme.ACCENT_DARK
    ).pack(pady=(30, 4))
    theme.ornament(page).pack(pady=(2, 2))
    theme.hline(page)
    tk.Label(
        page, text=EMPTY_TEXT, font=theme.FONT_SUBTITLE,
        bg=theme.PAGE, fg=theme.INK_SOFT
    ).pack(expand=True)
    return cover
