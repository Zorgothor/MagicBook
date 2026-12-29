"""Управление персонажами, их заклинаниями и общим хранилищем описаний."""

import json
import os
import shutil
import uuid

from creature_names import base_creature_name as _scene_creature_base_name
from description import (
    blocks_from_stored,
    creature_links,
    creature_path,
    item_id,
    item_path,
    sanitize_blocks,
    stored_value,
)
from item_charges import (
    MAX_CHARGES,
    clamp_charges,
    charges_display,
    parse_charge_blocks,
)
import item_rarity
from spells import Spell

SAVE_VERSION = 2
BACKUP_SUFFIX = ".backup.json"
MAX_INITIATIVE = 99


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


def _charges_max_value(value):
    number = _int_value(value, 0)
    if number <= 0:
        return 0
    return min(number, MAX_CHARGES)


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


class CharacterItem:
    """Экземпляр магического предмета у конкретного персонажа."""

    def __init__(self, instance_id, item_id_value, character_id, number,
                 charges_enabled=False, charges_manual=False,
                 charges_current=0, charges_max=0,
                 charges_max_manual=False, rarity=""):
        self.id = instance_id
        self.item_id = item_id_value
        self.character_id = character_id
        self.number = number
        self.charges_enabled = bool(charges_enabled)
        self.charges_manual = bool(charges_manual)
        self.charges_max = _charges_max_value(charges_max)
        self.charges_max_manual = bool(charges_max_manual)
        self.charges_current = clamp_charges(
            charges_current, self.charges_max)
        self.rarity = str(rarity or "").strip()


def _normalize_character_items(character):
    """Приводит экземпляры персонажа к валидным id, номерам и зарядам.

    Возвращает True, если что-то изменилось.
    """
    changed = False
    seen_ids = set()
    for instance in character.items:
        if not instance.id or instance.id in seen_ids:
            instance.id = uuid.uuid4().hex
            changed = True
        seen_ids.add(instance.id)
        if instance.character_id != character.id:
            instance.character_id = character.id
            changed = True
        max_charges = _charges_max_value(
            getattr(instance, "charges_max", 0))
        if getattr(instance, "charges_max", None) != max_charges:
            instance.charges_max = max_charges
            changed = True
        current = clamp_charges(
            getattr(instance, "charges_current", 0), max_charges)
        if getattr(instance, "charges_current", None) != current:
            instance.charges_current = current
            changed = True
        for flag in ("charges_enabled", "charges_manual",
                     "charges_max_manual"):
            value = getattr(instance, flag, None)
            if not isinstance(value, bool):
                setattr(instance, flag, bool(value))
                changed = True
        rarity = str(getattr(instance, "rarity", "") or "").strip()
        if getattr(instance, "rarity", None) != rarity:
            instance.rarity = rarity
            changed = True
    groups = {}
    for instance in character.items:
        groups.setdefault(instance.item_id, []).append(instance)
    for group in groups.values():
        used = set()
        max_used = 0
        for instance in group:
            if instance.number > 0 and instance.number not in used:
                used.add(instance.number)
                max_used = max(max_used, instance.number)
            else:
                instance.number = 0
                changed = True
        next_number = max_used + 1
        for instance in group:
            if instance.number <= 0:
                instance.number = next_number
                next_number += 1
                changed = True
    return changed


class Character:
    def __init__(self, name):
        self.id = uuid.uuid4().hex
        self.name = name
        self.spells = []
        self.items = []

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

    def add_item(self, instance):
        self.items.append(instance)

    def remove_item(self, instance_id):
        for index, candidate in enumerate(self.items):
            if candidate.id == instance_id:
                del self.items[index]
                return True
        return False

    def get_items(self):
        return list(self.items)


