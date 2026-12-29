"""Векторные иконки MagicBook.

Иконки рисуются программно в единой сетке 24×24 с одинаковой толщиной
линий и скругляются сглаживанием. Это позволяет держать один стиль на
всех экранах и не тащить в приложение случайные эмодзи.
"""

import io
import math

from PIL import Image, ImageDraw

VIEW = 24.0
STROKE = 1.65


def _line(draw, points, color, width):
    draw.line([(x, y) for x, y in points], fill=color, width=width,
              joint="curve")


def _dot(draw, cx, cy, r, color):
    draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=color)


def _circle(draw, cx, cy, r, color, width):
    draw.ellipse((cx - r, cy - r, cx + r, cy + r), outline=color,
                 width=width)


def _poly(draw, points, color, width, close=True):
    pts = list(points)
    if close:
        pts.append(pts[0])
    draw.line(pts, fill=color, width=width, joint="curve")


def _arrow_head(draw, tip, angle, size, color, width):
    x, y = tip
    for delta in (0.55, -0.55):
        px = x - size * math.cos(angle + delta)
        py = y - size * math.sin(angle + delta)
        _line(draw, [(px, py), (x, y)], color, width)


def _draw_gear(draw, c, w):
    _circle(draw, 12, 12, 6.6, c, w)
    _circle(draw, 12, 12, 2.8, c, w)
    for i in range(8):
        angle = math.pi * 2 * i / 8
        inner = 6.4
        outer = 8.7
        _line(draw, [(12 + inner * math.cos(angle),
                      12 + inner * math.sin(angle)),
                     (12 + outer * math.cos(angle),
                      12 + outer * math.sin(angle))],
              c, max(w, w * 1.25))


def _draw_book(draw, c, w):
    _line(draw, [(4.2, 5.0), (4.2, 19.0)], c, w)
    _line(draw, [(19.8, 5.0), (19.8, 19.0)], c, w)
    _line(draw, [(4.2, 5.0), (11.0, 5.8), (12.0, 6.6),
                 (13.0, 5.8), (19.8, 5.0)], c, w)
    _line(draw, [(4.2, 19.0), (11.0, 19.8), (12.0, 20.6),
                 (13.0, 19.8), (19.8, 19.0)], c, w)
    _line(draw, [(12.0, 6.6), (12.0, 20.6)], c, w)
    for y in (9.2, 12.2, 15.2):
        _line(draw, [(6.6, y), (9.8, y + 0.35)], c, w * 0.72)
        _line(draw, [(14.2, y + 0.35), (17.4, y)], c, w * 0.72)


def _draw_scroll(draw, c, w):
    _line(draw, [(6.0, 5.5), (18.0, 5.5)], c, w)
    _line(draw, [(6.0, 18.5), (18.0, 18.5)], c, w)
    _line(draw, [(6.0, 5.5), (6.0, 18.5)], c, w)
    _line(draw, [(18.0, 5.5), (18.0, 18.5)], c, w)
    draw.arc((3.6, 4.0, 8.4, 8.8), 90, 270, fill=c, width=w)
    draw.arc((15.6, 15.2, 20.4, 20.0), 270, 90, fill=c, width=w)
    _line(draw, [(9.0, 9.0), (15.0, 9.0)], c, w * 0.72)
    _line(draw, [(9.0, 12.0), (15.0, 12.0)], c, w * 0.72)
    _line(draw, [(9.0, 15.0), (13.0, 15.0)], c, w * 0.72)


def _draw_map(draw, c, w):
    _poly(draw, [(3.8, 6.0), (9.2, 4.4), (14.8, 6.0), (20.2, 4.4),
                 (20.2, 18.0), (14.8, 19.6), (9.2, 18.0), (3.8, 19.6)],
          c, w)
    _line(draw, [(9.2, 4.4), (9.2, 18.0)], c, w * 0.72)
    _line(draw, [(14.8, 6.0), (14.8, 19.6)], c, w * 0.72)
    _dot(draw, 16.6, 11.0, 0.9, c)
    _line(draw, [(6.2, 9.4), (7.4, 9.4)], c, w * 0.72)
    _line(draw, [(11.4, 13.0), (12.8, 13.0)], c, w * 0.72)


def _draw_paw(draw, c, w):
    draw.ellipse((8.4, 13.2, 15.6, 19.2), outline=c, width=w)
    for cx, cy, r in ((6.8, 10.4, 1.6), (10.0, 7.6, 1.65),
                      (14.0, 7.6, 1.65), (17.2, 10.4, 1.6)):
        _circle(draw, cx, cy, r, c, w * 0.9)


def _draw_swords(draw, c, w):
    _line(draw, [(5.0, 19.0), (19.0, 5.0)], c, w)
    _line(draw, [(5.0, 5.0), (19.0, 19.0)], c, w)
    _line(draw, [(7.4, 16.6), (9.6, 18.8)], c, w)
    _line(draw, [(14.4, 18.8), (16.6, 16.6)], c, w)
    _line(draw, [(4.4, 19.6), (6.2, 17.8)], c, w * 0.72)
    _line(draw, [(17.8, 17.8), (19.6, 19.6)], c, w * 0.72)


