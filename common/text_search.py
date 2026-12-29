"""Общие функции поиска по названиям каталогов MagicBook."""

import re


def normalize_name(name):
    """Ключ русской алфавитной сортировки (ё стоит рядом с е)."""
    value = str(name or "").casefold().replace("ё", "е")
    return re.sub(r"^[^0-9a-zа-я]+", "", value)


def matches_name(name, query):
    """Проверяет, что в названии есть все слова запроса.

    Порядок слов и регистр не важны: "дракон красный" найдёт
    "Древний Красный Дракон". Сравнение идёт по подстроке, поэтому
    запрос может быть любым словом названия, а не только его началом.
    """
    value = str(name or "").casefold().replace("ё", "е")
    tokens = [
        token.replace("ё", "е")
        for token in str(query or "").casefold().split()
        if token
    ]
    if not tokens:
        return True
    return all(token in value for token in tokens)


def search_rank(name, query):
    """Ранг совпадения названия с запросом (0 — точное, 3 — прочее)."""
    wanted = normalize_name(query)
    if not wanted:
        return 0
    value = normalize_name(name)
    if value == wanted:
        return 0
    if value.startswith(wanted):
        return 1
    if wanted in value:
        return 2
    return 3
