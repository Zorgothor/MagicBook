"""Каталог магических предметов dnd.su.

Модуль не зависит от Tkinter: каталог и подробные описания доступны другим
разделам через get_catalog(), get_item() и get_item_details(). Каталог
кэшируется в памяти процесса, описания предметов — в отдельном кэше, чтобы
повторно не загружать одни и те же данные.
"""

import html as html_module
import re
import threading
from dataclasses import dataclass

from description import blocks_from_html, item_id, item_path
from dnd_parsing import (
    article_html,
    page_name,
    parse_filter_items,
    parse_options_map,
    strip_tags,
)
from net import CONNECTION_ERROR_TEXT, download as _download
from text_search import normalize_name

ITEMS_PAGE_URL = "https://dnd.su/items/"
ITEMS_LIST_URL = "https://dnd.su/piece/items/index-list/"
_ITEM_BLOCK = "<div class='col list-item__spell for_filter'"


@dataclass(frozen=True)
class MagicItem:
    """Магический предмет из каталога dnd.su."""

    id: str
    name: str
    link: str
    letter: str
    types: tuple
    rarities: tuple
    attunements: tuple

    @property
    def type_text(self):
        return ", ".join(self.types)

    @property
    def rarity_text(self):
        return ", ".join(self.rarities)

    @property
    def attunement_text(self):
        return ", ".join(self.attunements)

    @property
    def requires_attunement(self):
        return any(title.casefold().startswith("требуется")
                   for title in self.attunements)


@dataclass(frozen=True)
class MagicItemsCatalog:
    """Снимок каталога предметов и порядок категорий источника."""

    items: tuple
    type_order: tuple
    rarity_order: tuple
    attunement_order: tuple
    letters: tuple
    type_by_code: dict
    rarity_by_code: dict
    attunement_by_code: dict


_cache = None
_by_id = {}
_details_cache = {}
_details_lock = threading.Lock()


def _titles(codes, by_code):
    result = []
    for code in codes or []:
        code = str(code)
        title = by_code.get(code) or code
        if title and title not in result:
            result.append(title)
    return tuple(result)


def _parse_items(fragment, type_by_code, rarity_by_code,
                 attunement_by_code, filter_items):
    items = []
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
        if not (id_match and letter_match and title_match and link_match):
            continue
        name = re.sub(r"\s+", " ", strip_tags(title_match.group(1))).strip()
        if not name:
            continue
        item_id = id_match.group(1)
        info = filter_items.get(item_id) or {}
        link = html_module.unescape(link_match.group(1)).strip()
        link = item_path(link) or link
        items.append(MagicItem(
            id=item_id,
            name=name,
            link=link,
            letter=letter_match.group(1).strip().lower(),
            types=_titles(info.get("type"), type_by_code),
            rarities=_titles(info.get("quality"), rarity_by_code),
            attunements=_titles(info.get("attunement"), attunement_by_code),
        ))
    return items


def normalize_item_id(value):
    """Устойчивый числовой id предмета из id, ссылки или пути dnd.su."""
    return item_id(value)


def fetch_catalog(timeout=25):
    """Загружает каталог магических предметов. Возвращает (успешно, каталог)."""
    try:
        page = _download(ITEMS_PAGE_URL, timeout)
        fragment = _download(ITEMS_LIST_URL, timeout)
    except Exception:
        return False, None

    type_by_code, type_order = parse_options_map(page, "type")
    rarity_by_code, rarity_order = parse_options_map(page, "quality")
    attunement_by_code, attunement_order = parse_options_map(
        page, "attunement")
    filter_items = parse_filter_items(fragment)
    items = _parse_items(
        fragment, type_by_code, rarity_by_code, attunement_by_code,
        filter_items,
    )
    if not items:
        return False, None

    items.sort(key=lambda item: (normalize_name(item.name),
                                 item.name.casefold()))
    letters = tuple(sorted({item.letter for item in items if item.letter}))
    catalog = MagicItemsCatalog(
        items=tuple(items),
        type_order=type_order,
        rarity_order=rarity_order,
        attunement_order=attunement_order,
        letters=letters,
        type_by_code=type_by_code,
        rarity_by_code=rarity_by_code,
        attunement_by_code=attunement_by_code,
    )
    return True, catalog


def _remember_catalog(data):
    global _cache, _by_id
    _cache = data
    _by_id = {item.id: item for item in data.items}


def get_catalog(force=False):
    """Единая точка доступа к каталогу предметов для всех разделов.

    При ошибке обновления возвращается последний удачный снимок, если он
    уже был получен. Каталог хранится только в памяти процесса.
    """
    if _cache is not None and not force:
        return True, _cache
    ok, data = fetch_catalog()
    if ok and data is not None:
        _remember_catalog(data)
        return True, data
    if _cache is not None:
        return False, _cache
    return False, None


def get_cached_item(identifier):
    """Предмет из уже загруженного каталога (без сетевых запросов)."""
    item_id = normalize_item_id(identifier)
    if item_id and item_id in _by_id:
        return _by_id[item_id]
    if _cache is None:
        return None
    path = item_path(identifier)
    raw = str(identifier or "").strip()
    for item in _cache.items:
        if (path and item.link == path) or (raw and item.link == raw):
            return item
    return None


def get_item(identifier):
    """Возвращает магический предмет по устойчивому id или ссылке."""
    cached = get_cached_item(identifier)
    if cached is not None:
        return cached
    if _cache is None:
        get_catalog(False)
        return get_cached_item(identifier)
    return None


def fetch_item_details(identifier, timeout=20):
    """Загружает полное описание предмета. Возвращает (успешно, словарь|None)."""
    item = get_item(identifier)
    item_id = normalize_item_id(identifier)
    link = ""
    if item is not None:
        link = item.link
    else:
        link = item_path(identifier)
        if not link and item_id:
            link = "/items/{}/".format(item_id)
    if not link:
        return False, None
    url = link if link.startswith("http") else "https://dnd.su" + link
    try:
        page = _download(url, timeout)
    except Exception:
        return False, None
    body = article_html(page)
    if not body:
        return False, None
    blocks = blocks_from_html(body)
    if not blocks:
        return False, None
    name = page_name(page) or (item.name if item is not None else link)
    details = {
        "id": item_id or (item.id if item is not None else ""),
        "name": name,
        "link": link,
        "blocks": blocks,
    }
    return True, details


def get_cached_item_details(identifier):
    """Возвращает ранее загруженное описание предмета или None."""
    key = normalize_item_id(identifier)
    if not key:
        path = item_path(identifier)
        key = normalize_item_id(path)
    if not key:
        return None
    with _details_lock:
        return _details_cache.get(key)


def get_item_details(identifier, timeout=20):
    """Описание предмета из кэша или с dnd.su (с сохранением в кэш)."""
    key = normalize_item_id(identifier)
    if key:
        with _details_lock:
            cached = _details_cache.get(key)
        if cached is not None:
            return True, cached
    ok, details = fetch_item_details(identifier, timeout)
    if ok and details:
        cache_key = details.get("id") or key
        if cache_key:
            with _details_lock:
                _details_cache[cache_key] = details
        return True, details
    if key:
        with _details_lock:
            cached = _details_cache.get(key)
        if cached is not None:
            return True, cached
    return False, None
