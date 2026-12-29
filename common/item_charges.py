"""Определение зарядов магического предмета по его описанию.

Модуль не зависит от Tkinter и используется как настольной, так и
мобильной версиями (в Android есть зеркальная реализация ItemCharges).
Парсер помогает найти явные упоминания механики зарядов, но не заменяет
ручное управление: пользователь всегда может включить или отключить
счётчик у конкретного экземпляра предмета.
"""

import re

MAX_CHARGES = 99

_CHARGE = r"заряд(?:ов|ами|ах|ам|ом|ы|у|е|а)?"
_CHARGE_B = r"(?<![а-яёa-z])" + _CHARGE + r"(?![а-яёa-z])"
_NUMBER = r"(\d{1,3})"
_QUALIFIERS = (
    r"(?:\s+(?:в\s+себе|собой|свои|свой|своих|собственные|собственных|"
    r"внутренние|внутренних|магические|магических|особые|особых|запас|"
    r"запасом|несколько|много|мало)){0,3}"
)
_MODIFIERS = (
    r"(?:\s*(?:до|около|всего|ровно|целых|не\s+более|максимум|"
    r"максимально|на|из))?"
)
_ADJECTIVE = r"(?:\s+[а-яёa-z-]+)?"
_VERBS = (
    r"(?:имеет|имеются|имеется|содержит|содержатся|содержится|вмещает|"
    r"хранит|обладает|располагает|насчитывает|включает|нес[её]т|носит|"
    r"предоставляет)"
)
_SUBJECT_WORDS = (
    r"(?!(?:есть|имеется|имеются|находится|находятся|содержится|"
    r"содержатся|хранится|хранятся|имеет|содержит|обладает|"
    r"располагает|вмещает)(?![а-яёa-z]))[а-яёa-z-]+"
)
_SUBJECT = rf"{_SUBJECT_WORDS}(?:\s+{_SUBJECT_WORDS}){{0,2}}"
_PRESENCE_VERB = (
    r"(?:есть|имеется|имеются|находится|находятся|содержится|содержатся|"
    r"хранится|хранятся)"
)

_NUMBER_PATTERNS = (
    # «Предмет имеет 5 зарядов», «Содержит 10 зарядов», «Обладает 3 зарядами».
    (False, re.compile(
        rf"(?<![а-яёa-z]){_VERBS}(?![а-яёa-z]){_QUALIFIERS}{_MODIFIERS}"
        rf"\s+{_NUMBER}{_ADJECTIVE}\s+{_CHARGE_B}",
        re.IGNORECASE,
    )),
    # «У этого предмета 7 зарядов», «У палочки есть 5 зарядов».
    (False, re.compile(
        rf"(?<![а-яёa-z])у\s+{_SUBJECT}\s+(?:{_PRESENCE_VERB}\s+)?"
        rf"{_MODIFIERS}\s*{_NUMBER}{_ADJECTIVE}\s+{_CHARGE_B}",
        re.IGNORECASE,
    )),
    # «В палочке 7 зарядов», «Внутри предмета находится 5 зарядов».
    (False, re.compile(
        rf"(?<![а-яёa-z])(?:в|внутри)\s+{_SUBJECT}\s+"
        rf"(?:{_PRESENCE_VERB}\s+)?{_MODIFIERS}\s*"
        rf"{_NUMBER}{_ADJECTIVE}\s+{_CHARGE_B}",
        re.IGNORECASE,
    )),
    # «Предмет с 5 зарядами».
    (False, re.compile(
        rf"(?<![а-яёa-z])(?:с|со)\s+{_MODIFIERS}\s*"
        rf"{_NUMBER}{_ADJECTIVE}\s+{_CHARGE_B}",
        re.IGNORECASE,
    )),
    # «Максимальное количество зарядов: 7», «Заряды: 7».
    (True, re.compile(
        rf"(?:максимальное\s+количество|максимальное\s+число|максимум|"
        rf"количество|число|емкость|ёмкость|запас)\s+"
        rf"(?:зарядов\s*)?[:\-—–|=]\s*{_NUMBER}(?:\s*{_CHARGE_B})?",
        re.IGNORECASE,
    )),
    (True, re.compile(
        rf"(?:максимальное\s+количество|максимальное\s+число|максимум|"
        rf"количество|число)\s+зарядов\s+{_NUMBER}(?![0-9])",
        re.IGNORECASE,
    )),
    (True, re.compile(
        rf"(?:^|[:;,(])\s*(?:зарядов|заряды|заряд)\s*[:\-—–|=]\s*"
        rf"{_NUMBER}(?![0-9])",
        re.IGNORECASE,
    )),
    (True, re.compile(
        rf"(?<![а-яёa-z])(?:зарядов|заряды|заряд)\s+(?:у|в|на)\s+"
        rf"[^.,;!?:]{{0,25}}?\s*[:\-—–|=]\s*{_NUMBER}(?![0-9])",
        re.IGNORECASE,
    )),
    (True, re.compile(
        rf"(?:запас(?:ом)?\s+(?:из\s+)?|рассчитан[аоы]?\s+на\s+|"
        rf"емкост[ьи]\s+в\s+|вмещает\s+){_NUMBER}{_ADJECTIVE}\s+{_CHARGE_B}",
        re.IGNORECASE,
    )),
    # «7 зарядов позволяют...» в начале предложения.
    (False, re.compile(
        rf"(?:^|[:;,(])\s*(?:до\s+|всего\s+|максимум\s+)?"
        rf"{_NUMBER}{_ADJECTIVE}\s+{_CHARGE_B}",
        re.IGNORECASE,
    )),
)