def _draw_search(draw, c, w):
    _circle(draw, 10.6, 10.6, 5.7, c, w)
    _line(draw, [(14.8, 14.8), (19.6, 19.6)], c, w)


def _draw_filter(draw, c, w):
    _poly(draw, [(4.0, 5.2), (20.0, 5.2), (14.0, 12.0), (14.0, 19.0),
                 (10.0, 17.0), (10.0, 12.0)], c, w)


def _draw_plus(draw, c, w):
    _line(draw, [(12.0, 5.0), (12.0, 19.0)], c, w)
    _line(draw, [(5.0, 12.0), (19.0, 12.0)], c, w)


def _draw_minus(draw, c, w):
    _line(draw, [(5.0, 12.0), (19.0, 12.0)], c, w)


def _draw_trash(draw, c, w):
    _line(draw, [(4.8, 7.0), (19.2, 7.0)], c, w)
    _line(draw, [(9.6, 4.6), (14.4, 4.6)], c, w)
    _poly(draw, [(6.4, 7.0), (7.4, 19.6), (16.6, 19.6), (17.6, 7.0)],
          c, w)
    _line(draw, [(10.2, 10.2), (10.6, 16.4)], c, w * 0.72)
    _line(draw, [(13.8, 10.2), (13.4, 16.4)], c, w * 0.72)


def _draw_copy(draw, c, w):
    _poly(draw, [(9.0, 4.5), (18.5, 4.5), (18.5, 15.0)], c, w)
    _poly(draw, [(5.5, 8.0), (15.0, 8.0), (15.0, 19.5),
                 (5.5, 19.5), (5.5, 8.0)], c, w)


def _draw_pencil(draw, c, w):
    _poly(draw, [(5.0, 19.0), (6.2, 14.6), (15.8, 5.0), (19.0, 8.2),
                 (9.4, 17.8)], c, w)
    _line(draw, [(13.8, 7.0), (17.0, 10.2)], c, w * 0.72)
    _line(draw, [(5.0, 19.0), (6.2, 14.6)], c, w)


def _draw_close(draw, c, w):
    _line(draw, [(6.0, 6.0), (18.0, 18.0)], c, w)
    _line(draw, [(18.0, 6.0), (6.0, 18.0)], c, w)


def _draw_back(draw, c, w):
    _line(draw, [(15.0, 5.0), (8.0, 12.0), (15.0, 19.0)], c, w)


def _draw_forward(draw, c, w):
    _line(draw, [(9.0, 5.0), (16.0, 12.0), (9.0, 19.0)], c, w)


def _draw_down(draw, c, w):
    _line(draw, [(5.0, 9.0), (12.0, 16.0), (19.0, 9.0)], c, w)


def _draw_refresh(draw, c, w):
    draw.arc((5.0, 5.0, 19.0, 19.0), 40, 320, fill=c, width=w)
    tip = (12 + 7.0 * math.cos(math.radians(40)),
           12 + 7.0 * math.sin(math.radians(40)))
    _arrow_head(draw, tip, math.radians(40) + math.pi / 2, 2.6, c, w)


def _draw_check(draw, c, w):
    _line(draw, [(5.0, 12.4), (10.0, 17.2), (19.2, 6.8)], c, w)


def _draw_shield(draw, c, w):
    _poly(draw, [(12.0, 3.8), (19.2, 6.2), (18.2, 14.2),
                 (12.0, 20.2), (5.8, 14.2), (4.8, 6.2)], c, w)
    _line(draw, [(12.0, 8.0), (12.0, 14.0)], c, w * 0.72)
    _line(draw, [(9.0, 11.0), (15.0, 11.0)], c, w * 0.72)


def _draw_heart(draw, c, w):
    draw.arc((5.0, 5.2, 12.0, 12.2), 180, 360, fill=c, width=w)
    draw.arc((12.0, 5.2, 19.0, 12.2), 180, 360, fill=c, width=w)
    _line(draw, [(5.0, 9.6), (12.0, 19.2)], c, w)
    _line(draw, [(19.0, 9.6), (12.0, 19.2)], c, w)


def _draw_d20(draw, c, w):
    _poly(draw, [(12.0, 3.4), (20.2, 8.2), (20.2, 16.2),
                 (12.0, 20.8), (3.8, 16.2), (3.8, 8.2)], c, w)
    _line(draw, [(12.0, 3.4), (8.8, 12.0), (15.2, 12.0),
                 (12.0, 3.4)], c, w * 0.72)
    _line(draw, [(8.8, 12.0), (6.4, 15.0)], c, w * 0.60)
    _line(draw, [(15.2, 12.0), (17.6, 15.0)], c, w * 0.60)


def _draw_users(draw, c, w):
    _circle(draw, 9.2, 7.6, 2.7, c, w)
    draw.arc((4.2, 11.0, 14.2, 19.8), 180, 360, fill=c, width=w)
    _circle(draw, 16.4, 8.6, 2.1, c, w * 0.85)
    draw.arc((12.4, 12.0, 20.0, 18.6), 200, 340, fill=c, width=w * 0.85)


