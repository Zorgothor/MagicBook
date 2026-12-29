"""Разбор описаний dnd.su в структурированные блоки.

Формат блоков общий для настольной и мобильной версий:

    {"type": "head",  "runs": [...]}                  — «8 уровень, преобразование»
    {"type": "param", "label": [...], "value": [...]} — «Время накладывания: 10 минут»
    {"type": "p",     "runs": [...]}                  — абзац
    {"type": "h",     "text": "..."}                  — подзаголовок («Осадки»)
    {"type": "list",  "items": [[...], ...]}          — маркированный список
    {"type": "table", "header": true, "rows": [[...]]} — таблица

Фрагмент текста (run): {"text": "...", "bold": true, "italic": true, "sup": true}.
Если фрагмент — имя существа из бестиария, у него есть поле
"creature" с нормализованным путём, например "/bestiary/70-manes/".

Страницы существ разбираются тем же парсером в режиме creature=True:
строки характеристик становятся параметрами, блок «Сила/Ловкость/...»
превращается в таблицу, а разделы «Действия» и «Описание» — в заголовки
и абзацы.
"""

import random
import re
from html import unescape
from html.parser import HTMLParser

from links import is_bestiary_filter_href

BLOCK_HEAD = "head"
BLOCK_PARAM = "param"
BLOCK_PARAGRAPH = "p"
BLOCK_HEADING = "h"
BLOCK_LIST = "list"
BLOCK_TABLE = "table"

DICE_PATTERN = re.compile(
    r"(?<![\w])(\d{0,3})\s*[кk]\s*(\d{1,4})"
    r"(?:\s*([+\-−])\s*(\d{1,5}))?"
    r"(?:\s*[×x*]\s*(\d{1,5}))?(?![\w])",
    re.IGNORECASE,
)


def parse_dice(text):
    """Возвращает параметры броска для токена вида 2к6+3 или None."""
    value = str(text or "")
    match = DICE_PATTERN.fullmatch(value)
    if not match:
        return None
    try:
        count = int(match.group(1) or 1)
        sides = int(match.group(2))
        bonus = int(match.group(4) or 0)
        multiplier = int(match.group(5) or 1)
    except (TypeError, ValueError):
        return None
    if match.group(3) == "-" or match.group(3) == "−":
        bonus = -bonus
    if count <= 0 or sides <= 0 or count > 1000 or sides > 1000:
        return None
    if multiplier <= 0 or multiplier > 10000:
        return None
    return {
        "count": count,
        "sides": sides,
        "bonus": bonus,
        "multiplier": multiplier,
    }


def roll_dice_details(dice, rng=None):
    """Бросает кости и возвращает сумму и признак критического d20.

    Критическим считается бросок, в котором хотя бы одна кость d20
    выпала на 20. Модификаторы и множитель на признак крита не влияют:
    важен именно натуральный результат кости.
    """
    info = dice if isinstance(dice, dict) else {}
    count = int(info.get("count") or 1)
    sides = int(info.get("sides") or 1)
    bonus = int(info.get("bonus") or 0)
    multiplier = int(info.get("multiplier") or 1)
    generator = rng or random.SystemRandom()
    rolls = [generator.randint(1, sides) for _ in range(count)]
    critical = sides == 20 and 20 in rolls
    return {
        "total": sum(rolls) * multiplier + bonus,
        "critical": critical,
    }


def roll_dice(dice, rng=None):
    """Честно бросает кости и возвращает итоговую сумму."""
    return roll_dice_details(dice, rng)["total"]


