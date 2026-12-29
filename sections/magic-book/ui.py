"""Книга заклинаний: общая оболочка и работа с описаниями."""

import queue
import threading
import time
import tkinter as tk

import theme
from character_items import CharacterItemsMixin
from character_screen import CharacterScreenMixin
from characters import CharacterManager
from description import creature_links, plain_blocks
from description_view import DescriptionView
from dnd_api import (
    CONNECTION_ERROR_TEXT, check_internet, fetch_creature,
    fetch_spell_description, fetch_spells,
)
from shelf import ShelfMixin
from spell_search import SpellSearchMixin
from ui_constants import DESCRIPTION_LOADING


class MagicBookApp(ShelfMixin, CharacterItemsMixin, CharacterScreenMixin,
                   SpellSearchMixin):
    def __init__(self, root, configure=True):
        self.root = root
        if configure:
            theme.configure_root(root)
        self.manager = CharacterManager()
        self.online = check_internet()
        self.fetched_spells = []
        self._links_by_name = {}
        self._refresh_started = False
        self.current_character = None
        self.character_view = "spells"
        self.character_items = []
        self._reset_character_items_state()
        self._character_items_name = None
        self._character_item_details_loading = set()
        self._character_item_details_attempted = set()
        self._charges_dialog = None
        self.character_charge_buttons = {}
        self.selected_spell = None
        self._creature_windows = {}
        self._magic_item_windows = {}
        self.bestiary_link_handler = None
        self.bestiary_creature_handler = None
        self.scene_adder = None
        self.magic_items_picker = None
        self.all_var = tk.BooleanVar(value=True)
        self.section_vars = {}
        self.character_filters_collapsed = False
        self.list_spell_map = []
        self.main_frame = None
        self.character_frame = None
        self.status_var = tk.StringVar(
            value="● Онлайн" if self.online else CONNECTION_ERROR_TEXT
        )
        self._build_main_screen()
        self._prefetch_spells()

    # ---------- Общие помощники ----------

    def _make_description_panel(self, parent):
        view = DescriptionView(parent)
        view.set_creature_handler(self._open_creature)
        view.set_bestiary_handler(self._open_bestiary_link)
        return view

    def _open_bestiary_link(self, href):
        handler = getattr(self, "bestiary_link_handler", None)
        if callable(handler):
            handler(href)

    @staticmethod
    def _set_message(view, value):
        try:
            if not view.winfo_exists():
                return
            view.set_message(value)
        except Exception:
            pass

    @staticmethod
    def _set_description(view, title, blocks):
        try:
            if not view.winfo_exists():
                return
            view.set_blocks(title, blocks)
        except Exception:
            pass

    def _merge_links(self, spells):
        for spell in spells:
            link = getattr(spell, "link", "")
            if link:
                self._links_by_name.setdefault(spell.name.lower(), link)

    def _apply_links_to_saved(self):
        changed = False
        for character in self.manager.characters:
            for spell in character.spells:
                if not spell.link:
                    link = self._links_by_name.get(spell.name.lower(), "")
                    if link:
                        spell.link = link
                        changed = True
        if changed:
            self.manager.save()

    def _prefetch_spells(self):
        """Заранее загружает список заклинаний: поиск открывается мгновенно,
        а к сохранённым заклинаниям подтягиваются ссылки на dnd.su."""
        result_queue = queue.Queue()

        def worker():
            try:
                ok, spells = fetch_spells()
            except Exception:
                ok, spells = False, []
            result_queue.put((ok, spells))

        threading.Thread(target=worker, daemon=True).start()

        def poll():
            try:
                ok, spells = result_queue.get_nowait()
            except queue.Empty:
                try:
                    self.root.after(300, poll)
                except Exception:
                    pass
                return
            if not ok or not spells:
                if self.online:
                    self._refresh_saved_descriptions()
                return
            if not self.online:
                self.online = True
                self.status_var.set("● Онлайн")
            if not self.fetched_spells:
                self.fetched_spells = spells
            self._merge_links(spells)
            self._apply_links_to_saved()
            self._refresh_saved_descriptions()

        try:
            self.root.after(300, poll)
        except Exception:
            pass

    def _find_spell_by_link(self, link):
        for character in self.manager.characters:
            for spell in character.spells:
                if str(getattr(spell, "link", "") or "").strip() == link:
                    return spell
        return None

    # ---------- Призванные существа ----------

    def _stored_creature_links(self):
        """Пути существ из всех сохранённых описаний."""
        paths = []
        for blocks in self.manager.descriptions.values():
            for path in creature_links(blocks):
                if path not in paths:
                    paths.append(path)
        return paths

    def _ensure_creatures(self, paths, done=None, refresh=False):
        """Загружает характеристики существ.

        По умолчанию догружает только тех, кого ещё нет в книге. С refresh=True
        обновляет и сохранённые: старые версии приложения могли разобрать
        статблок не полностью, и такой кэш надо перечитать с сайта.
        """
        missing = []
        for path in paths or []:
            key = str(path or "").strip()
            if not key or key in missing:
                continue
            if refresh or not self.manager.has_creature(key):
                missing.append(key)
        if not missing:
            if callable(done):
                done()
            return

        result_queue = queue.Queue()

        def worker():
            found = []
            for path in missing:
                try:
                    ok, creature = fetch_creature(path)
                except Exception:
                    ok, creature = False, None
                if ok and creature:
                    found.append(creature)
                time.sleep(0.15)
            result_queue.put(found)

        threading.Thread(target=worker, daemon=True).start()

        def poll():
            try:
                found = result_queue.get_nowait()
            except queue.Empty:
                try:
                    self.root.after(250, poll)
                except Exception:
                    pass
                return
            changed = False
            for creature in found:
                self.manager.set_creature(
                    creature.get("link"),
                    creature.get("name"),
                    creature.get("blocks"),
                )
                changed = True
            if changed:
                self.manager.save()
            if callable(done):
                done()

        try:
            self.root.after(250, poll)
        except Exception:
            pass

    def _close_creature(self, path):
        window = self._creature_windows.get(path)
        if window is not None:
            window.close()

    def _open_creature(self, path):
        """Единое окно характеристик существа (как в Бестиарии)."""
        key = str(path or "").strip()
        if not key:
            return
        existing = self._creature_windows.get(key)
        if existing is not None:
            try:
                if existing.winfo_exists():
                    existing.deiconify()
                    existing.lift()
                    existing.focus_force()
                    return
            except Exception:
                pass
            self._creature_windows.pop(key, None)

        record = self.manager.get_creature(key)
        name = str((record or {}).get("name") or "Существо")
        blocks = list((record or {}).get("blocks") or [])
        from creature_window import CreatureWindow

        window = CreatureWindow(
            self.root, key, name=name, blocks=blocks,
            fetch=fetch_creature,
            on_loaded=self._cache_creature,
            on_open_bestiary=self._open_in_bestiary,
            on_creature=self._open_creature,
            on_bestiary=self._open_bestiary_link,
            on_add_to_scene=self._add_to_scene,
            on_close=lambda item: self._creature_windows.pop(item, None),
        )
        self._creature_windows[key] = window

    def _cache_creature(self, name, link, blocks):
        self.manager.set_creature(link, name, blocks)
        self.manager.save()

    def _open_in_bestiary(self, path, name=""):
        handler = getattr(self, "bestiary_creature_handler", None)
        if callable(handler):
            handler(path)

    def _add_to_scene(self, link, name):
        handler = getattr(self, "scene_adder", None)
        if callable(handler):
            handler(link, name)

    def _refresh_visible_description(self):
        spell = self.selected_spell
        view = getattr(self, "description_view", None)
        if spell is None or view is None:
            return
        blocks = self.manager.get_description(spell)
        if blocks:
            self._set_description(view, spell.name, blocks)

    def _refresh_saved_descriptions(self):
        """При запуске обновляет описания сохранённых заклинаний с dnd.su."""
        if self._refresh_started:
            return
        self._refresh_started = True

        spells = {}
        for character in self.manager.characters:
            for spell in character.spells:
                link = str(getattr(spell, "link", "") or "").strip()
                if link and link not in spells:
                    spells[link] = spell
        if not spells:
            return

        # Старые сохранения могли не содержать характеристик существ, а кэш,
        # разобранный прежней версией, мог быть неполным: перечитываем всех.
        self._ensure_creatures(self._stored_creature_links(), refresh=True)

        result_queue = queue.Queue()

        def worker():
            updated = []
            for link in spells:
                try:
                    ok, blocks = fetch_spell_description(link)
                except Exception:
                    ok, blocks = False, []
                if ok and blocks:
                    updated.append((link, blocks))
                time.sleep(0.15)
            result_queue.put(updated)

        threading.Thread(target=worker, daemon=True).start()

        def poll():
            try:
                updated = result_queue.get_nowait()
            except queue.Empty:
                try:
                    self.root.after(250, poll)
                except Exception:
                    pass
                return
            if not updated:
                return
            changed = False
            paths = []
            for link, blocks in updated:
                spell = self._find_spell_by_link(link)
                if spell is None:
                    continue
                self.manager.set_description(spell, blocks)
                changed = True
                for path in creature_links(blocks):
                    if path not in paths:
                        paths.append(path)
            if changed:
                self.manager.save()
                self._refresh_visible_description()
            self._ensure_creatures(paths)

        try:
            self.root.after(250, poll)
        except Exception:
            pass

    def _show_spell_description(self, spell, view, token):
        """Показывает описание заклинания, загружая его с dnd.su при необходимости."""
        token["value"] += 1
        request_id = token["value"]

        description = self.manager.get_description(spell)
        if description:
            self._set_description(view, spell.name, description)
            self._ensure_creatures(creature_links(description))
            return

        self._set_description(view, spell.name, plain_blocks(DESCRIPTION_LOADING))

        result_queue = queue.Queue()

        def worker():
            link = spell.link
            if not link:
                link = self._links_by_name.get(spell.name.lower(), "")
            if not link:
                try:
                    ok, spells = fetch_spells()
                except Exception:
                    ok, spells = False, []
                if ok:
                    self._merge_links(spells)
                    link = self._links_by_name.get(spell.name.lower(), "")
            if not link:
                result_queue.put(("", False, []))
                return
            try:
                ok, description = fetch_spell_description(link)
            except Exception:
                ok, description = False, []
            result_queue.put((link, ok, description))

        threading.Thread(target=worker, daemon=True).start()

        def poll():
            try:
                link, ok, description = result_queue.get_nowait()
            except queue.Empty:
                try:
                    self.root.after(150, poll)
                except Exception:
                    pass
                return
            if ok and description:
                spell.link = link
                if self.manager.is_spell_owned(spell):
                    self.manager.set_description(spell, description)
                    self.manager.save()
                    self._ensure_creatures(creature_links(description))
                if not self.online:
                    self.online = True
                    self.status_var.set("● Онлайн")
            if token["value"] != request_id:
                return
            if ok and description:
                self._set_description(view, spell.name, description)
            else:
                if not self.online:
                    self.status_var.set(CONNECTION_ERROR_TEXT)
                self._set_description(
                    view, spell.name, plain_blocks(CONNECTION_ERROR_TEXT)
                )

        try:
            self.root.after(150, poll)
        except Exception:
            pass

    # ---------- Главный экран ----------

    def _open_character(self, name):
        self.character_view = "spells"
        self._build_character_screen(name)

    def open_character_items(self, name):
        if self.manager.get_character(name) is None:
            return
        self.character_view = "items"
        self._build_character_screen(name)

    def notify_character_items_changed(self, character_name):
        if (self.current_character == character_name
                and self.character_view == "items"
                and self.character_frame is not None):
            self._build_character_screen(character_name)

    def _back_to_main(self):
        self.current_character = None
        self.character_view = "spells"
        self.character_items = []
        self._character_items_name = None
        self.selected_spell = None
        self._build_main_screen()
