"""Варианты редкости для предметов с «Редкость варьируется»."""

import re

VARIES = "Редкость варьируется"

ORDER = (
    "Обычный", "Необычный", "Редкий", "Очень редкий",
    "Легендарный", "Артефакт",
)

_FORMS = (
    r"очень\s+редк(?:ий|ая|ое|ие|ого|ому|им|ом|ую|ой|их|ими)",
    r"необычн(?:ый|ая|ое|ые|ого|ому|ым|ом|ую|ой|ых|ыми)",
    r"обычн(?:ый|ая|ое|ые|ого|ому|ым|ом|ую|ой|ых|ыми)",
    r"редк(?:ий|ая|ое|ие|ого|ому|им|ом|ую|ой|их|ими)",
    r"легендарн(?:ый|ая|ое|ые|ого|ому|ым|ом|ую|ой|ых|ыми)",
    r"артефакт(?:ный|ная|ное|ные|ного|ному|ным|ном|ную|ной|ных|ными)?",
)

RARITY_TOKEN = re.compile(
    r"(?<![а-я])(?:" + "|".join(_FORMS) + r")(?![а-я])"
)
FULL_RARITY = re.compile(
    r"^\s*(?:" + "|".join(_FORMS) + r")\s*[.,;]?\s*$"
)
PARENTHESES = re.compile(r"\(([^()]{1,160})\)")


def _normalize(value):
    text = str(value or "")
    for char in ("\u00a0", "\u2007", "\u2009", "\u202f"):
        text = text.replace(char, " ")
    text = (text.replace("\u00ad", "").replace("\u200b", "")
            .replace("\ufeff", "").replace("ё", "е").replace("Ё", "Е"))
    return re.sub(r"\s+", " ", text).strip().casefold()


def _runs_text(runs):
    return "".join(str((run or {}).get("text") or "") for run in (runs or []))


def _canonical(value):
    if value.startswith("очень"):
        return "Очень редкий"
    if value.startswith("необыч"):
        return "Необычный"
    if value.startswith("обычн"):
        return "Обычный"
    if value.startswith("легендар"):
        return "Легендарный"
    if value.startswith("редк"):
        return "Редкий"
    if value.startswith("артефакт"):
        return "Артефакт"
    return ""


def _add_tokens(target, text):
    for match in RARITY_TOKEN.finditer(_normalize(text)):
        canonical = _canonical(match.group(0))
        if canonical:
            target.add(canonical)


def _add_exact(target, text):
    value = _normalize(text)
    if value and FULL_RARITY.match(value):
        canonical = _canonical(value)
        if canonical:
            target.add(canonical)


def _add_parenthesized(target, text):
    for match in PARENTHESES.finditer(str(text or "")):
        _add_exact(target, match.group(1))


def _description_varies(blocks):
    for block in blocks or []:
        if not isinstance(block, dict):
            continue
        if block.get("type") != "head":
            continue
        text = _normalize(_runs_text(block.get("runs")))
        if "редкость варьируется" in text or "качество варьируется" in text:
            return True
    return False


def is_varying(rarities, blocks=None):
    """Проверяет, что предмет может иметь несколько редкостей."""
    if blocks:
        return _description_varies(blocks)
    for rarity in rarities or []:
        value = _normalize(rarity)
        if "редкость варьируется" in value or "качество варьируется" in value:
            return True
    return False


def variants(blocks):
    """Возвращает доступные редкости из описания предмета."""
    if not blocks or not _description_varies(blocks):
        return []
    found = set()
    for block in blocks:
        if not isinstance(block, dict):
            continue
        kind = block.get("type")
        if kind == "head":
            _add_tokens(found, _runs_text(block.get("runs")))
        elif kind == "table":
            for row in block.get("rows") or []:
                if not isinstance(row, list):
                    continue
                for cell in row:
                    _add_exact(found, cell)
        elif kind == "p":
            _add_parenthesized(found, _runs_text(block.get("runs")))
        elif kind == "h":
            _add_parenthesized(found, block.get("text"))
        elif kind == "list":
            for item in block.get("items") or []:
                _add_parenthesized(found, _runs_text(item))
    return sorted(found, key=lambda value: (
        ORDER.index(value) if value in ORDER else len(ORDER), value))
