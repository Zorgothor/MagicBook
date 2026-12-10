"""Единое окно характеристик существа.

Используется и Книгой заклинаний, и Бестиарием, чтобы не держать две
разные реализации карточки. Данные не сохраняются на диск, если
вызывающий код не передал свой on_loaded.
"""

import queue
import threading
import tkinter as tk

import bestiary_api
import theme
from dnd_api import fetch_spell_description
from description_view import DescriptionView


class CreatureWindow(tk.Toplevel):
    def __init__(self, master, path, name="Существо", blocks=None,
                 fetch=None, on_loaded=None, on_open_bestiary=None,
                 on_creature=None, on_close=None, on_error=None,
                 on_bestiary=None, on_add_to_scene=None):
        super().__init__(master)
        self.path = str(path or "").strip()
        self.current_name = str(name or "Существо")
        self.fetch = fetch or bestiary_api.fetch_creature_details
        self.on_loaded = on_loaded
        self.on_open_bestiary = on_open_bestiary
        self.on_creature = on_creature
        self.on_close = on_close
        self.on_error = on_error
        self.on_bestiary = on_bestiary
        self.on_add_to_scene = on_add_to_scene
        self._closed = False
        self._has_cached = bool(blocks)

        self.title(self.current_name)
        self.geometry(theme.fit_geometry(self, 820, 700))
        self.configure(bg=theme.COVER)
        self.transient(master)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.bind("<Escape>", lambda event: self.close())

        cover, page = theme.book_page(self)
        head = tk.Frame(page, bg=theme.PAGE)
        head.pack(fill="x", padx=28, pady=(16, 2))
        head.grid_columnconfigure(0, weight=1)
        head_text = tk.Frame(head, bg=theme.PAGE)
        head_text.grid(row=0, column=0, sticky="w")
        theme.eyebrow(
            head_text, "Статблок существа", bg=theme.PAGE,
            color=theme.INK_SOFT,
        ).pack(anchor="w")
        self.title_var = tk.StringVar(value=self.current_name)
        tk.Label(
            head_text, textvariable=self.title_var, font=theme.FONT_NAME,
            bg=theme.PAGE, fg=theme.ACCENT_DARK, anchor="w",
        ).pack(anchor="w")
        actions = tk.Frame(head, bg=theme.PAGE)
        actions.grid(row=0, column=1, sticky="e")
        theme.IconButton(
            actions, icon="close", tooltip="Закрыть", label="✕",
            command=self.close, size=17, bg=theme.PAGE,
            activebackground=theme.PAGE_DEEP, highlightbackground=theme.PAGE,
            fg=theme.ACCENT,
        ).pack(side="right")
        if callable(self.on_add_to_scene):
            theme.GhostButton(
                actions, text="В боевую сцену", icon="swords",
                command=self._add_to_scene,
                font=theme.FONT_TINY, padx=8, pady=4,
            ).pack(side="right", padx=(0, 6))
        if callable(self.on_open_bestiary):
            theme.GhostButton(
                actions, text="В бестиарии", icon="paw",
                command=self._open_in_bestiary,
                font=theme.FONT_TINY, padx=8, pady=4,
            ).pack(side="right", padx=(0, 6))
        theme.hline(page, padx=28, pady=(8, 6))

        self.view = DescriptionView(page)
        self.view.set_creature_handler(self._open_nested)
        self.view.set_bestiary_handler(self._open_bestiary_link)
        self.view.set_spell_handler(self._open_spell)
        self.view.pack(fill="both", expand=True, padx=28, pady=(0, 16))
        if blocks:
            self.view.set_blocks("", blocks)
        else:
            self.view.set_message("Загрузка характеристик…")
        try:
            self.grab_set()
        except Exception:
            pass
        self._load()

    def _load(self):
        if not self.path:
            self.view.set_message(bestiary_api.CONNECTION_ERROR_TEXT)
            return
        result = queue.Queue()

        def worker():
            try:
                ok, creature = self.fetch(self.path)
            except Exception:
                ok, creature = False, None
            result.put((ok, creature))

        threading.Thread(target=worker, daemon=True).start()

        def poll():
            try:
                ok, creature = result.get_nowait()
            except queue.Empty:
                try:
                    if not self._closed and self.winfo_exists():
                        self.after(200, poll)
                except Exception:
                    pass
                return
            try:
                if self._closed or not self.winfo_exists():
                    return
            except Exception:
                return
            if ok and creature:
                name = str(creature.get("name") or "Существо")
                self.current_name = name
                self.title_var.set(name)
                self.title(name)
                self.view.set_blocks("", creature.get("blocks") or [])
                if callable(self.on_loaded):
                    self.on_loaded(
                        name,
                        creature.get("link") or self.path,
                        creature.get("blocks") or [],
                    )
            elif not self._has_cached:
                self.view.set_message(bestiary_api.CONNECTION_ERROR_TEXT)
                if callable(self.on_error):
                    self.on_error()

        self.after(200, poll)

    def _open_nested(self, path):
        if callable(self.on_creature):
            self.on_creature(path)

    def _open_bestiary_link(self, href):
        self.close()
        if callable(self.on_bestiary):
            self.on_bestiary(href)

    def _add_to_scene(self):
        path = self.path
        name = self.current_name
        self.close()
        if callable(self.on_add_to_scene):
            self.on_add_to_scene(path, name)

    def _open_spell(self, path, name="Заклинание"):
        """Показывает описание заклинания поверх карточки существа."""
        key = str(path or "").strip()
        if not key:
            return
        top = tk.Toplevel(self)
        theme.prepare_window(top)
        top.title(str(name or "Заклинание"))
        top.geometry(theme.fit_geometry(top, 820, 700))
        top.configure(bg=theme.COVER_DARK)
        top.transient(self)
        top.bind("<Escape>", lambda event: theme.close_window(top))
        cover, page = theme.book_page(top)
        head = tk.Frame(page, bg=theme.PAGE)
        head.pack(fill="x", padx=28, pady=(16, 2))
        head.grid_columnconfigure(0, weight=1)
        head_text = tk.Frame(head, bg=theme.PAGE)
        head_text.grid(row=0, column=0, sticky="w")
        theme.eyebrow(
            head_text, "Заклинание", bg=theme.PAGE,
            color=theme.INK_SOFT,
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
        view.set_spell_handler(self._open_spell)
        view.set_creature_handler(self._open_nested)
        view.pack(fill="both", expand=True, padx=28, pady=(0, 16))
        view.set_message("Загрузка описания…")
        try:
            top.grab_set()
        except Exception:
            pass

        result = queue.Queue()

        def worker():
            try:
                ok, blocks = fetch_spell_description(key)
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
                view.set_message(bestiary_api.CONNECTION_ERROR_TEXT)

        top.after(200, poll)

    def _open_in_bestiary(self):
        path = self.path
        name = self.current_name
        self.close()
        if callable(self.on_open_bestiary):
            self.on_open_bestiary(path, name)

    def close(self):
        if self._closed:
            return
        self._closed = True
        try:
            self.grab_release()
        except Exception:
            pass
        try:
            self.destroy()
        except Exception:
            pass
        if callable(self.on_close):
            self.on_close(self.path)
