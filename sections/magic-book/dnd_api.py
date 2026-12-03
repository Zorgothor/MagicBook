"""Клиент к сайту dnd.su для поиска заклинаний и загрузки описаний."""

import json
import re
import urllib.request
from html import unescape

from description import blocks_from_creature_html, blocks_from_html, creature_path
from spells import Spell

SPELLS_URL = "https://dnd.su/spells/"
SPELLS_DATA_URL = "https://dnd.su/piece/spells/index-list/"
CONNECTION_ERROR_TEXT = "Не удалось подключиться к dnd.su"
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
CREATURE_SITES = ("https://5e14.dnd.su", "https://dnd.su")


def check_internet(timeout=5.0):
    """Проверяет доступность интернета по сайту dnd.su."""
    try:
        request = urllib.request.Request(SPELLS_URL, headers={"User-Agent": USER_AGENT})
        urllib.request.urlopen(request, timeout=timeout)
        return True
    except Exception:
        return False


def _download(url, timeout):
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read().decode("utf-8", errors="ignore")


def fetch_spells(timeout=20):
    """Загружает заклинания с https://dnd.su/spells/.

    Сайт отдаёт список заклинаний отдельным фрагментом /piece/spells/index-list/,
    внутри которого лежит JSON: window.LIST = {"cards": [...]}.

    Возвращает кортеж (успешно, список_заклинаний).
    """
    try:
        data = _download(SPELLS_DATA_URL, timeout)
    except Exception:
        return False, []

    match = re.search(r"window\.LIST\s*=\s*(\{.*\})\s*;?\s*</script>", data, re.DOTALL)
    if not match:
        return False, []

    try:
        payload = json.loads(match.group(1))
    except Exception:
        return False, []

    spells = []
    for index, card in enumerate(payload.get("cards", []), start=1):
        title = str(card.get("title") or "").strip()
        if not title:
            continue
        level_raw = str(card.get("level", "1")).strip()
        is_curse = level_raw.lower() == "заговор" or card.get("item_prefix") == 0
        if is_curse:
            level = 0
        elif level_raw.isdigit():
            level = int(level_raw)
        else:
            level = 1
        link = str(card.get("link") or "").strip()
        spells.append(Spell(index, title, level, is_curse, link=link))
    return True, spells


def fetch_spell_description(link, timeout=20):
    """Загружает страницу заклинания и возвращает (успешно, блоки описания).

    На странице заклинания параметры и описание лежат в блоке
    <div class="card__body new-article" itemprop="articleBody">.
    Блоки сохраняют структуру сайта: заголовок, параметры, абзацы,
    подзаголовки, списки и таблицы.
    """
    if not link:
        return False, []
    url = link if str(link).startswith("http") else "https://dnd.su" + str(link)
    try:
        page = _download(url, timeout)
    except Exception:
        return False, []

    match = re.search(
        r'<div class="card__body new-article"[^>]*>(.*?)</div>\s*<div class="card__footer">',
        page,
        re.DOTALL,
    )
    if not match:
        return False, []

    blocks = blocks_from_html(match.group(1))
    if not blocks:
        return False, []
    return True, blocks


def _creature_name(page):
    """Имя существа из заголовка страницы бестиария."""
    match = re.search(r'<span[^>]*data-copy="([^"]+)"', page, re.DOTALL)
    if not match:
        match = re.search(r"<h1[^>]*>(.*?)</h1>", page, re.DOTALL)
    if not match:
        match = re.search(r"<title[^>]*>(.*?)</title>", page, re.DOTALL)
    if not match:
        return ""
    name = unescape(re.sub(r"<[^>]+>", " ", match.group(1)))
    name = re.sub(r"\s+", " ", name).strip()
    for separator in (" — ", " – ", " / "):
        if separator in name:
            name = name.split(separator, 1)[0].strip()
    return name


def fetch_creature(path, timeout=20, sites=CREATURE_SITES):
    """Загружает характеристики существа из бестиария.

    Сначала пробует редакцию 5e14 (https://5e14.dnd.su), затем основной сайт
    (https://dnd.su) — так находятся и хоумбрю-существа.

    Возвращает (успешно, {"name": ..., "link": ..., "blocks": [...]}).
    """
    key = creature_path(path)
    if not key:
        return False, None
    for site in sites:
        try:
            page = _download(site + key, timeout)
        except Exception:
            continue
        match = re.search(
            r'<div class="card__body new-article"[^>]*>(.*?)</div>\s*<div class="card__footer">',
            page,
            re.DOTALL,
        )
        if not match:
            continue
        blocks = blocks_from_creature_html(match.group(1))
        if not blocks:
            continue
        name = _creature_name(page) or key
        return True, {"name": name, "link": key, "blocks": blocks}
    return False, None
