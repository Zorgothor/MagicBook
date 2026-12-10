"""Оформление MagicBook.

Пакет design разделён по смыслу:
- tokens  — цвета, шрифты, масштабирование;
- widgets — книжные рамки, кнопки, карточки;
- dialogs — подтверждения и ввод.

Этот модуль оставлен как единая точка импорта для разделов приложения.
"""

from design.tokens import *  # noqa: F401,F403
from design.widgets import *  # noqa: F401,F403
from design.dialogs import *  # noqa: F401,F403
from design.motion import (prepare_window, fade_in_window,
                           close_window)  # noqa: F401
