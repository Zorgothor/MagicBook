"""Управление персонажами, их заклинаниями и общим хранилищем описаний."""

import json
import os

from description import blocks_from_stored, sanitize_blocks, stored_value
from spells import Spell

SAVE_VERSION = 2


def _data_path():
    """Файл сохранений: %APPDATA%\\MagicBook\\characters.json."""
    base = os.environ.get("APPDATA") or os.path.expanduser("~")
    folder = os.path.join(base, "MagicBook")
    try:
        os.makedirs(folder, exist_ok=True)
    except Exception:
        folder = base
    return os.path.join(folder, "characters.json")


def spell_key(spell):
    """Ключ заклинания в общем хранилище: ссылка, иначе название."""
    link = str(getattr(spell, "link", "") or "").strip()
    if link:
        return link
    return str(getattr(spell, "name", "") or "").strip().lower()


def description_keys(spell):
    """Все возможные ключи описания (ссылка и название)."""
    keys = []
    link = str(getattr(spell, "link", "") or "").strip()
    if link:
        keys.append(link)
    name = str(getattr(spell, "name", "") or "").strip().lower()
    if name and name not in keys:
        keys.append(name)
    return keys


class Character:
    def __init__(self, name):
        self.name = name
        self.spells = []

    def add_spell(self, spell):
        self.spells.append(spell)

    def remove_spell(self, spell):
        for index, candidate in enumerate(self.spells):
            if candidate is spell:
                del self.spells[index]
                return True
        key = spell_key(spell)
        for index, candidate in enumerate(self.spells):
            if spell_key(candidate) == key:
                del self.spells[index]
                return True
        return False

    def get_spells(self):
        return list(self.spells)


class CharacterManager:
    def __init__(self):
        self.characters = []
        self.descriptions = {}
        self.path = _data_path()
        self.load()

    # ---------- Персонажи ----------

    def create_character(self, name):
        for character in self.characters:
            if character.name == name:
                return character
        character = Character(name)
        self.characters.append(character)
        self.save()
        return character

    def get_character(self, name):
        for character in self.characters:
            if character.name == name:
                return character
        return None

    def add_spell(self, character_name, spell):
        character = self.get_character(character_name)
        if character is None:
            character = self.create_character(character_name)
        character.add_spell(spell)
        self.save()
        return character

    def delete_character(self, name):
        before = len(self.characters)
        self.characters = [c for c in self.characters if c.name != name]
        if len(self.characters) == before:
            return False
        self.save()
        return True

    def delete_spell(self, character_name, spell):
        character = self.get_character(character_name)
        if character is None:
            return False
        if character.remove_spell(spell):
            self.save()
            return True
        return False

    def get_spells(self, character_name):
        character = self.get_character(character_name)
        if character is None:
            return []
        return character.get_spells()

    def list_characters(self):
        return [c.name for c in self.characters]

    # ---------- Общее хранилище описаний ----------

    def get_description(self, spell):
        """Возвращает структурированное описание (список блоков)."""
        for key in description_keys(spell):
            value = self.descriptions.get(key)
            if value:
                return value
        return []

    def set_description(self, spell, blocks):
        blocks = sanitize_blocks(blocks)
        if not blocks:
            return
        key = spell_key(spell)
        if key:
            self.descriptions[key] = blocks

    def is_spell_owned(self, spell):
        """Есть ли заклинание хотя бы у одного персонажа."""
        wanted = set(description_keys(spell))
        if not wanted:
            return False
        for character in self.characters:
            for candidate in character.spells:
                if wanted.intersection(description_keys(candidate)):
                    return True
        return False

    def _used_description_keys(self):
        used = set()
        for character in self.characters:
            for spell in character.spells:
                used.update(description_keys(spell))
        return used

    def prune_descriptions(self):
        """Удаляет описания заклинаний, которых нет ни у одного персонажа."""
        used = self._used_description_keys()
        for key in list(self.descriptions.keys()):
            if key not in used:
                del self.descriptions[key]

    # ---------- Сохранение ----------

    def save(self):
        self.prune_descriptions()
        data = {
            "version": SAVE_VERSION,
            "characters": [
                {
                    "name": character.name,
                    "spells": [
                        {
                            "id": spell.spell_id,
                            "name": spell.name,
                            "level": spell.level,
                            "is_curse": spell.is_curse,
                            "link": spell.link,
                        }
                        for spell in character.spells
                    ],
                }
                for character in self.characters
            ],
            "descriptions": {
                key: stored_value(blocks)
                for key, blocks in self.descriptions.items()
            },
        }
        try:
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def load(self):
        if not os.path.exists(self.path):
            return
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            return

        descriptions = {}
        migrated = False
        if isinstance(data, list):
            items = data
            migrated = True
        elif isinstance(data, dict):
            items = data.get("characters") or []
            raw_descriptions = data.get("descriptions") or {}
            if isinstance(raw_descriptions, dict):
                for key, value in raw_descriptions.items():
                    if not isinstance(key, str):
                        continue
                    blocks = blocks_from_stored(value)
                    if blocks:
                        descriptions[key] = blocks
        else:
            return

        for item in items:
            if not isinstance(item, dict):
                continue
            character = Character(item.get("name", ""))
            for spell_data in item.get("spells", []):
                if not isinstance(spell_data, dict):
                    continue
                spell = Spell(
                    spell_data.get("id"),
                    spell_data.get("name", ""),
                    spell_data.get("level", 1),
                    spell_data.get("is_curse", False),
                    link=spell_data.get("link", ""),
                )
                character.add_spell(spell)
                old_description = spell_data.get("description") or ""
                if old_description:
                    key = spell_key(spell)
                    blocks = blocks_from_stored(old_description)
                    if key and blocks:
                        descriptions[key] = blocks
            self.characters.append(character)

        self.descriptions = descriptions
        self.prune_descriptions()
        if migrated:
            self.save()
