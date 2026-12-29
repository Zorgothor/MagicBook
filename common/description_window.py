"""Окно полного описания заклинания по ссылке (общий виджет карточек)."""

import queue
import threading
import tkinter as tk

import theme
from description_view import DescriptionView
from net import CONNECTION_ERROR_TEXT


def open_spell_window(master, path, name="Заклинание", on_spell=None,
                      on_creature=None, on_bestiary=None, on_item=None,
                      eyebrow="Заклинание"):
    """Открывает окно с описанием заклинания по пути dnd.su."""
    top = tk.Toplevel(master)
    theme.prepare_window(top)
    top.title(str(name or "Заклинание"))
    top.geometry(theme.fit_geometry(top, 820, 700))
    top.configure(bg=theme.COVER_DARK)
    top.transient(master)
    top.bind("<Escape>", lambda event: theme.close_window(top))
    cover, page = theme.book_page(top)
    head = tk.Frame(page, bg=theme.PAGE)
    head.pack(fill="x", padx=28, pady=(16, 2))
    head.grid_columnconfigure(0, weight=1)
    head_text = tk.Frame(head, bg=theme.PAGE)
    head_text.grid(row=0, column=0, sticky="w")
    theme.eyebrow(
        head_text, eyebrow, bg=theme.PAGE, color=theme.INK_SOFT,
    ).pack(anchor="w")
    tk.Label(
        head_text, text=str(name or "Заклинание"),
        font=theme.FONT_NAME, bg=theme.PAGE,
        fg=theme.ACCENT_DARK, anchor="w",
    ).pack(anchor="w")
    theme.IconButton(
        head, icon="close", tooltip="Закрыть", label="✕",
        command=lambda: theme.close_window(top), size=17, bg=theme.PAGE,
        activebackground=theme.PAGE_DEEP, highlightbackground=theme.PAGE,
        fg=theme.ACCENT,
    ).grid(row=0, column=1, sticky="e")
    theme.hline(page, padx=28, pady=(8, 6))
    view = DescriptionView(page)
    view.set_spell_handler(on_spell)
    view.set_creature_handler(on_creature)
    if on_bestiary is not None:
        view.set_bestiary_handler(on_bestiary)
    if on_item is not None:
        view.set_item_handler(on_item)
    view.pack(fill="both", expand=True, padx=28, pady=(0, 16))
    view.set_message("Загрузка описания…")
    try:
        top.grab_set()
    except Exception:
        pass

    result = queue.Queue()

    def worker():
        from dnd_api import fetch_spell_description
        try:
            ok, blocks = fetch_spell_description(path)
        except Exception:
            ok, blocks = False, []
        result.put((ok, blocks))

    threading.Thread(target=worker, daemon=True).start()

    def poll():
        try:
            ok, blocks = result.get_nowait()
        except queue.Empty:
            try:
                if top.winfo_exists():
                    top.after(200, poll)
            except Exception:
                pass
            return
        try:
            if not top.winfo_exists():
                return
        except Exception:
            return
        if ok and blocks:
            view.set_blocks("", blocks)
        else:
            view.set_message(CONNECTION_ERROR_TEXT)

    top.after(200, poll)
    return top