def split_dice_runs(runs):
    """Разбивает текстовые фрагменты на обычный текст и интерактивные кости."""
    result = []
    for run in runs or []:
        if not isinstance(run, dict):
            continue
        text = str(run.get("text") or "")
        if (not text or run.get("br") or run.get("creature")
                or run.get("spell") or run.get("item")
                or run.get("bestiary")):
            result.append(dict(run))
            continue
        position = 0
        found = False
        for match in DICE_PATTERN.finditer(text):
            info = parse_dice(match.group(0))
            if info is None:
                continue
            found = True
            if match.start() > position:
                plain = dict(run)
                plain["text"] = text[position:match.start()]
                result.append(plain)
            dice_run = dict(run)
            dice_run["text"] = match.group(0)
            dice_run["dice"] = info
            result.append(dice_run)
            position = match.end()
        if not found:
            result.append(dict(run))
        elif position < len(text):
            tail = dict(run)
            tail["text"] = text[position:]
            result.append(tail)
    return result


_CREATURE_PATH = re.compile(r"^/(?:homebrew/)?bestiary/\d[^/?#]*/?$", re.IGNORECASE)
_SPELL_PATH = re.compile(r"^/(?:homebrew/)?spells/\d[^/?#]*/?$", re.IGNORECASE)
_ITEM_PATH = re.compile(r"^/(?:homebrew/)?items/\d[^/?#]*/?$", re.IGNORECASE)
_ABSOLUTE_URL = re.compile(r"^https?://([^/]+)(/.*)$", re.IGNORECASE)


def _normalize_path(href, pattern):
    value = unescape(str(href or "")).strip()
    if value.startswith("//"):
        value = "http:" + value
    match = _ABSOLUTE_URL.match(value)
    if match:
        host = match.group(1).lower()
        if host != "dnd.su" and not host.endswith(".dnd.su"):
            return ""
        value = match.group(2)
    value = value.split("#", 1)[0]
    if "?" in value:
        return ""
    if not pattern.match(value):
        return ""
    return value if value.endswith("/") else value + "/"


def creature_path(href):
    """Нормализует ссылку на существо в путь вида /bestiary/70-manes/.

    Ссылки-фильтры (например, /bestiary/?search=...) и ссылки на другие
    разделы сайта возвращают пустую строку.
    """
    return _normalize_path(href, _CREATURE_PATH)


def spell_path(href):
    """Нормализует ссылку на заклинание в путь вида /spells/307-light/."""
    return _normalize_path(href, _SPELL_PATH)


def item_path(href):
    """Нормализует ссылку на магический предмет: /items/2337-abracadabrus/."""
    return _normalize_path(href, _ITEM_PATH)


ITEM_ID_RE = re.compile(r"/items/(\d+)(?:[-/?#]|$)")
ITEM_ID_RAW_RE = re.compile(r"^(\d+)(?:[-/?#]|$)")


def item_id(value):
    """Устойчивый числовой id магического предмета dnd.su."""
    text = str(value or "").strip()
    if not text:
        return ""
    path = item_path(text)
    match = ITEM_ID_RE.search(path or text)
    if match:
        return match.group(1)
    match = ITEM_ID_RAW_RE.match(text)
    return match.group(1) if match else ""


def creature_links(blocks):
    """Пути существ из блоков описания: {путь: текст ссылки}."""
    result = {}
    for block in blocks or []:
        if not isinstance(block, dict):
            continue
        runs = []
        if block.get("type") in (BLOCK_HEAD, BLOCK_PARAGRAPH):
            runs = block.get("runs") or []
        elif block.get("type") == BLOCK_PARAM:
            runs = list(block.get("label") or []) + list(block.get("value") or [])
        elif block.get("type") == BLOCK_LIST:
            for item in block.get("items") or []:
                runs.extend(item or [])
        for run in runs:
            if not isinstance(run, dict):
                continue
            path = str(run.get("creature") or "").strip()
            if not path:
                continue
            text = str(run.get("text") or "").strip()
            if path not in result or (not result[path] and text):
                result[path] = text
    return result


def plain_blocks(text):
    """Один абзац из обычного текста (подсказки, ошибки, загрузка)."""
    value = str(text or "").strip()
    if not value:
        return []
    return [{"type": BLOCK_PARAGRAPH, "runs": [{"text": value}]}]