_PRESENCE_PATTERNS = (
    re.compile(
        rf"(?<![а-яёa-z]){_VERBS}(?![а-яёa-z]){_QUALIFIERS}\s+{_CHARGE_B}",
        re.IGNORECASE,
    ),
    re.compile(
        rf"(?<![а-яёa-z])у\s+{_SUBJECT}\s+(?:{_PRESENCE_VERB}\s+)?"
        rf"{_QUALIFIERS}\s*{_CHARGE_B}",
        re.IGNORECASE,
    ),
    re.compile(
        rf"(?<![а-яёa-z])(?:в|внутри)\s+{_SUBJECT}\s+"
        rf"(?:{_PRESENCE_VERB}\s+)?{_QUALIFIERS}\s*{_CHARGE_B}",
        re.IGNORECASE,
    ),
    re.compile(
        rf"(?<![а-яёa-z])(?:с|со)\s+{_QUALIFIERS}\s*{_CHARGE_B}",
        re.IGNORECASE,
    ),
    re.compile(
        rf"{_CHARGE_B}\s+(?:не\s+)?(?:восстанавливаются|расходуются|"
        rf"тратятся|используются|можно\s+восстановить)(?![а-яёa-z])",
        re.IGNORECASE,
    ),
)

_NEGATIVE_PATTERNS = (
    re.compile(
        rf"(?<![а-яёa-z])(?:нет|без|лиш[её]н[а-яё]*)(?:\s+[^.,;!?:]{{0,35}})?"
        rf"\s*{_CHARGE_B}",
        re.IGNORECASE,
    ),
    re.compile(
        rf"(?<![а-яёa-z])не\s+(?:имеет|имеют|имеется|имеются|содержит|"
        rf"содержат|содержится|содержатся|обладает|обладают|располагает|"
        rf"располагают|вмещает|вмещают|хранит|хранят|требует|требуют|"
        rf"требуется|требуются|использует|используют|расходует|расходуют|"
        rf"восстанавливает|восстанавливают|нес[её]т|несут|носит|носят|"
        rf"заряжается|заряжаются)(?:\s+[^.,;!?:]{{0,35}})?\s*{_CHARGE_B}",
        re.IGNORECASE,
    ),
    re.compile(
        rf"{_CHARGE_B}(?:\s+[^.,;!?:]{{0,25}})?\s+не\s+"
        rf"(?:требуются|требуется|нужны|нужен)",
        re.IGNORECASE,
    ),
)

