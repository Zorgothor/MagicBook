"""Управление персонажами, их заклинаниями и общим хранилищем описаний."""

import json
import os
import re
import shutil
import uuid

from description import (
    blocks_from_stored,
    creature_links,
    creature_path,
    sanitize_blocks,
    stored_value,
)
from spells import Spell

SAVE_VERSION = 2
BACKUP_SUFFIX = ".backup.json"
MAX_INITIATIVE = 99
_NUMBER_SUFFIX = re.compile(r"\s+№\s*\d+\s*$")


def _scene_creature_base_name(value):
    text = str(value or "").strip()
    return _NUMBER_SUFFIX.sub("", text).strip()


def _scene_creature_number(value):
    try:
        number = int(value)
    except (TypeError, ValueError):
        return 0
    return number if number > 0 else 0


def _scene_creature_key(creature):
    link = str(creature.get("link") or "").strip()
    if link:
        return link
    return _scene_creature_base_name(creature.get("name")).casefold()


def _ensure_scene_creature_numbers(creatures):
    """Закрепляет номера одинаковых существ; True, если что-то изменилось."""
    if not isinstance(creatures, list):
        return False
    changed = False
    for creature in creatures:
        if not isinstance(creature, dict):
            continue
        raw = creature.get("number", 0)
        number = _scene_creature_number(raw)
        if raw != number:
            creature["number"] = number
            changed = True
    groups = {}
    for index, creature in enumerate(creatures):
        if not isinstance(creature, dict):
            continue
        key = _scene_creature_key(creature)
        groups.setdefault(key, []).append(index)
    for indices in groups.values():
        used = set()
        for index in indices:
            creature = creatures[index]
            number = _scene_creature_number(creature.get("number"))
            if number <= 0:
                continue
            if number in used:
                creature["number"] = 0
                changed = True
            else:
                used.add(number)
        if len(indices) <= 1 and not used:
            continue
        next_number = max(used) + 1 if used else 1
        for index in indices:
            creature = creatures[index]
            if _scene_creature_number(creature.get("number")) > 0:
                continue
            creature["number"] = next_number
            next_number += 1
            changed = True
    return changed


def _initiative_value(value):
    try:
        number = int(value)
    except (TypeError, ValueError):
        return 0
    return max(0, min(number, MAX_INITIATIVE))


def _scene_sort_key(creature):
    return (-_initiative_value(creature.get("initiative")),
            str(creature.get("name") or "").casefold())


def _sort_scene_creatures(scene):
    creatures = scene.get("creatures")
    if isinstance(creatures, list):
        creatures.sort(key=_scene_sort_key)


def _backup_path(path):
    """Путь резервной копии рядом с основным файлом сохранения."""
    base, _ = os.path.splitext(path)
    return base + BACKUP_SUFFIX


def _read_json(path):
    try:
        with open(path, "r", encoding="utf-8") as handle:
            return json.load(handle)
    except Exception:
        return None


def _copy_file(source, target):
    """Копирует файл через временный, чтобы не оставить его наполовину записанным."""
    temp = target + ".tmp"
    try:
        with open(source, "rb") as src, open(temp, "wb") as dst:
            shutil.copyfileobj(src, dst)
            dst.flush()
            os.fsync(dst.fileno())
        os.replace(temp, target)
        return True
    except Exception:
        try:
            if os.path.exists(temp):
                os.remove(temp)
        except Exception:
            pass
        return False


def _write_json(path, data):
    """Атомарная запись JSON: сначала во временный файл, затем замена."""
    temp = path + ".tmp"
    try:
        with open(temp, "w", encoding="utf-8") as handle:
            json.dump(data, handle, ensure_ascii=False, indent=2)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp, path)
        return True
    except Exception:
        try:
            if os.path.exists(temp):
                os.remove(temp)
        except Exception:
            pass
        return False


def _int_value(value, default=-1):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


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