def runs_text(runs):
    if not isinstance(runs, list):
        return ""
    return "".join(str(run.get("text", "")) for run in runs if isinstance(run, dict))


def creature_hit_points(blocks):
    """Максимальное здоровье из карточки существа (поле «Хиты»)."""
    for block in blocks or []:
        if not isinstance(block, dict) or block.get("type") != BLOCK_PARAM:
            continue
        label = runs_text(block.get("label")).rstrip(":").strip().casefold()
        if label not in ("хиты", "hit points", "hp"):
            continue
        value = runs_text(block.get("value"))
        match = re.search(r"\d+", value)
        if match:
            return int(match.group())
    return None


def blocks_to_text(blocks):
    """Плоское текстовое представление блоков (для тестов и отладки)."""
    lines = []
    for block in blocks or []:
        if not isinstance(block, dict):
            continue
        kind = block.get("type")
        if kind == BLOCK_HEAD:
            lines.append(runs_text(block.get("runs")))
        elif kind == BLOCK_PARAM:
            label = runs_text(block.get("label"))
            value = runs_text(block.get("value"))
            lines.append((label + " " + value).strip())
        elif kind == BLOCK_PARAGRAPH:
            lines.append(runs_text(block.get("runs")))
        elif kind == BLOCK_HEADING:
            lines.append("\n" + str(block.get("text") or ""))
        elif kind == BLOCK_LIST:
            for item in block.get("items") or []:
                lines.append("• " + runs_text(item))
        elif kind == BLOCK_TABLE:
            for row in block.get("rows") or []:
                lines.append(" | ".join(str(cell) for cell in row))
    return "\n".join(line for line in lines if line is not None)


def _flags(run):
    return (
        bool(run.get("bold")),
        bool(run.get("italic")),
        bool(run.get("sup")),
        str(run.get("creature") or ""),
        str(run.get("spell") or ""),
        str(run.get("item") or ""),
        str(run.get("bestiary") or ""),
    )


def _clean_runs(raw):
    """Нормализует набор «сырых» фрагментов в аккуратный список runs."""
    items = []
    for run in raw or []:
        if not isinstance(run, dict):
            continue
        if run.get("br"):
            if items and items[-1]["text"].endswith("\n"):
                continue
            items.append({"text": "\n"})
            continue
        text = str(run.get("text") or "").replace("\u00a0", " ")
        text = re.sub(r"\s+", " ", text)
        if not text:
            continue
        item = {"text": text}
        for key in ("bold", "italic", "sup"):
            if run.get(key):
                item[key] = True
        creature = str(run.get("creature") or "").strip()
        if creature:
            item["creature"] = creature
        spell = str(run.get("spell") or "").strip()
        if spell:
            item["spell"] = spell
        item_link = str(run.get("item") or "").strip()
        if item_link:
            item["item"] = item_link
        bestiary = str(run.get("bestiary") or "").strip()
        if bestiary:
            item["bestiary"] = bestiary
        items.append(item)

    merged = []
    for item in items:
        if merged and _flags(merged[-1]) == _flags(item):
            merged[-1]["text"] += item["text"]
        else:
            merged.append(dict(item))

    for item in merged:
        text = re.sub(r"[ \t]{2,}", " ", item["text"])
        text = re.sub(r" *\n *", "\n", text)
        item["text"] = text

    while merged and not merged[0]["text"].strip(" \n"):
        merged.pop(0)
    while merged and not merged[-1]["text"].strip(" \n"):
        merged.pop()
    if merged:
        merged[0]["text"] = merged[0]["text"].lstrip(" \n")
        merged[-1]["text"] = merged[-1]["text"].rstrip(" \n")

    result = []
    for item in merged:
        if result and item["text"]:
            previous = result[-1]
            while (item["text"] and previous["text"]
                   and previous["text"][-1] in (" ", "\n")
                   and item["text"][0] == " "):
                item["text"] = item["text"][1:]
            if not item["text"]:
                continue
        if item["text"]:
            result.append(item)
    return result