class CharacterManager:
    def __init__(self):
        self.characters = []
        self.descriptions = {}
        self.creatures = {}
        self.magic_items = {}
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

    # ---------- Магические предметы персонажа ----------

    def get_magic_item(self, item_key):
        key = item_id(item_key)
        if not key:
            return None
        return self.magic_items.get(key)

    def cache_magic_item(self, item_key, name="", link="", types=None,
                         rarities=None, attunements=None, blocks=None):
        """Запоминает общие данные предмета каталога по его id."""
        key = item_id(item_key)
        if not key:
            return None
        record = self.magic_items.get(key)
        if record is None:
            record = {
                "name": "",
                "link": "",
                "types": [],
                "rarities": [],
                "attunements": [],
                "charges_detected": False,
                "charges_max": 0,
                "blocks": [],
            }
        title = str(name or "").strip()
        if title:
            record["name"] = title
        if not str(record.get("name") or "").strip():
            record["name"] = key
        normalized_link = item_path(link) or str(link or "").strip()
        if normalized_link:
            record["link"] = normalized_link
        for field, values in (("types", types), ("rarities", rarities),
                              ("attunements", attunements)):
            if values is None:
                continue
            cleaned = []
            for value in values:
                text = str(value or "").strip()
                if text and text not in cleaned:
                    cleaned.append(text)
            if cleaned or not record.get(field):
                record[field] = cleaned
        if blocks is not None:
            sanitized = sanitize_blocks(blocks)
            if sanitized:
                record["blocks"] = sanitized
                detected, maximum = parse_charge_blocks(sanitized)
                record["charges_detected"] = bool(detected)
                record["charges_max"] = _charges_max_value(maximum)
        self.magic_items[key] = record
        self._propagate_item_charges(key, record)
        return record

    def _propagate_item_charges(self, item_key, record):
        """Передаёт результат парсера экземплярам без ручной настройки."""
        record = record or {}
        detected = bool(record.get("charges_detected"))
        maximum = _charges_max_value(record.get("charges_max"))
        for character in self.characters:
            for instance in character.items:
                if instance.item_id != item_key:
                    continue
                if maximum > 0 and not instance.charges_max_manual:
                    instance.charges_max = maximum
                if not instance.charges_manual:
                    if detected and not instance.charges_enabled:
                        instance.charges_enabled = True
                        instance.charges_current = 0
                    elif not detected and instance.charges_enabled:
                        instance.charges_enabled = False
                instance.charges_current = clamp_charges(
                    instance.charges_current, instance.charges_max)

    def get_character_items(self, character_name):
        character = self.get_character(character_name)
        if character is None:
            return []
        return character.get_items()

    def get_character_item(self, character_name, instance_id):
        character = self.get_character(character_name)
        if character is None:
            return None
        key = str(instance_id or "").strip()
        for instance in character.items:
            if instance.id == key:
                return instance
        return None

    def add_character_item(self, character_name, item_key, name="", link="",
                           types=None, rarities=None, attunements=None,
                           blocks=None):
        """Выдаёт персонажу новый самостоятельный экземпляр предмета."""
        character = self.get_character(character_name)
        key = item_id(item_key)
        if character is None or not key:
            return None
        record = self.cache_magic_item(
            key, name=name, link=link, types=types,
            rarities=rarities, attunements=attunements,
            blocks=blocks) or {}
        max_number = 0
        for existing in character.items:
            if existing.item_id == key and existing.number > max_number:
                max_number = existing.number
        instance = CharacterItem(
            uuid.uuid4().hex, key, character.id, max_number + 1,
            charges_enabled=bool(record.get("charges_detected")),
            charges_manual=False,
            charges_current=0,
            charges_max=_charges_max_value(record.get("charges_max")),
        )
        character.add_item(instance)
        self.save()
        return instance

    def delete_character_item(self, character_name, instance_id):
        character = self.get_character(character_name)
        if character is None:
            return False
        if character.remove_item(str(instance_id or "").strip()):
            self.save()
            return True
        return False

    def character_item_display_name(self, character_name, instance):
        character = self.get_character(character_name)
        if character is None or instance is None:
            return ""
        record = self.magic_items.get(instance.item_id) or {}
        base = str(record.get("name") or "").strip() or instance.item_id
        count = sum(1 for other in character.items
                    if other.item_id == instance.item_id)
        if count <= 1:
            return base
        return "{} №{}".format(base, instance.number)

    def set_character_item_charges_enabled(self, character_name, instance_id,
                                           enabled):
        """Ручное включение/отключение счётчика зарядов у экземпляра."""
        instance = self.get_character_item(character_name, instance_id)
        if instance is None:
            return None
        enabled = bool(enabled)
        if enabled:
            if not instance.charges_max_manual:
                record = self.get_magic_item(instance.item_id) or {}
                maximum = _charges_max_value(record.get("charges_max"))
                if maximum <= 0 and record.get("blocks"):
                    _detected, parsed_max = parse_charge_blocks(
                        record.get("blocks"))
                    maximum = _charges_max_value(parsed_max)
                if maximum > 0:
                    instance.charges_max = maximum
            if not instance.charges_enabled:
                instance.charges_current = 0
            instance.charges_enabled = True
        else:
            instance.charges_enabled = False
        instance.charges_manual = True
        instance.charges_current = clamp_charges(
            instance.charges_current, instance.charges_max)
        self.save()
        return instance

    def set_character_item_charges_current(self, character_name, instance_id,
                                           value):
        """Сохраняет текущее количество зарядов экземпляра (0–99/максимум)."""
        instance = self.get_character_item(character_name, instance_id)
        if instance is None or isinstance(value, bool):
            return None
        try:
            number = int(value)
        except (TypeError, ValueError):
            return None
        instance.charges_current = clamp_charges(
            number, instance.charges_max)
        self.save()
        return instance

    def set_character_item_charges_max(self, character_name, instance_id,
                                       value):
        """Ручное изменение максимума зарядов (0 — максимум неизвестен)."""
        instance = self.get_character_item(character_name, instance_id)
        if instance is None or isinstance(value, bool):
            return None
        if value is None:
            number = 0
        else:
            try:
                number = int(value)
            except (TypeError, ValueError):
                return None
        instance.charges_max = _charges_max_value(number)
        instance.charges_max_manual = True
        instance.charges_current = clamp_charges(
            instance.charges_current, instance.charges_max)
        self.save()
        return instance

    def character_item_charges_text(self, instance):
        if instance is None or not getattr(
                instance, "charges_enabled", False):
            return ""
        return charges_display(
            instance.charges_current, instance.charges_max)

    def character_item_rarity_variants(self, instance):
        """Доступные редкости экземпляра из описания предмета."""
        if instance is None:
            return []
        record = self.magic_items.get(instance.item_id) or {}
        blocks = record.get("blocks") or []
        if not item_rarity.is_varying(
                record.get("rarities") or [], blocks):
            return []
        return item_rarity.variants(blocks)

    def set_character_item_rarity(self, character_name, instance_id,
                                  rarity):
        """Сохраняет выбранную редкость конкретного экземпляра."""
        instance = self.get_character_item(character_name, instance_id)
        if instance is None:
            return None
        value = str(rarity or "").strip()
        if not value:
            instance.rarity = ""
            self.save()
            return instance
        record = self.magic_items.get(instance.item_id) or {}
        blocks = record.get("blocks") or []
        if not item_rarity.is_varying(
                record.get("rarities") or [], blocks):
            return None
        if value not in item_rarity.variants(blocks):
            return None
        instance.rarity = value
        self.save()
        return instance

    def _used_magic_item_ids(self):
        used = set()
        for character in self.characters:
            for instance in character.items:
                if instance.item_id:
                    used.add(instance.item_id)
        return used

    def prune_magic_items(self):
        """Удаляет общий кэш предметов, которые не выданы персонажам."""
        used = self._used_magic_item_ids()
        for key in list(self.magic_items.keys()):
            if key not in used:
                del self.magic_items[key]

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
        for character in self.characters:
            if not character.id:
                character.id = uuid.uuid4().hex
            _normalize_character_items(character)
        self.prune_magic_items()
        for scene in self.scenes:
            _ensure_scene_creature_numbers(scene.get("creatures") or [])
        data = {
            "version": SAVE_VERSION,
            "characters": [
                {
                    "id": character.id,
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
                    "items": [
                        {
                            "id": instance.id,
                            "item_id": instance.item_id,
                            "character_id": instance.character_id,
                            "number": instance.number,
                            "charges_enabled": bool(
                                instance.charges_enabled),
                            "charges_manual": bool(
                                instance.charges_manual),
                            "charges_current": int(
                                instance.charges_current),
                            "charges_max": int(instance.charges_max),
                            "charges_max_manual": bool(
                                instance.charges_max_manual),
                            "rarity": str(instance.rarity or ""),
                        }
                        for instance in character.items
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
            "magic_items": {
                key: {
                    "name": str(record.get("name") or ""),
                    "link": str(record.get("link") or ""),
                    "types": list(record.get("types") or []),
                    "rarities": list(record.get("rarities") or []),
                    "attunements": list(record.get("attunements") or []),
                    "charges_detected": bool(
                        record.get("charges_detected")),
                    "charges_max": _charges_max_value(
                        record.get("charges_max")),
                    "blocks": stored_value(record.get("blocks") or []),
                }
                for key, record in self.magic_items.items()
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
        magic_items = {}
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
            raw_magic_items = data.get("magic_items") or {}
            if isinstance(raw_magic_items, dict):
                for key, value in raw_magic_items.items():
                    if not isinstance(value, dict):
                        continue
                    item_key = item_id(key)
                    if not item_key:
                        item_key = item_id(value.get("link") or "")
                    if not item_key:
                        continue
                    blocks = blocks_from_stored(value.get("blocks"))
                    title = str(value.get("name") or "").strip() or item_key
                    link_value = item_path(value.get("link")) or str(
                        value.get("link") or "").strip()
                    if blocks:
                        detected, maximum = parse_charge_blocks(blocks)
                    else:
                        detected = bool(value.get("charges_detected"))
                        maximum = _charges_max_value(value.get("charges_max"))
                    record = {
                        "name": title,
                        "link": link_value,
                        "types": [str(v) for v in value.get("types") or []],
                        "rarities": [str(v) for v in value.get("rarities") or []],
                        "attunements": [str(v) for v in value.get("attunements") or []],
                        "charges_detected": bool(detected),
                        "charges_max": _charges_max_value(maximum),
                        "blocks": blocks,
                    }
                    magic_items[item_key] = record
        else:
            return

        characters = []
        for item in items:
            if not isinstance(item, dict):
                continue
            character = Character(item.get("name", ""))
            raw_character_id = str(item.get("id") or "").strip()
            if raw_character_id:
                character.id = raw_character_id
            else:
                migrated = True
            for raw_instance in item.get("items") or []:
                if not isinstance(raw_instance, dict):
                    continue
                instance_item_id = item_id(
                    raw_instance.get("item_id")
                    or raw_instance.get("link")
                    or "")
                if not instance_item_id:
                    continue
                instance_id = str(raw_instance.get("id") or "").strip()
                if not instance_id:
                    instance_id = uuid.uuid4().hex
                    migrated = True
                owner_id = str(raw_instance.get("character_id") or "").strip()
                if owner_id != character.id:
                    owner_id = character.id
                    migrated = True
                raw_number = raw_instance.get("number", 0)
                try:
                    number = int(raw_number)
                except (TypeError, ValueError):
                    number = 0
                if number < 0:
                    number = 0
                if raw_number != number:
                    migrated = True
                charge_keys = ("charges_enabled", "charges_manual",
                               "charges_current", "charges_max")
                missing_charges = any(
                    key not in raw_instance for key in charge_keys)
                record = magic_items.get(instance_item_id) or {}
                if all(key not in raw_instance for key in charge_keys):
                    charges_enabled = bool(
                        record.get("charges_detected"))
                    charges_manual = False
                    charges_current = 0
                    charges_max = _charges_max_value(
                        record.get("charges_max"))
                    charges_max_manual = False
                else:
                    charges_enabled = bool(
                        raw_instance.get("charges_enabled", False))
                    charges_manual = bool(
                        raw_instance.get("charges_manual", False))
                    charges_max_manual = bool(
                        raw_instance.get("charges_max_manual", False))
                    if "charges_max_manual" not in raw_instance:
                        migrated = True
                    charges_max = _charges_max_value(
                        raw_instance.get("charges_max", 0))
                    raw_current = raw_instance.get("charges_current", 0)
                    charges_current = clamp_charges(
                        _int_value(raw_current, 0), charges_max)
                    if raw_current != charges_current:
                        migrated = True
                if missing_charges:
                    migrated = True
                rarity_value = str(
                    raw_instance.get("rarity") or "").strip()
                if "rarity" not in raw_instance:
                    migrated = True
                character.add_item(CharacterItem(
                    instance_id, instance_item_id, owner_id, number,
                    charges_enabled=charges_enabled,
                    charges_manual=charges_manual,
                    charges_current=charges_current,
                    charges_max=charges_max,
                    charges_max_manual=charges_max_manual,
                    rarity=rarity_value))
            if _normalize_character_items(character):
                migrated = True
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
        self.magic_items = magic_items
        self.scenes = scenes
        self.prune_descriptions()
        self.prune_creatures()
        self.prune_magic_items()
        if migrated:
            self.save()