def same_spell(first, second):
    """Считает заклинания одинаковыми по ссылке или названию."""
    keys = set(description_keys(first))
    if not keys:
        return False
    return bool(keys.intersection(description_keys(second)))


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
        self.creatures = {}
        self.scenes = []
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

    def has_spell(self, character_name, spell):
        """Есть ли такое заклинание в книге персонажа."""
        character = self.get_character(character_name)
        if character is None:
            return False
        return any(same_spell(candidate, spell) for candidate in character.spells)

    def add_spell(self, character_name, spell):
        character = self.get_character(character_name)
        if character is None:
            character = self.create_character(character_name)
        if self.has_spell(character_name, spell):
            return character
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

    # ---------- Боевые сцены ----------

    def list_scenes(self):
        return list(self.scenes)

    def get_scene(self, scene_id):
        for scene in self.scenes:
            if str(scene.get("id") or "") == str(scene_id or ""):
                return scene
        return None

    def create_scene(self, name=None):
        title = str(name or "").strip()
        if not title:
            title = "Боевая сцена {}".format(len(self.scenes) + 1)
        scene = {
            "id": uuid.uuid4().hex,
            "name": title,
            "creatures": [],
        }
        self.scenes.append(scene)
        self.save()
        return scene

    def rename_scene(self, scene_id, name):
        scene = self.get_scene(scene_id)
        title = str(name or "").strip()
        if scene is None or not title:
            return None
        scene["name"] = title
        self.save()
        return scene

    def delete_scene(self, scene_id):
        before = len(self.scenes)
        self.scenes = [
            scene for scene in self.scenes
            if str(scene.get("id") or "") != str(scene_id or "")
        ]
        if len(self.scenes) == before:
            return False
        self.save()
        return True

    def delete_scene_creature(self, scene_id, index):
        scene = self.get_scene(scene_id)
        if scene is None:
            return None
        try:
            position = int(index)
        except (TypeError, ValueError):
            return None
        creatures = scene.get("creatures") or []
        if position < 0 or position >= len(creatures):
            return None
        del creatures[position]
        self.save()
        return scene

    def rename_character(self, old_name, new_name):
        character = self.get_character(old_name)
        title = str(new_name or "").strip()
        if character is None or not title:
            return False
        if title != old_name and self.get_character(title) is not None:
            return False
        if title == character.name:
            return True
        character.name = title
        self.save()
        return True

    def add_scene_creature(self, scene_id, link, name, max_hp=None):
        scene = self.get_scene(scene_id)
        if scene is None:
            return None
        key = creature_path(link) or str(link or "").strip()
        if not key:
            return None
        title = str(name or "").strip() or key
        try:
            max_value = int(max_hp)
        except (TypeError, ValueError):
            max_value = -1
        if max_value <= 0:
            max_value = -1
        scene.setdefault("creatures", []).append({
            "id": uuid.uuid4().hex,
            "type": "creature",
            "link": key,
            "name": title,
            "hp": max_value if max_value > 0 else -1,
            "max_hp": max_value,
            "dead": False,
            "initiative": 0,
            "number": 0,
        })
        _ensure_scene_creature_numbers(scene.get("creatures") or [])
        _sort_scene_creatures(scene)
        self.save()
        return scene

    def add_scene_player(self, scene_id, name, max_hp):
        """Добавляет игрока в сцену без записи в Бестиарий."""
        scene = self.get_scene(scene_id)
        title = str(name or "").strip()
        if scene is None or not title:
            return None
        try:
            maximum = int(max_hp)
        except (TypeError, ValueError):
            return None
        if maximum <= 0:
            return None
        scene.setdefault("creatures", []).append({
            "id": uuid.uuid4().hex,
            "type": "player",
            "link": "",
            "name": title,
            "hp": maximum,
            "max_hp": maximum,
            "dead": False,
            "initiative": 0,
            "number": 0,
        })
        _ensure_scene_creature_numbers(scene.get("creatures") or [])
        _sort_scene_creatures(scene)
        self.save()
        return scene

    def set_scene_creature_hp(self, scene_id, index, hp):
        scene = self.get_scene(scene_id)
        if scene is None:
            return None
        try:
            position = int(index)
        except (TypeError, ValueError):
            return None
        creatures = scene.get("creatures") or []
        if position < 0 or position >= len(creatures):
            return None
        creature = creatures[position]
        try:
            max_hp = int(creature.get("max_hp"))
        except (TypeError, ValueError):
            return None
        if max_hp <= 0:
            return None
        try:
            value = int(hp)
        except (TypeError, ValueError):
            return None
        creature["hp"] = max(0, min(value, max_hp))
        creature["dead"] = creature["hp"] <= 0
        self.save()
        return creature

    def set_scene_creature_initiative(self, scene_id, index, initiative):
        scene = self.get_scene(scene_id)
        if scene is None:
            return None
        try:
            position = int(index)
        except (TypeError, ValueError):
            return None
        creatures = scene.get("creatures") or []
        if position < 0 or position >= len(creatures):
            return None
        creatures[position]["initiative"] = _initiative_value(initiative)
        _sort_scene_creatures(scene)
        self.save()
        return scene

    def set_scene_creature_initiative_by_id(self, scene_id, creature_id,
                                            initiative):
        scene = self.get_scene(scene_id)
        if scene is None or not creature_id:
            return None
        for creature in scene.get("creatures") or []:
            if str(creature.get("id") or "") == str(creature_id):
                creature["initiative"] = _initiative_value(initiative)
                _sort_scene_creatures(scene)
                self.save()
                return scene
        return None

    def clear_scene_initiative(self, scene_id):
        scene = self.get_scene(scene_id)
        if scene is None:
            return None
        for creature in scene.get("creatures") or []:
            creature["initiative"] = 0
        _sort_scene_creatures(scene)
        self.save()
        return scene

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

    # ---------- Общее хранилище существ ----------

    def get_creature(self, path):
        """Характеристики призванного существа по пути бестиария."""
        key = creature_path(path)
        if not key:
            return None
        return self.creatures.get(key)

    def set_creature(self, path, name, blocks):
        """Запоминает характеристики существа вместе с его именем."""
        key = creature_path(path)
        if not key:
            return
        blocks = sanitize_blocks(blocks)
        if not blocks:
            return
        title = str(name or "").strip()
        if not title:
            title = str((self.creatures.get(key) or {}).get("name") or "").strip()
        if not title:
            title = key
        self.creatures[key] = {"name": title, "link": key, "blocks": blocks}

    def has_creature(self, path):
        return self.get_creature(path) is not None

    def _used_creature_paths(self):
        """Пути существ, на которые ссылается хоть одно сохранённое описание."""
        used = set()
        for blocks in self.descriptions.values():
            used.update(creature_links(blocks).keys())
        for scene in self.scenes:
            for item in scene.get("creatures") or []:
                link = creature_path(item.get("link")) or str(
                    item.get("link") or "").strip()
                if link:
                    used.add(link)
        return used

    def prune_creatures(self):
        """Удаляет характеристики существ, которые больше не призываются."""
        used = self._used_creature_paths()
        for key in list(self.creatures.keys()):
            if key not in used:
                del self.creatures[key]

    # ---------- Сохранение ----------

    def _backup_current(self):
        """Перед перезаписью сохраняет текущий файл как резервную копию."""
        if not os.path.exists(self.path):
            return
        if _read_json(self.path) is None:
            return
        _copy_file(self.path, _backup_path(self.path))

    def save(self):
        self.prune_descriptions()
        self.prune_creatures()
        for scene in self.scenes:
            _ensure_scene_creature_numbers(scene.get("creatures") or [])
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
            "creatures": {
                path: {
                    "name": str(item.get("name") or ""),
                    "link": path,
                    "blocks": stored_value(item.get("blocks")),
                }
                for path, item in self.creatures.items()
            },
            "scenes": [
                {
                    "id": str(scene.get("id") or ""),
                    "name": str(scene.get("name") or ""),
                    "creatures": [
                        {
                            "id": str(item.get("id") or uuid.uuid4().hex),
                            "type": "player" if str(
                                item.get("type") or "") == "player"
                                    else "creature",
                            "link": str(item.get("link") or ""),
                            "name": str(item.get("name") or ""),
                            "hp": _int_value(item.get("hp", -1)),
                            "max_hp": _int_value(item.get("max_hp", -1)),
                            "dead": bool(item.get("dead", False)),
                            "initiative": _initiative_value(
                                item.get("initiative")),
                            "number": _scene_creature_number(
                                item.get("number")),
                        }
                        for item in scene.get("creatures") or []
                    ],
                }
                for scene in self.scenes
            ],
        }
        self._backup_current()
        _write_json(self.path, data)

    def load(self):
        if not os.path.exists(self.path):
            return
        data = _read_json(self.path)
        if data is not None:
            # Основной файл читается — фиксируем его как резервную копию.
            _copy_file(self.path, _backup_path(self.path))
        else:
            # Файл повреждён: пробуем резервную копию, не затирая её.
            backup = _backup_path(self.path)
            if not os.path.exists(backup):
                return
            data = _read_json(backup)
            if data is None:
                return
        self._load_data(data)

    def _load_data(self, data):
        descriptions = {}
        creatures = {}
        scenes = []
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
            raw_scenes = data.get("scenes") or []
            if isinstance(raw_scenes, list):
                for item in raw_scenes:
                    if not isinstance(item, dict):
                        continue
                    scene_id = str(item.get("id") or "").strip() or uuid.uuid4().hex
                    title = str(item.get("name") or "").strip()
                    entries = []
                    for creature in item.get("creatures") or []:
                        if not isinstance(creature, dict):
                            continue
                        kind = "player" if str(
                            creature.get("type") or "") == "player" \
                            else "creature"
                        path = creature_path(creature.get("link")) or str(
                            creature.get("link") or "").strip()
                        if not path and kind != "player":
                            continue
                        try:
                            max_hp = int(creature.get("max_hp"))
                        except (TypeError, ValueError):
                            max_hp = -1
                        if max_hp <= 0:
                            max_hp = -1
                        if max_hp > 0:
                            try:
                                hp = int(creature.get("hp"))
                            except (TypeError, ValueError):
                                hp = max_hp
                            hp = max(0, min(hp, max_hp))
                        else:
                            hp = -1
                        title_value = str(creature.get("name") or "").strip()
                        if not title_value and kind != "player":
                            title_value = path
                        if not title_value:
                            continue
                        identifier = str(creature.get("id") or "").strip()
                        if not identifier:
                            identifier = uuid.uuid4().hex
                            migrated = True
                        initiative = _initiative_value(
                            creature.get("initiative"))
                        if "initiative" not in creature:
                            migrated = True
                        raw_number = creature.get("number", 0)
                        number = _scene_creature_number(raw_number)
                        if raw_number != number:
                            migrated = True
                        entries.append({
                            "id": identifier,
                            "type": kind,
                            "link": path,
                            "name": title_value,
                            "hp": hp,
                            "max_hp": max_hp,
                            "dead": max_hp > 0 and hp <= 0,
                            "initiative": initiative,
                            "number": number,
                        })
                    scene_value = {
                        "id": scene_id,
                        "name": title or "Боевая сцена {}".format(len(scenes) + 1),
                        "creatures": entries,
                    }
                    _sort_scene_creatures(scene_value)
                    if _ensure_scene_creature_numbers(entries):
                        migrated = True
                    scenes.append(scene_value)
            raw_creatures = data.get("creatures") or {}
            if isinstance(raw_creatures, dict):
                for key, value in raw_creatures.items():
                    if not isinstance(key, str) or not isinstance(value, dict):
                        continue
                    path = creature_path(value.get("link") or key)
                    if not path:
                        continue
                    blocks = blocks_from_stored(value.get("blocks"))
                    if not blocks:
                        continue
                    title = str(value.get("name") or "").strip() or path
                    creatures[path] = {"name": title, "link": path, "blocks": blocks}
        else:
            return

        characters = []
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
                old_description = spell_data.get("description") or ""
                if old_description:
                    key = spell_key(spell)
                    blocks = blocks_from_stored(old_description)
                    if key and blocks:
                        descriptions[key] = blocks
                # Дубли, добавленные старыми версиями, схлопываем при загрузке.
                if not any(same_spell(candidate, spell) for candidate in character.spells):
                    character.add_spell(spell)
            characters.append(character)

        self.characters = characters
        self.descriptions = descriptions
        self.creatures = creatures
        self.scenes = scenes
        self.prune_descriptions()
        self.prune_creatures()
        if migrated:
            self.save()
