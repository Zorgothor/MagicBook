"""Общая нормализация имён существ боевых сцен."""

import re

NUMBER_SUFFIX = re.compile(r"\s+№\s*\d+\s*$")


def base_creature_name(value):
    """Имя существа без порядкового номера «№ 2» на конце."""
    return NUMBER_SUFFIX.sub("", str(value or "").strip()).strip()
