"""Короткие и ненавязчивые переходы для Windows-версии.

Tkinter не умеет менять прозрачность отдельных виджетов, поэтому:
- страницы разделов сдвигаются на несколько пикселей (без перестройки);
- отдельные окна (модальные, фильтры) плавно проявляются целиком.

Если в Windows отключены анимации, всё выполняется мгновенно.
"""

import ctypes
import os

FAST = 120
MODAL = 160
CLOSE = 140
OFFSET = 6
_STEP_MS = 16


def enabled():
    """Учитывает системную настройку Windows и переменные окружения."""
    if os.environ.get("MAGICBOOK_ANIMATIONS") == "0":
        return False
    if os.environ.get("MAGICBOOK_REDUCED_MOTION") == "1":
        return False
    try:
        value = ctypes.c_int(1)
        ok = ctypes.windll.user32.SystemParametersInfoW(
            0x1042, 0, ctypes.byref(value), 0)
        if ok:
            return bool(value.value)
    except Exception:
        pass
    return True


def _ease_out(value):
    value = max(0.0, min(1.0, value))
    return 1.0 - (1.0 - value) ** 3


def _exists(widget):
    try:
        return bool(widget.winfo_exists())
    except Exception:
        return False


def _alpha(widget):
    try:
        return float(widget.attributes("-alpha"))
    except Exception:
        return 1.0


def _set_alpha(widget, value):
    try:
        widget.attributes("-alpha", max(0.0, min(1.0, value)))
    except Exception:
        pass



def prepare_window(widget):
    """Готовит окно к появлению: первый показ запускает fade-in."""
    if not enabled() or not _exists(widget):
        return
    _set_alpha(widget, 0.0)

    def on_map(event):
        if event.widget is not widget:
            return
        try:
            widget.unbind("<Map>", bind_id)
        except Exception:
            pass
        fade_in_window(widget)

    try:
        bind_id = widget.bind("<Map>", on_map, add="+")
        widget.after(MODAL, lambda: fade_in_window(widget))
    except Exception:
        pass


def fade_in_window(widget, duration=MODAL):
    if not _exists(widget) or getattr(widget, "_mb_closing", False):
        return
    if getattr(widget, "_mb_fading", False):
        return
    widget._mb_fading = True
    if not enabled():
        _set_alpha(widget, 1.0)
        return
    start = _alpha(widget)
    if start >= 0.999:
        _set_alpha(widget, 1.0)
        return
    steps = max(1, duration // _STEP_MS)

    def step(index):
        if not _exists(widget) or getattr(widget, "_mb_closing", False):
            return
        progress = index / float(steps)
        _set_alpha(widget, start + (1.0 - start) * _ease_out(progress))
        if index < steps:
            widget.after(_STEP_MS, lambda: step(index + 1))
        else:
            widget._mb_fading = False
            _set_alpha(widget, 1.0)

    step(1)


def close_window(widget, duration=CLOSE):
    """Плавно скрывает окно и затем закрывает его."""
    if not _exists(widget) or getattr(widget, "_mb_closing", False):
        return
    widget._mb_closing = True
    if not enabled():
        try:
            widget.destroy()
        except Exception:
            pass
        return
    start = _alpha(widget)
    if start <= 0.01:
        try:
            widget.destroy()
        except Exception:
            pass
        return
    steps = max(1, duration // _STEP_MS)

    def step(index):
        if not _exists(widget):
            return
        progress = index / float(steps)
        _set_alpha(widget, start * (1.0 - _ease_out(progress)))
        if index < steps:
            widget.after(_STEP_MS, lambda: step(index + 1))
        else:
            try:
                widget.destroy()
            except Exception:
                pass

    step(1)
