"""Тематические модальные окна MagicBook."""

import tkinter as tk

from .tokens import *
from .widgets import *
from . import motion


def _modal_window(master, title):
    """Общая рамка тематического модального окна."""
    top = tk.Toplevel(master)
    motion.prepare_window(top)
    top.protocol("WM_DELETE_WINDOW", lambda: motion.close_window(top))
    top.title(title)
    top.configure(bg=COVER_DARK)
    top.transient(master.winfo_toplevel())
    top.resizable(False, False)
    top.bind("<Escape>", lambda event: motion.close_window(top))
    cover, page = book_page(top)
    head = tk.Frame(page, bg=PAGE)
    head.pack(fill="x", padx=24, pady=(16, 2))
    head.grid_columnconfigure(0, weight=1)
    head_text = tk.Frame(head, bg=PAGE)
    head_text.grid(row=0, column=0, sticky="w")
    eyebrow(head_text, "MagicBook", bg=PAGE, color=GOLD_DARK).pack(anchor="w")
    tk.Label(
        head_text, text=title, font=FONT_HEADING, bg=PAGE,
        fg=ACCENT_DARK, anchor="w",
    ).pack(anchor="w")
    IconButton(
        head, icon="close", tooltip="Закрыть", label="✕",
        command=lambda: motion.close_window(top), size=16, bg=PAGE,
        activebackground=PAGE_DEEP, highlightbackground=PAGE, fg=ACCENT,
    ).grid(row=0, column=1, sticky="e")
    hline(page, padx=24, pady=(6, 10))
    return top, page


def _place_modal(top, master, width):
    top.update_idletasks()
    width = scaled(top, width)
    height = max(scaled(top, 220), top.winfo_reqheight())
    screen_w = top.winfo_screenwidth()
    screen_h = top.winfo_screenheight()
    height = min(height, max(220, screen_h - 80))
    x = max(0, min(
        master.winfo_rootx() + (master.winfo_width() - width) // 2,
        screen_w - width))
    y = max(0, min(
        master.winfo_rooty() + (master.winfo_height() - height) // 2,
        screen_h - height))
    top.geometry("{}x{}+{}+{}".format(width, height, x, y))
    try:
        top.grab_set()
    except Exception:
        pass


def limit_entry(entry, max_length=64):
    """Не даёт ввести или вставить больше max_length символов."""
    try:
        variable = tk.StringVar(master=entry, value=entry.get())
        entry.configure(textvariable=variable)
        entry._limit_var = variable

        def trim(*args):
            value = variable.get()
            if len(value) > max_length:
                variable.set(value[:max_length])

        variable.trace_add("write", trim)
    except Exception:
        pass
    return entry


def ask_string(master, title, label, initial="", confirm="Сохранить",
               allow_empty=False, max_length=64):
    """Тематический ввод строки вместо simpledialog."""
    result = {"value": None}
    top, page = _modal_window(master, title)
    eyebrow(page, label, bg=PAGE, color=INK_SOFT).pack(
        fill="x", padx=24, pady=(0, 4))
    entry = tk.Entry(
        page, font=FONT_BODY, bg=PAGE_LIGHT, fg=INK,
        relief="flat", highlightthickness=1,
        highlightbackground=GOLD_DARK, highlightcolor=GOLD,
        insertbackground=INK,
    )
    entry.pack(fill="x", padx=24, ipady=7)
    limit_entry(entry, max_length)
    entry.insert(0, str(initial or "")[:max_length])
    entry.focus_set()
    entry.select_range(0, "end")
    error = tk.Label(
        page, text="", font=FONT_TINY, bg=PAGE, fg=DANGER,
    )
    error.pack(anchor="w", padx=24, pady=(4, 0))

    def submit(event=None):
        value = entry.get().strip()
        if not value and not allow_empty:
            error.configure(text="Введите значение.")
            top.bell()
            return
        result["value"] = value
        motion.close_window(top)

    entry.bind("<Return>", submit)
    buttons = tk.Frame(page, bg=PAGE)
    buttons.pack(fill="x", padx=24, pady=(10, 16))
    GhostButton(
        buttons, text="Отмена", command=lambda: motion.close_window(top),
        font=FONT_BUTTON, padx=12, pady=7,
    ).pack(side="right")
    BookButton(
        buttons, text=confirm, icon="check", command=submit,
        font=FONT_BUTTON, padx=12, pady=7,
    ).pack(side="right", padx=(0, 8))
    _place_modal(top, master, 440)
    top.wait_window()
    return result["value"]


def confirm(master, title, message, confirm_text="Удалить",
            cancel_text="Отмена"):
    """Тематическое подтверждение с переносом длинного текста."""
    result = {"value": False}
    top, page = _modal_window(master, title)
    tk.Label(
        page, text=message, font=FONT_BODY, bg=PAGE, fg=INK,
        justify="left", anchor="w",
        wraplength=scaled(top, 320),
    ).pack(fill="x", padx=24, pady=(0, 14))

    def yes():
        result["value"] = True
        motion.close_window(top)

    buttons = tk.Frame(page, bg=PAGE)
    buttons.pack(fill="x", padx=24, pady=(0, 16))
    GhostButton(
        buttons, text=cancel_text, command=lambda: motion.close_window(top),
        font=FONT_BUTTON, padx=14, pady=7,
    ).pack(side="right")
    BookButton(
        buttons, text=confirm_text, icon="trash", command=yes,
        font=FONT_BUTTON, padx=14, pady=7,
    ).pack(side="right", padx=(0, 8))
    _place_modal(top, master, 460)
    top.wait_window()
    return result["value"]


def alert(master, title, message, confirm_text="Понятно"):
    top, page = _modal_window(master, title)
    tk.Label(
        page, text=message, font=FONT_BODY, bg=PAGE, fg=INK,
        justify="left", anchor="w",
        wraplength=scaled(top, 320),
    ).pack(fill="x", padx=24, pady=(0, 14))
    BookButton(
        page, text=confirm_text, icon="check", command=lambda: motion.close_window(top),
        font=FONT_BUTTON, padx=14, pady=7,
    ).pack(fill="x", padx=24, pady=(0, 16))
    _place_modal(top, master, 460)
    top.wait_window()


