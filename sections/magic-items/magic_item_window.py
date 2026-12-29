"""Карточка магического предмета (полное описание с dnd.su)."""

import queue
import threading
import tkinter as tk

import theme
from description_view import DescriptionView
from description_window import open_spell_window
from net import CONNECTION_ERROR_TEXT


def _metadata_text(item):
    if item is None:
        return ""
    parts = []
    if getattr(item, "type_text", ""):
        parts.append(item.type_text)
    if getattr(item, "rarity_text", ""):
        parts.append(item.rarity_text)
    if getattr(item, "attunement_text", ""):
        parts.append(item.attunement_text)
    return " · ".join(parts)


class MagicItemWindow(tk.Toplevel):
    """Окно с полным описанием магического предмета."""

    def __init__(self, master, identifier, name="Магический предмет",
                 item=None, blocks=None, fetch=None, on_loaded=None,
                 on_close=None, on_error=None, on_creature=None,
                 on_bestiary=None, on_spell=None, on_item=None,
                 on_assign=None, charges_enabled=False,
                 on_toggle_charges=None, charges_lookup=None):
        super().__init__(master)
        self.identifier = str(identifier or "").strip()
        self.charges_enabled = bool(charges_enabled)
        self.on_toggle_charges = on_toggle_charges
        self.charges_lookup = charges_lookup
        self.charges_button = None
        self.current_name = str(
            name or (item.name if item is not None else "Магический предмет")
        )
        if fetch is None:
            from magic_items_api import get_item_details
            fetch = get_item_details
        self.fetch = fetch
        self.on_loaded = on_loaded
        self.on_close = on_close
        self.on_error = on_error
        self.on_creature = on_creature
        self.on_bestiary = on_bestiary
        self.on_spell = on_spell
        self.on_item = on_item
        self.on_assign = on_assign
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
            head_text, "Магический предмет", bg=theme.PAGE,
            color=theme.INK_SOFT,
        ).pack(anchor="w")
        self.title_var = tk.StringVar(value=self.current_name)
        tk.Label(
            head_text, textvariable=self.title_var, font=theme.FONT_NAME,
            bg=theme.PAGE, fg=theme.ACCENT_DARK, anchor="w",
        ).pack(anchor="w")
        metadata = _metadata_text(item)
        if metadata:
            tk.Label(
                head_text, text=metadata, font=theme.FONT_SMALL,
                bg=theme.PAGE, fg=theme.INK_SOFT, anchor="w",
                justify="left",
            ).pack(anchor="w", pady=(2, 0))
        actions = tk.Frame(head, bg=theme.PAGE)
        actions.grid(row=0, column=1, sticky="e")
        theme.IconButton(
            actions, icon="close", tooltip="Закрыть", label="✕",
            command=self.close, size=17, bg=theme.PAGE,
            activebackground=theme.PAGE_DEEP, highlightbackground=theme.PAGE,
            fg=theme.ACCENT,
        ).pack(side="right")
        if callable(self.on_assign):
            theme.GhostButton(
                actions, text="Выдать персонажу", icon="plus",
                command=self._assign,
                font=theme.FONT_TINY, padx=8, pady=4,
            ).pack(side="right", padx=(0, 6))
        if callable(self.on_toggle_charges):
            self.charges_button = theme.GhostButton(
                actions, text="", command=self._toggle_charges,
                font=theme.FONT_TINY, padx=8, pady=4,
            )
            self.charges_button.pack(side="right", padx=(0, 6))
            self._sync_charges_button()
        theme.hline(page, padx=28, pady=(8, 6))

        self.view = DescriptionView(page)
        self.view.set_creature_handler(self._open_creature_link)
        self.view.set_bestiary_handler(self._open_bestiary_link)
        self.view.set_spell_handler(self._open_spell)
        self.view.set_item_handler(self._open_item_link)
        self.view.pack(fill="both", expand=True, padx=28, pady=(0, 16))
        if blocks:
            self.view.set_blocks("", blocks)
        else:
            self.view.set_message("Загрузка описания…")
        try:
            self.grab_set()
        except Exception:
            pass
        self._load()

    def _load(self):
        if not self.identifier:
            self.view.set_message(CONNECTION_ERROR_TEXT)
            return
        result = queue.Queue()

        def worker():
            try:
                ok, details = self.fetch(self.identifier)
            except Exception:
                ok, details = False, None
            result.put((ok, details))

        threading.Thread(target=worker, daemon=True).start()

        def poll():
            try:
                ok, details = result.get_nowait()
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
            blocks = (details or {}).get("blocks") or []
            if ok and details and blocks:
                name = str(details.get("name") or self.current_name)
                self.current_name = name
                self.title_var.set(name)
                self.title(name)
                self.view.set_blocks("", blocks)
                if callable(self.on_loaded):
                    self.on_loaded(
                        name,
                        details.get("link") or self.identifier,
                        blocks,
                    )
            elif not self._has_cached:
                self.view.set_message(CONNECTION_ERROR_TEXT)
                if callable(self.on_error):
                    self.on_error()

        self.after(200, poll)

    # ---------- Ссылки из описания ----------

    def _open_spell(self, path, name="Заклинание"):
        key = str(path or "").strip()
        if not key:
            return
        open_spell_window(
            self, key, name,
            on_spell=self._open_spell,
            on_creature=self._open_creature_link,
            on_bestiary=self._open_bestiary_link,
            on_item=self._open_item_link,
        )

    def _open_creature_link(self, path):
        if callable(self.on_creature):
            self.on_creature(path)

    def _open_bestiary_link(self, href):
        if callable(self.on_bestiary):
            self.on_bestiary(href)

    def _open_item_link(self, path, name=""):
        if callable(self.on_item):
            self.on_item(path, name)

    def _assign(self):
        if callable(self.on_assign):
            self.on_assign()

    def _sync_charges_button(self):
        if self.charges_button is None:
            return
        try:
            self.charges_button.configure(
                text=("Удалить заряды" if self.charges_enabled
                      else "Добавить заряды"),
                fg=theme.ACCENT if self.charges_enabled else theme.INK,
            )
        except Exception:
            pass

    def refresh_charges_state(self):
        if self.charges_button is None:
            return
        if callable(self.charges_lookup):
            try:
                self.charges_enabled = bool(self.charges_lookup())
            except Exception:
                pass
        self._sync_charges_button()

    def _toggle_charges(self):
        if not callable(self.on_toggle_charges):
            return
        try:
            result = self.on_toggle_charges()
        except Exception:
            return
        if isinstance(result, bool):
            self.charges_enabled = result
        elif callable(self.charges_lookup):
            try:
                self.charges_enabled = bool(self.charges_lookup())
            except Exception:
                pass
        self._sync_charges_button()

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
            self.on_close(self.identifier)
