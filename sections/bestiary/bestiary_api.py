"""Данные бестиария dnd.su.

Модуль отделён от интерфейса: остальные части приложения могут получить
список существ через get_bestiary(), не завися от Tkinter. Данные живут
только в памяти и не сохраняются на диск.
"""

import html as html_module
import json
import re
import urllib.request
from dataclasses import dataclass

BESTIARY_PAGE_URL = "https://dnd.su/bestiary/"
BESTIARY_LIST_URL = "https://dnd.su/piece/bestiary/index-list/?content=multiverse"
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
CONNECTION_ERROR_TEXT = "Не удалось подключиться к dnd.su"

_ITEM_BLOCK = "<div class='col list-item__beast"


@dataclass(frozen=True)
class Creature:
    """Существо из внешнего каталога dnd.su."""

    id: str
    name: str
    link: str
    cr: str
    letter: str
    sizes: tuple
    types: tuple

    @property
    def size_text(self):
        return ", ".join(self.sizes)

    @property
    def type_text(self):
        return ", ".join(self.types)


@dataclass(frozen=True)
class Bestiary:
    """Снимок каталога: список существ и порядок категорий источника."""

    creatures: tuple
    size_order: tuple
    type_order: tuple
    letters: tuple
    cr_values: tuple
    size_by_code: dict
    type_by_code: dict
    cr_by_code: dict


_cache = None


def _download(url, timeout):
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read().decode("utf-8", errors="ignore")


def _strip_tags(value):
    return html_module.unescape(re.sub(r"<[^>]+>", " ", value or "")).strip()


def _parse_options_map(page, name):
    """Соответствие кодов фильтра (size/type) их названиям с dnd.su."""
    match = re.search(
        r'name="' + re.escape(name) + r'"[^>]*data-list="([^"]+)"',
        page,
        re.DOTALL,
    )
    if not match:
        return {}, ()
    try:
        groups = json.loads(html_module.unescape(match.group(1)))
    except Exception:
        return {}, ()
    by_code = {}
    order = []
    for group in groups:
        for item in group.get("list", []):
            code = str(item.get("value", "")).strip()
            title = str(item.get("title", "")).strip()
            if not code or not title:
                continue
            by_code[code] = title
            if title not in order:
                order.append(title)
    return by_code, tuple(order)


def _parse_danger_map(page):
    """Коды фильтра danger (10, 11, ...) -> реальные значения CR."""
    match = re.search(
        r'name="danger"[^>]*data-list="([^"]+)"', page, re.DOTALL
    )
    if not match:
        return {}
    try:
        groups = json.loads(html_module.unescape(match.group(1)))
    except Exception:
        return {}
    by_code = {}
    for group in groups:
        for item in group.get("list", []):
            code = str(item.get("value", "")).strip()
            title = str(item.get("title", "")).strip()
            if not code or not title:
                continue
            value = re.split(r"\s*[-–]\s*", title, 1)[0].strip()
            if value:
                by_code[code] = value
    return by_code


def _parse_filter_items(fragment):
    match = re.search(
        r"window\.filterItems\s*=\s*(\{.*?\});?\s*</script>",
        fragment,
        re.DOTALL,
    )
    if not match:
        return {}
    try:
        return json.loads(match.group(1))
    except Exception:
        return {}


def _parse_creatures(fragment, size_by_code, type_by_code, filter_items):
    creatures = []
    for chunk in fragment.split(_ITEM_BLOCK)[1:]:
        head, separator, body = chunk.partition(">")
        if not separator:
            continue
        id_match = re.search(r"data-id='(\d+)'", head)
        letter_match = re.search(r"data-letter='([^']*)'", head)
        title_match = re.search(
            r"<div class='list-item-title'>(.*?)</div>", body, re.DOTALL
        )
        link_match = re.search(r"href='([^']+)'", body)
        cr_match = re.search(
            r"list-mark__danger'>\[<span>([^<]*)</span>\]", body
        )
        if not (id_match and letter_match and title_match and link_match and cr_match):
            continue
        name = re.sub(r"\s+", " ", _strip_tags(title_match.group(1))).strip()
        if not name:
            continue
        creature_id = id_match.group(1)
        info = filter_items.get(creature_id) or {}
        codes = []
        for code in info.get("size") or []:
            code = str(code)
            if code and code not in codes:
                codes.append(code)
        sizes = []
        for code in codes:
            title = size_by_code.get(code) or code
            if title and title not in sizes:
                sizes.append(title)
        type_codes = []
        for code in info.get("type") or []:
            code = str(code)
            if code and code not in type_codes:
                type_codes.append(code)
        types = []
        for code in type_codes:
            title = type_by_code.get(code) or code
            if title and title not in types:
                types.append(title)
        creatures.append(
            Creature(
                id=creature_id,
                name=name,
                link=html_module.unescape(link_match.group(1)).strip(),
                cr=cr_match.group(1).strip(),
                letter=letter_match.group(1).strip().lower(),
                sizes=tuple(sizes),
                types=tuple(types),
            )
        )
    return creatures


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