class _DescriptionParser(HTMLParser):
    def __init__(self, creature=False):
        super().__init__(convert_charrefs=True)
        self.blocks = []
        self.bold = 0
        self.italic = 0
        self.sup = 0
        self.desc = False
        self.desc_depth = None
        self.depth = 0

        self.creature_mode = bool(creature)
        self.creature_link = None
        self.spell_link = None
        self.item_link = None
        self.bestiary_link = None
        self.skip_span = 0
        self.subsection = False
        self.abilities = None
        self.stat = None
        self.stat_depth = 0

        self.head_buf = None
        self.param = None
        self.param_value_started = False
        self.text_runs = None
        self.heading_runs = None
        self.table = None
        self.row = None
        self.row_header = False
        self.cell = None
        self.list_block = None
        self.list_item = None
        self.list_depth = 0

    # ---------- служебное ----------

    def _append_text(self, target, data):
        text = str(data or "").replace("\u00a0", " ")
        text = text.replace("\u00ad", "").replace("\u200b", "").replace("\ufeff", "")
        text = re.sub(r"\s+", " ", text)
        if not text:
            return
        run = {"text": text}
        if self.bold:
            run["bold"] = True
        if self.italic:
            run["italic"] = True
        if self.sup:
            run["sup"] = True
        if self.creature_link:
            run["creature"] = self.creature_link
        if self.spell_link:
            run["spell"] = self.spell_link
        if self.item_link:
            run["item"] = self.item_link
        if self.bestiary_link:
            run["bestiary"] = self.bestiary_link
        target.append(run)

    def _append_br(self):
        marker = {"br": True}
        if self.cell is not None:
            self.cell.append(" ")
        elif self.stat is not None and self.stat["parts"]:
            self.stat["parts"][-1].append({"text": " "})
        elif self.heading_runs is not None:
            self.heading_runs.append(marker)
        elif self.head_buf is not None:
            self.head_buf.append(marker)
        elif self.param is not None:
            target = self.param["label"] if not self.param_value_started else self.param["value"]
            target.append(marker)
        elif self.list_item is not None:
            self.list_item.append(marker)
        elif self.text_runs is not None:
            self.text_runs.append(marker)
        elif self.desc or self.subsection:
            self.text_runs = [marker]

    def _flush_text(self):
        if self.text_runs is not None:
            runs = _clean_runs(self.text_runs)
            if runs:
                self.blocks.append({"type": BLOCK_PARAGRAPH, "runs": runs})
            self.text_runs = None

    def _flush_stat(self):
        if self.stat is None:
            return
        parts = []
        for part in self.stat.get("parts") or []:
            runs = _clean_runs(part)
            parts.append("".join(run.get("text", "") for run in runs).strip())
        if parts and parts[0] and self.abilities is not None:
            value = parts[1] if len(parts) > 1 else ""
            self.abilities.append((parts[0], value))
        self.stat = None
        self.stat_depth = 0

    def _flush_abilities(self):
        rows = []
        if self.abilities:
            rows.append([label for label, _ in self.abilities])
            rows.append([value for _, value in self.abilities])
        if rows and any(any(cell for cell in row) for row in rows):
            self.blocks.append({"type": BLOCK_TABLE, "header": True, "rows": rows})
        self.abilities = None

    # ---------- HTMLParser ----------

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = (attrs.get("class") or "").split()
        self.depth += 1

        if tag in ("strong", "b"):
            self.bold += 1
        elif tag in ("em", "i"):
            self.italic += 1
        elif tag == "sup":
            self.sup += 1

        if tag == "span":
            if "no-decor" in classes:
                self.skip_span = self.depth
            return

        if tag == "a":
            href = attrs.get("href")
            if self.creature_link is None:
                path = creature_path(href)
                if path:
                    self.creature_link = path
                else:
                    spell = spell_path(href)
                    if spell:
                        self.spell_link = spell
                    else:
                        item = item_path(href)
                        if item:
                            self.item_link = item
                        elif self.bestiary_link is None and is_bestiary_filter_href(href):
                            self.bestiary_link = str(href).strip()
            return

        if tag == "br":
            self._append_br()
            return

        if tag == "li":
            if self.creature_mode:
                if "size-type-alignment" in classes:
                    self.head_buf = []
                elif "abilities" in classes:
                    self.abilities = []
                elif "subsection" in classes:
                    self.subsection = True
                    self.desc = True
                    self.desc_depth = self.depth
                else:
                    self.param = {"label": [], "value": []}
                    self.param_value_started = False
                return
            if not self.desc:
                if "size-type-alignment" in classes:
                    self.head_buf = []
                elif "subsection" in classes:
                    pass
                else:
                    self.param = {"label": [], "value": []}
                    self.param_value_started = False
            elif self.list_block is not None:
                self.list_item = []
            return

        if tag == "div":
            if self.creature_mode:
                if "stat" in classes and self.abilities is not None:
                    self.stat = {"parts": []}
                    self.stat_depth = self.depth
                    return
                if self.stat is not None:
                    self.stat["parts"].append([])
                    return
                if self.subsection:
                    if self.text_runs is None:
                        self.text_runs = []
                    return
            if (attrs.get("itemprop") or "") == "description":
                self.desc = True
                self.desc_depth = self.depth
            return

        if not self.desc:
            return

        if tag == "blockquote":
            self._flush_text()
            self.text_runs = []
        elif tag == "p":
            self._flush_text()
            self.text_runs = []
        elif tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self._flush_text()
            self.heading_runs = []
        elif tag == "table":
            self._flush_text()
            self.table = {"header": False, "rows": []}
        elif tag in ("ul", "ol"):
            self._flush_text()
            if self.list_block is None:
                self.list_block = {"items": []}
                self.list_depth = 1
            else:
                self.list_depth += 1
        elif tag == "tr" and self.table is not None:
            self.row = []
            self.row_header = "table_header" in classes
        elif tag in ("td", "th") and self.row is not None:
            self.cell = []
            if tag == "th":
                self.row_header = True

    def handle_endtag(self, tag):
        self.depth = max(0, self.depth - 1)

        if tag in ("strong", "b"):
            self.bold = max(0, self.bold - 1)
            if self.param is not None:
                self.param_value_started = True
        elif tag in ("em", "i"):
            self.italic = max(0, self.italic - 1)
        elif tag == "sup":
            self.sup = max(0, self.sup - 1)
        elif tag == "span":
            if self.skip_span and self.depth < self.skip_span:
                self.skip_span = 0
        elif tag == "a":
            self.creature_link = None
            self.spell_link = None
            self.item_link = None
            self.bestiary_link = None
        elif tag == "br":
            return

        if tag == "li":
            if self.creature_mode:
                if self.head_buf is not None:
                    runs = _clean_runs(self.head_buf)
                    if runs:
                        self.blocks.append({"type": BLOCK_HEAD, "runs": runs})
                    self.head_buf = None
                elif self.abilities is not None:
                    self._flush_abilities()
                elif self.param is not None:
                    label = _clean_runs(self.param["label"])
                    value = _clean_runs(self.param["value"])
                    if label:
                        self.blocks.append(
                            {"type": BLOCK_PARAM, "label": label, "value": value}
                        )
                    elif value:
                        self.blocks.append({"type": BLOCK_PARAGRAPH, "runs": value})
                    self.param = None
                    self.param_value_started = False
                elif self.subsection:
                    self._flush_text()
                    self.subsection = False
                    self.desc = False
                    self.desc_depth = None
                return
            if self.head_buf is not None:
                runs = _clean_runs(self.head_buf)
                if runs:
                    self.blocks.append({"type": BLOCK_HEAD, "runs": runs})
                self.head_buf = None
            elif self.param is not None:
                label = _clean_runs(self.param["label"])
                value = _clean_runs(self.param["value"])
                if label:
                    self.blocks.append({"type": BLOCK_PARAM, "label": label, "value": value})
                elif value:
                    self.blocks.append({"type": BLOCK_PARAGRAPH, "runs": value})
                self.param = None
                self.param_value_started = False
            elif self.list_item is not None:
                runs = _clean_runs(self.list_item)
                if runs and self.list_block is not None:
                    self.list_block["items"].append(runs)
                self.list_item = None
            self._flush_text()
            return

        if tag == "blockquote":
            self._flush_text()
        elif tag == "p" and self.text_runs is not None:
            self._flush_text()
        elif tag in ("h1", "h2", "h3", "h4", "h5", "h6") and self.heading_runs is not None:
            runs = _clean_runs(self.heading_runs)
            text = "".join(run["text"] for run in runs).strip()
            if text:
                self.blocks.append({"type": BLOCK_HEADING, "text": text})
            self.heading_runs = None
        elif tag in ("td", "th") and self.cell is not None and self.row is not None:
            text = "".join(self.cell)
            text = text.replace("\u00a0", " ").replace("\u00ad", "")
            text = text.replace("\u200b", "").replace("\ufeff", "")
            text = re.sub(r"\s+", " ", text).strip()
            self.row.append(text)
            if self.row_header:
                self.table["header"] = True
            self.cell = None
        elif tag == "tr" and self.row is not None:
            if any(cell for cell in self.row):
                self.table["rows"].append(self.row)
            self.row = None
        elif tag == "table" and self.table is not None:
            if self.table["rows"]:
                self.blocks.append({
                    "type": BLOCK_TABLE,
                    "header": bool(self.table["header"]),
                    "rows": self.table["rows"],
                })
            self.table = None
        elif tag in ("ul", "ol") and self.list_block is not None:
            self.list_depth -= 1
            if self.list_depth <= 0:
                if self.list_block["items"]:
                    self.blocks.append({"type": BLOCK_LIST, "items": self.list_block["items"]})
                self.list_block = None
                self.list_depth = 0
        elif tag == "div":
            if self.creature_mode:
                if self.stat is not None:
                    if self.depth < self.stat_depth:
                        self._flush_stat()
                    return
                if self.subsection:
                    self._flush_text()
                    return
            if self.desc and self.desc_depth is not None and self.depth < self.desc_depth:
                self._flush_text()
                self.desc = False
                self.desc_depth = None

    def handle_data(self, data):
        if not data or self.skip_span:
            return
        if self.cell is not None:
            self.cell.append(data)
        elif self.stat is not None and self.stat["parts"]:
            self._append_text(self.stat["parts"][-1], data)
        elif self.heading_runs is not None:
            self._append_text(self.heading_runs, data)
        elif self.head_buf is not None:
            self._append_text(self.head_buf, data)
        elif self.param is not None:
            target = self.param["label"] if not self.param_value_started else self.param["value"]
            self._append_text(target, data)
        elif self.list_item is not None:
            self._append_text(self.list_item, data)
        elif self.text_runs is not None:
            self._append_text(self.text_runs, data)
        elif self.desc or self.subsection:
            # Текст вне абзаца: например, хвост блока «ВАРИАНТ: …»
            # лежит в <span> после </p>. Раньше он пропадал.
            self.text_runs = []
            self._append_text(self.text_runs, data)