def _draw_cloud_off(draw, c, w):
    draw.arc((6.0, 7.0, 15.0, 15.0), 160, 340, fill=c, width=w)
    draw.arc((9.0, 6.0, 17.0, 14.0), 210, 340, fill=c, width=w)
    _line(draw, [(3.6, 4.0), (20.4, 20.0)], c, w)
    _line(draw, [(6.2, 14.0), (7.0, 16.0)], c, w * 0.8)
    _line(draw, [(16.0, 14.6), (17.0, 15.0)], c, w * 0.8)


def _draw_warning(draw, c, w):
    _poly(draw, [(12.0, 4.0), (21.0, 19.6), (3.0, 19.6)], c, w)
    _line(draw, [(12.0, 9.0), (12.0, 14.0)], c, w)
    _dot(draw, 12.0, 17.0, 0.95, c)


def _draw_dot(draw, c, w):
    _dot(draw, 12.0, 12.0, 4.6, c)


def _draw_diamond(draw, c, w):
    _poly(draw, [(12.0, 4.0), (18.0, 12.0), (12.0, 20.0),
                 (6.0, 12.0)], c, w)


def _draw_bookmark(draw, c, w):
    _poly(draw, [(7.0, 4.5), (17.0, 4.5), (17.0, 20.0), (12.0, 15.5),
                 (7.0, 20.0)], c, w)


def _draw_arrow_right(draw, c, w):
    _line(draw, [(4.0, 12.0), (19.0, 12.0)], c, w)
    _line(draw, [(14.0, 7.0), (19.0, 12.0), (14.0, 17.0)], c, w)


def _draw_eye(draw, c, w):
    draw.arc((3.5, 6.0, 20.5, 18.0), 200, 340, fill=c, width=w)
    draw.arc((3.5, 6.0, 20.5, 18.0), 20, 160, fill=c, width=w)
    _circle(draw, 12.0, 12.0, 2.7, c, w)


def _draw_tab(draw, c, w):
    _line(draw, [(4.5, 9.0), (18.5, 9.0)], c, w)
    _line(draw, [(15.0, 5.5), (18.5, 9.0), (15.0, 12.5)], c, w)
    _line(draw, [(19.5, 15.0), (5.5, 15.0)], c, w)
    _line(draw, [(9.0, 11.5), (5.5, 15.0), (9.0, 18.5)], c, w)


ICONS = {
    "gear": _draw_gear,
    "book": _draw_book,
    "scroll": _draw_scroll,
    "map": _draw_map,
    "paw": _draw_paw,
    "swords": _draw_swords,
    "search": _draw_search,
    "filter": _draw_filter,
    "plus": _draw_plus,
    "minus": _draw_minus,
    "trash": _draw_trash,
    "copy": _draw_copy,
    "pencil": _draw_pencil,
    "close": _draw_close,
    "back": _draw_back,
    "forward": _draw_forward,
    "down": _draw_down,
    "refresh": _draw_refresh,
    "check": _draw_check,
    "shield": _draw_shield,
    "heart": _draw_heart,
    "d20": _draw_d20,
    "users": _draw_users,
    "cloud_off": _draw_cloud_off,
    "warning": _draw_warning,
    "dot": _draw_dot,
    "diamond": _draw_diamond,
    "bookmark": _draw_bookmark,
    "arrow_right": _draw_arrow_right,
    "eye": _draw_eye,
    "tab": _draw_tab,
}


def png(name, size, color, stroke=STROKE):
    """Возвращает PNG-байты иконки нужного размера и цвета."""
    if name not in ICONS:
        name = "diamond"
    size = max(8, int(size))
    scale = 4
    canvas = Image.new("RGBA", (size * scale, size * scale), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)
    unit = size * scale / VIEW
    width = max(1, int(round(stroke * unit)))
    original_line = draw.line
    original_ellipse = draw.ellipse
    original_arc = draw.arc

    def to_px(point):
        return point[0] * unit, point[1] * unit

    def line(points, fill=None, width=1, joint=None):
        return original_line([to_px(p) for p in points], fill=fill,
                             width=max(1, int(round(width))), joint=joint)

    def ellipse(box, outline=None, width=1, fill=None):
        return original_ellipse([box[0] * unit, box[1] * unit,
                                 box[2] * unit, box[3] * unit],
                                outline=outline,
                                width=max(1, int(round(width))), fill=fill)

    def arc(box, start, end, fill=None, width=1):
        return original_arc([box[0] * unit, box[1] * unit,
                             box[2] * unit, box[3] * unit],
                            start, end, fill=fill,
                            width=max(1, int(round(width))))

    draw.line = line
    draw.ellipse = ellipse
    draw.arc = arc
    ICONS[name](draw, color, width)
    canvas = canvas.resize((size, size), Image.LANCZOS)
    buffer = io.BytesIO()
    canvas.save(buffer, format="PNG")
    return buffer.getvalue()
