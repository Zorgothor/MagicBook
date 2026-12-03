"""Общие проверки ссылок D&D.su для парсеров описаний."""

from urllib.parse import urlparse


def is_bestiary_filter_href(href):
    """Ссылка ведёт на страницу Бестиария с параметрами фильтрации."""
    parsed = urlparse(str(href or "").strip())
    if parsed.netloc.lower() not in ("", "dnd.su", "www.dnd.su"):
        return False
    if parsed.path not in ("/bestiary/", "/bestiary"):
        return False
    return bool(parsed.query)
