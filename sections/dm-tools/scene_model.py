"""Модель боевой сцены: подписи, HP, порядок инициативы."""

import re

TITLE = "Инструменты Мастера"
SCENES_TITLE = "Боевые сцены"
EMPTY_SCENES = "Сцен пока нет. Создайте первую боевую сцену."
EMPTY_CREATURES = "В сцене пока нет участников."

_NUMBER_SUFFIX = re.compile(r"\s+№\s*\d+\s*$")


def _base_creature_name(value):
    text = str(value or "").strip()
    return _NUMBER_SUFFIX.sub("", text).strip()


def _scene_int(value, default=-1):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def scene_creature_hp_text(creature):
    if not isinstance(creature, dict):
        return "—/— HP"
    max_hp = _scene_int(creature.get("max_hp"))
    if max_hp <= 0:
        return "—/— HP"
    hp = max(0, min(_scene_int(creature.get("hp"), max_hp), max_hp))
    return "{}/{} HP".format(hp, max_hp)


def scene_creature_dead(creature):
    if not isinstance(creature, dict):
        return False
    max_hp = _scene_int(creature.get("max_hp"))
    if max_hp <= 0:
        return False
    return _scene_int(creature.get("hp"), max_hp) <= 0


def scene_creature_is_player(creature):
    if not isinstance(creature, dict):
        return False
    return str(creature.get("type") or "") == "player"


def scene_creature_initiative(creature):
    if not isinstance(creature, dict):
        return 0
    return max(0, min(_scene_int(creature.get("initiative"), 0), 99))


def scene_initiative_visible(creature):
    """Участник показывается в порядке инициативы."""
    if scene_creature_initiative(creature) <= 0:
        return False
    if scene_creature_is_player(creature):
        return True
    return not scene_creature_dead(creature)


def scene_initiative_order(creatures):
    items = [item for item in (creatures or [])
             if isinstance(item, dict) and scene_initiative_visible(item)]
    items.sort(key=lambda item: (
        -scene_creature_initiative(item),
        str(item.get("name") or "").casefold(),
    ))
    return items


def scene_creature_labels(creatures):
    """Подписи существ сцены: одинаковые существа получают постоянные номера."""
    items = list(creatures or [])
    bases = {}
    for creature in items:
        if not isinstance(creature, dict):
            creature = {}
        link = str(creature.get("link") or "").strip()
        name = _base_creature_name(creature.get("name"))
        key = link or name.casefold()
        if key not in bases:
            bases[key] = name or link or "Существо"

    labels = []
    for creature in items:
        if not isinstance(creature, dict):
            creature = {}
        link = str(creature.get("link") or "").strip()
        name = _base_creature_name(creature.get("name"))
        key = link or name.casefold()
        base = bases.get(key) or "Существо"
        number = _scene_int(creature.get("number"), 0)
        if number > 0:
            labels.append("{} №{}".format(base, number))
        else:
            labels.append(base)
    return labels
