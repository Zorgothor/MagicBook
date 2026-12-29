"""Общий HTTP-клиент к сайту dnd.su.

Модуль не зависит от разделов приложения: только сетевые константы и
загрузка страниц. Единая точка для всех запросов к dnd.su, чтобы клиенты
заклинаний и бестиария не дублировали код загрузки.
"""

import urllib.request

USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
CONNECTION_ERROR_TEXT = "Не удалось подключиться к dnd.su"


def download(url, timeout):
    """Загружает страницу и возвращает её текст (utf-8, ошибки игнорируются)."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read().decode("utf-8", errors="ignore")