_SENTENCE_SPLIT = re.compile(r"[.!?;]+|\n+")


def _blocks_text(blocks):
    """Плоский текст описания предмета из блоков MagicBook."""
    lines = []
    for block in blocks or []:
        if not isinstance(block, dict):
            continue
        runs = block.get("runs") or []
        kind = block.get("type")
        if kind in ("head", "p"):
            lines.append("".join(
                str(run.get("text") or "") for run in runs
                if isinstance(run, dict)))
        elif kind == "param":
            label = "".join(
                str(run.get("text") or "") for run in (block.get("label") or [])
                if isinstance(run, dict))
            value = "".join(
                str(run.get("text") or "") for run in (block.get("value") or [])
                if isinstance(run, dict))
            lines.append((label + " " + value).strip())
        elif kind == "h":
            lines.append(str(block.get("text") or ""))
        elif kind == "list":
            for item in block.get("items") or []:
                lines.append("".join(
                    str(run.get("text") or "") for run in (item or [])
                    if isinstance(run, dict)))
        elif kind == "table":
            for row in block.get("rows") or []:
                lines.append(" | ".join(str(cell) for cell in row))
    return "\n".join(line for line in lines if line)


def parse_charge_text(text):
    """Возвращает (есть_заряды, максимум), максимум 0 — неизвестен."""
    value = str(text or "")
    if not value.strip():
        return False, 0
    detected = False
    general_max = 0
    explicit_max = 0
    for sentence in _SENTENCE_SPLIT.split(value):
        sentence = sentence.strip()
        if not sentence:
            continue
        if any(pattern.search(sentence)
               for pattern in _NEGATIVE_PATTERNS):
            continue
        sentence_found = False
        for explicit, pattern in _NUMBER_PATTERNS:
            for match in pattern.finditer(sentence):
                number = _safe_int(match.group(1))
                if number <= 0 or number > MAX_CHARGES:
                    continue
                if not sentence_found:
                    sentence_found = True
                    detected = True
                if explicit and not explicit_max:
                    explicit_max = number
                elif not explicit and not general_max:
                    general_max = number
        if any(pattern.search(sentence)
               for pattern in _PRESENCE_PATTERNS):
            detected = True
    maximum = explicit_max or general_max
    if not detected and maximum:
        detected = True
    return detected, maximum


def parse_charge_blocks(blocks):
    """Определяет заряды по блокам описания магического предмета."""
    return parse_charge_text(_blocks_text(blocks))


def _safe_int(value, default=0):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def charges_limit(maximum=0):
    """Верхняя граница текущего значения: максимум или 99."""
    known = _safe_int(maximum, 0)
    if known > 0:
        return min(known, MAX_CHARGES)
    return MAX_CHARGES


def parse_max_value(value):
    """Максимум из поля ввода: 0/пусто — неизвестен, None — ошибка."""
    text = str(value if value is not None else "").strip()
    if not text:
        return 0
    if not text.isascii() or not text.isdigit():
        return None
    number = int(text)
    if number == 0:
        return 0
    if 1 <= number <= MAX_CHARGES:
        return number
    return None


def parse_current_value(value, maximum=0):
    """Текущее значение из поля ввода (0–99/максимум) или None."""
    text = str(value if value is not None else "").strip()
    if not text or not text.isascii() or not text.isdigit():
        return None
    number = int(text)
    if 0 <= number <= charges_limit(maximum):
        return number
    return None


def clamp_charges(value, maximum=0):
    """Приводит количество зарядов к допустимому диапазону 0–99/максимум."""
    number = _safe_int(value, 0)
    return max(0, min(number, charges_limit(maximum)))


def charges_display(current, maximum=0):
    """Текст счётчика: «3/7» при известном максимуме, иначе «3»."""
    value = clamp_charges(current, maximum)
    if _safe_int(maximum, 0) > 0:
        return "{}/{}".format(value, charges_limit(maximum))
    return str(value)