def blocks_from_html(fragment):
    """Разбирает HTML-блок описания в список блоков."""
    if not fragment:
        return []
    parser = _DescriptionParser()
    try:
        parser.feed(fragment)
        parser.close()
    except Exception:
        return parser.blocks
    parser._flush_text()
    return parser.blocks


def blocks_from_creature_html(fragment):
    """Разбирает HTML-блок страницы существа в список блоков."""
    if not fragment:
        return []
    parser = _DescriptionParser(creature=True)
    try:
        parser.feed(fragment)
        parser.close()
    except Exception:
        return parser.blocks
    parser._flush_text()
    return parser.blocks


def blocks_from_text(text):
    """Преобразует старое плоское описание в блоки (миграция кэша)."""
    value = str(text or "").strip()
    if not value:
        return []
    blocks = []
    first = True
    for paragraph in re.split(r"\n\s*\n", value):
        lines = [line.strip() for line in paragraph.splitlines() if line.strip()]
        if not lines:
            continue
        if first:
            first = False
            if re.match(r"^(Заговор|\d+\s*уровень)", lines[0]):
                blocks.append({"type": BLOCK_HEAD, "runs": [{"text": lines[0]}]})
                lines = lines[1:]
        for line in lines:
            match = re.match(r"^([^:]{2,48}):\s*(.+)$", line)
            if match:
                blocks.append({
                    "type": BLOCK_PARAM,
                    "label": [{"text": match.group(1) + ":"}],
                    "value": [{"text": match.group(2)}],
                })
            else:
                blocks.append({"type": BLOCK_PARAGRAPH, "runs": [{"text": line}]})
    return blocks


