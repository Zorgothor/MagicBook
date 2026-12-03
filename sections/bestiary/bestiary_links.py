"""Разбор ссылок D&D.su, ведущих в Бестиарий.

Модуль не знает о Tkinter: он превращает внешний URL в набор внутренних
фильтров и, при необходимости, в набор разрешённых ссылок на существ.
"""

import re
from dataclasses import dataclass, field
from urllib.parse import parse_qs, parse_qsl, urlencode, urlparse

CREATURE_RE = re.compile(r"^/(?:homebrew/)?bestiary/\d+-[^/]+/?$")
ALLOWED_HOSTS = ("", "dnd.su", "www.dnd.su", "5e14.dnd.su")


@dataclass
class BestiaryLink:
    creature: str = ""
    filters: dict = field(default_factory=dict)
    unsupported: dict = field(default_factory=dict)
    raw_query: dict = field(default_factory=dict)
    url: str = ""

    @property
    def has_extra(self):
        return bool(self.unsupported)


def _values(raw_values):
    result = []
    for raw in raw_values or []:
        for part in str(raw).split("|"):
            value = part.strip()
            if value and value not in result:
                result.append(value)
    return result


def normalize_creature_path(href):
    """Возвращает путь конкретного существа или пустую строку."""
    parsed = urlparse(str(href or "").strip())
    host = parsed.netloc.lower()
    if host not in ALLOWED_HOSTS:
        return ""
    path = parsed.path or ""
    if not CREATURE_RE.match(path):
        return ""
    if not path.endswith("/"):
        path += "/"
    return path


def is_bestiary_filter_href(href):
    parsed = urlparse(str(href or "").strip())
    host = parsed.netloc.lower()
    if host not in ("", "dnd.su", "www.dnd.su"):
        return False
    path = parsed.path or ""
    if path not in ("/bestiary/", "/bestiary"):
        return False
    return bool(parsed.query)


def parse_bestiary_link(href, data):
    """Разбирает ссылку на Бестиарий.

    data — снимок Bestiary с картами кодов size/type/danger. Возвращает
    BestiaryLink с внутренними фильтрами и списком неподдерживаемых
    параметров (их можно применить через исходную страницу dnd.su).
    """
    href = str(href or "").strip()
    link = BestiaryLink(url=href)
    creature = normalize_creature_path(href)
    if creature:
        link.creature = creature
        return link
    if not is_bestiary_filter_href(href):
        return link

    parsed = urlparse(href)
    query = parse_qs(parsed.query, keep_blank_values=True)
    link.raw_query = query

    filters = {"letter": [], "cr": [], "size": [], "type": []}
    unsupported = {}

    letter_values = _values(query.get("letter", []))
    if letter_values:
        filters["letter"] = [value.lower() for value in letter_values]

    danger_codes = _values(query.get("danger", []))
    for code in danger_codes:
        value = data.cr_by_code.get(code)
        if value:
            if value not in filters["cr"]:
                filters["cr"].append(value)
        else:
            unsupported.setdefault("danger", []).append(code)

    type_codes = _values(query.get("type", []))
    for code in type_codes:
        value = data.type_by_code.get(code)
        if value:
            if value not in filters["type"]:
                filters["type"].append(value)
        else:
            unsupported.setdefault("type", []).append(code)

    size_codes = _values(query.get("size", []))
    for code in size_codes:
        value = data.size_by_code.get(code)
        if value:
            if value not in filters["size"]:
                filters["size"].append(value)
        else:
            unsupported.setdefault("size", []).append(code)

    known = {"letter", "danger", "type", "size"}
    for name, raw_values in query.items():
        if name in known:
            continue
        values = _values(raw_values)
        if values:
            unsupported[name] = values

    link.filters = {
        key: tuple(values) for key, values in filters.items() if values
    }
    link.unsupported = unsupported
    return link


def describe_unsupported(unsupported):
    """Человекочитаемое описание параметров, которых нет в наших фильтрах."""
    if not unsupported:
        return ""
    parts = []
    for name, values in unsupported.items():
        parts.append("{}={}".format(name, "|".join(values)))
    return ", ".join(parts)


def filtered_page_url(href):
    """URL исходной страницы для применения «прочих» фильтров dnd.su."""
    parsed = urlparse(str(href or "").strip())
    pairs = parse_qsl(parsed.query, keep_blank_values=True)
    url = "https://dnd.su/bestiary/"
    if pairs:
        url += "?" + urlencode(pairs)
    return url