def cr_sort_key(cr):
    """Сортировка CR: числа по возрастанию, неизвестные значения в конце."""
    value = str(cr or "").strip()
    if not value:
        return (1, 998.0, value)
    if value in ("?", "—", "-"):
        return (2, 999.0, value)
    try:
        if "/" in value:
            numerator, denominator = value.split("/", 1)
            return (0, float(numerator) / float(denominator), value)
        return (0, float(value), value)
    except (TypeError, ValueError, ZeroDivisionError):
        return (1, 997.0, value)


def fetch_bestiary(timeout=25):
    """Загружает каталог с dnd.su. Возвращает (успешно, Bestiary|None)."""
    try:
        page = _download(BESTIARY_PAGE_URL, timeout)
        fragment = _download(BESTIARY_LIST_URL, timeout)
    except Exception:
        return False, None

    size_by_code, size_order = _parse_options_map(page, "size")
    type_by_code, type_order = _parse_options_map(page, "type")
    cr_by_code = _parse_danger_map(page)
    filter_items = _parse_filter_items(fragment)
    creatures = _parse_creatures(
        fragment, size_by_code, type_by_code, filter_items
    )
    if not creatures:
        return False, None

    creatures.sort(key=lambda item: (normalize_name(item.name), item.name.casefold()))
    letters = tuple(sorted({item.letter for item in creatures if item.letter}))
    cr_values = tuple(
        sorted({item.cr for item in creatures if item.cr}, key=cr_sort_key)
    )
    return True, Bestiary(
        creatures=tuple(creatures),
        size_order=size_order,
        type_order=type_order,
        letters=letters,
        cr_values=cr_values,
        size_by_code=size_by_code,
        type_by_code=type_by_code,
        cr_by_code=cr_by_code,
    )


def fetch_filtered_links(url, timeout=20):
    """Ссылки и имена существ с отфильтрованной страницы dnd.su.

    Используется, когда в ссылке есть параметры, которых нет среди наших
    фильтров (kind, alignment и т.п.): источник сам применяет их, а мы
    ограничиваем список полученными существами.
    """
    try:
        page = _download(url, timeout)
    except Exception:
        return False, frozenset(), frozenset()
    links = set()
    names = set()
    for match in re.finditer(
        r"data-cardlink=['\"](/bestiary/[^'\"]+)['\"]", page
    ):
        path = html_module.unescape(match.group(1)).strip()
        if not path:
            continue
        path = path.split("?", 1)[0]
        if not path.endswith("/"):
            path += "/"
        links.add(path)
        chunk = page[match.start():match.start() + 2500]
        title = re.search(
            r'itemprop="name"[^>]*>(.*?)</h2>', chunk, re.DOTALL
        )
        if title:
            value = _strip_tags(title.group(1))
            value = value.split("[", 1)[0].strip()
            if value:
                names.add(value.casefold().replace("ё", "е"))
    if not links:
        for match in re.finditer(
            r"href=['\"](/bestiary/\d+-[^'\"]+)['\"]", page
        ):
            path = html_module.unescape(match.group(1)).strip()
            path = path.split("?", 1)[0]
            if not path.endswith("/"):
                path += "/"
            links.add(path)
    return True, frozenset(links), frozenset(names)


def get_bestiary(force=False):
    """Единая точка доступа к существам для всех разделов приложения.

    Кэш существует только в памяти процесса. При ошибке обновления
    возвращается последний удачный снимок, если он уже был получен.
    """
    global _cache
    if _cache is not None and not force:
        return True, _cache
    ok, data = fetch_bestiary()
    if ok and data is not None:
        _cache = data
        return True, data
    if _cache is not None:
        return False, _cache
    return False, None


def fetch_creature_details(path, timeout=20):
    """Характеристики существа без сохранения в хранилище приложения."""
    from dnd_api import fetch_creature

    return fetch_creature(path, timeout=timeout, sites=("https://dnd.su",))