def _sanitize_runs(raw):
    result = []
    if not isinstance(raw, list):
        return result
    for run in raw:
        if not isinstance(run, dict):
            continue
        text = str(run.get("text") or "")
        if not text:
            continue
        item = {"text": text}
        for key in ("bold", "italic", "sup"):
            if run.get(key):
                item[key] = True
        creature = creature_path(run.get("creature"))
        if creature:
            item["creature"] = creature
        spell = spell_path(run.get("spell"))
        if spell:
            item["spell"] = spell
        item_ref = item_path(run.get("item"))
        if item_ref:
            item["item"] = item_ref
        bestiary = str(run.get("bestiary") or "").strip()
        if bestiary and is_bestiary_filter_href(bestiary):
            item["bestiary"] = bestiary
        result.append(item)
    return result


def sanitize_blocks(raw):
    """Приводит сохранённые блоки к безопасному виду."""
    if not isinstance(raw, list):
        return []
    result = []
    for block in raw:
        if not isinstance(block, dict):
            continue
        kind = block.get("type")
        if kind in (BLOCK_HEAD, BLOCK_PARAGRAPH):
            runs = _sanitize_runs(block.get("runs"))
            if runs:
                result.append({"type": kind, "runs": runs})
        elif kind == BLOCK_PARAM:
            label = _sanitize_runs(block.get("label"))
            value = _sanitize_runs(block.get("value"))
            if label or value:
                result.append({"type": BLOCK_PARAM, "label": label, "value": value})
        elif kind == BLOCK_HEADING:
            text = str(block.get("text") or "").strip()
            if text:
                result.append({"type": BLOCK_HEADING, "text": text})
        elif kind == BLOCK_LIST:
            items = []
            for item in block.get("items") or []:
                runs = _sanitize_runs(item)
                if runs:
                    items.append(runs)
            if items:
                result.append({"type": BLOCK_LIST, "items": items})
        elif kind == BLOCK_TABLE:
            rows = []
            for row in block.get("rows") or []:
                if isinstance(row, list):
                    cells = [str(cell) for cell in row]
                    if any(cells):
                        rows.append(cells)
            if rows:
                result.append({
                    "type": BLOCK_TABLE,
                    "header": bool(block.get("header")),
                    "rows": rows,
                })
    return result


def blocks_from_stored(value):
    """Читает описание из сохранения: новый объект, список или старый текст."""
    if isinstance(value, str):
        return blocks_from_text(value)
    if isinstance(value, list):
        return sanitize_blocks(value)
    if isinstance(value, dict):
        return sanitize_blocks(value.get("blocks"))
    return []


def stored_value(blocks):
    """Значение для JSON-сохранения."""
    return {"blocks": sanitize_blocks(blocks)}
