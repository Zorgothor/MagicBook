"""Разбор описаний dnd.su в структурированные блоки.

Формат блоков общий для настольной и мобильной версий:

    {"type": "head",  "runs": [...]}                  — «8 уровень, преобразование»
    {"type": "param", "label": [...], "value": [...]} — «Время накладывания: 10 минут»
    {"type": "p",     "runs": [...]}                  — абзац
    {"type": "h",     "text": "..."}                  — подзаголовок («Осадки»)
    {"type": "list",  "items": [[...], ...]}          — маркированный список
    {"type": "table", "header": true, "rows": [[...]]} — таблица

Фрагмент текста (run): {"text": "...", "bold": true, "italic": true, "sup": true}.
Необязательные флаги добавляются только когда они включены.
"""

import re
from html.parser import HTMLParser

BLOCK_HEAD = "head"
BLOCK_PARAM = "param"
BLOCK_PARAGRAPH = "p"
BLOCK_HEADING = "h"
BLOCK_LIST = "list"
BLOCK_TABLE = "table"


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
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.blocks = []
        self.bold = 0
        self.italic = 0
        self.sup = 0
        self.desc = False
        self.desc_depth = None
        self.depth = 0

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
        target.append(run)

    def _append_br(self):
        marker = {"br": True}
        if self.cell is not None:
            self.cell.append(" ")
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

        if tag == "br":
            self._append_br()
            return

        if tag == "li":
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
            if (attrs.get("itemprop") or "") == "description":
                self.desc = True
                self.desc_depth = self.depth
            return

        if not self.desc:
            return

        if tag == "p":
            self.text_runs = []
        elif tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self.heading_runs = []
        elif tag == "table":
            self.table = {"header": False, "rows": []}
        elif tag in ("ul", "ol"):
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
        elif tag == "br":
            return

        if tag == "li":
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
            return

        if tag == "p" and self.text_runs is not None:
            runs = _clean_runs(self.text_runs)
            if runs:
                self.blocks.append({"type": BLOCK_PARAGRAPH, "runs": runs})
            self.text_runs = None
        elif tag in ("h1", "h2", "h3", "h4", "h5", "h6") and self.heading_runs is not None:
            runs = _clean_runs(self.heading_runs)
            text = "".join(run["text"] for run in runs).strip()
            if text:
                self.blocks.append({"type": BLOCK_HEADING, "text": text})
            self.heading_runs = None
        elif tag in ("td", "th") and self.cell is not None and self.row is not None:
            text = re.sub(r"\s+", " ", "".join(self.cell)).strip()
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
            if self.desc and self.desc_depth is not None and self.depth < self.desc_depth:
                self.desc = False
                self.desc_depth = None

    def handle_data(self, data):
        if not data:
            return
        if self.cell is not None:
            self.cell.append(data)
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
