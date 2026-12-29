"""Общие хелперы разбора HTML-страниц dnd.su.

Используются клиентами заклинаний, бестиария и магических предметов, чтобы
не дублировать извлечение опций фильтров, filterItems, тела статьи и имени.
"""

import html as html_module
import json
import re
from html import unescape

_ARTICLE_RE = re.compile(
    r'<div class="card__body new-article"[^>]*>(.*?)</div>\s*'
    r'<div class="card__footer">',
    re.DOTALL,
)
_FILTER_ITEMS_RE = re.compile(
    r"window\.filterItems\s*=\s*(\{.*?\})\s*;", re.DOTALL
)


def strip_tags(value):
    return html_module.unescape(re.sub(r"<[^>]+>", " ", value or "")).strip()


def parse_options_map(page, name):
    """Соответствие кодов фильтра (data-list) их названиям с dnd.su."""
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


def parse_filter_items(fragment):
    """Разбирает window.filterItems = {...}; из фрагмента списка."""
    match = _FILTER_ITEMS_RE.search(fragment or "")
    if not match:
        return {}
    try:
        return json.loads(match.group(1))
    except Exception:
        return {}


def article_html(page):
    """Возвращает HTML тела статьи card__body new-article или пустую строку."""
    match = _ARTICLE_RE.search(page or "")
    return match.group(1) if match else ""


def page_name(page, fallback=""):
    """Имя сущности из заголовка страницы dnd.su."""
    match = re.search(r'<span[^>]*data-copy="([^"]+)"', page or "", re.DOTALL)
    if not match:
        match = re.search(r"<h1[^>]*>(.*?)</h1>", page or "", re.DOTALL)
    if not match:
        match = re.search(r"<title[^>]*>(.*?)</title>", page or "", re.DOTALL)
    if not match:
        return fallback
    name = unescape(re.sub(r"<[^>]+>", " ", match.group(1)))
    name = re.sub(r"\s+", " ", name).strip()
    for separator in (" — ", " – ", " / "):
        if separator in name:
            name = name.split(separator, 1)[0].strip()
    return name or fallback
