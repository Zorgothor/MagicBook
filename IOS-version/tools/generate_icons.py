"""Генерация PWA-иконок MagicBook.

Перерисовывает фирменный глиф книги (как в common/icons.py) в высоком
разрешении и сохраняет PNG нужных размеров в public/icons/:
  - icon-192.png, icon-512.png          обычные иконки манифеста
  - icon-512-maskable.png               с безопасной зоной для maskable
  - apple-touch-icon.png (180)          для домашнего экрана iPhone
  - favicon-32.png, favicon-64.png

Палитра и геометрия совпадают с Windows-версией (common/design/tokens.py и
common/icons.py), чтобы не менять фирменный стиль.
"""

import math
import os

from PIL import Image, ImageDraw

COVER_DARK = "#120d08"
GOLD = "#c9a45c"
GOLD_LIGHT = "#e7d09a"
GOLD_DARK = "#8c6b3a"

VIEW = 24.0  # сетка глифа, как в icons.py


def _line(draw, points, color, width):
    draw.line([(x, y) for x, y in points], fill=color, width=width,
              joint="curve")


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


def render(size, scale, stroke, glyph_color, bg, maskable=False):
    img = Image.new("RGB", (size, size), bg)
    draw = ImageDraw.Draw(img)

    if maskable:
        # Безопасная зона maskable: глиф вписываем в центральные ~80%.
        pad = 0.10 * size
        inner = size - 2 * pad
        factor = inner / VIEW
    else:
        # Лёгкая золотая окантовка, как рамка книги.
        margin = int(round(size * 0.045))
        border = max(2, int(round(size * 0.014)))
        draw.rounded_rectangle(
            [margin, margin, size - margin, size - margin],
            radius=size * 0.16, outline=GOLD_DARK, width=border,
        )
        pad = 0.14 * size
        inner = size - 2 * pad
        factor = inner / VIEW

    def sx(x):
        return int(round(pad + x * factor))

    # Рисуем напрямую в масштабированных координатах через обёртку.
    def line(pts, color, width):
        _line(draw, [(sx(x), sx(y)) for x, y in pts], color,
              int(round(width * factor)))

    stroke_w = stroke
    # Обложка книги: тёмная, с золотым глифом.
    line([(4.2, 5.0), (4.2, 19.0)], glyph_color, stroke_w)
    line([(19.8, 5.0), (19.8, 19.0)], glyph_color, stroke_w)
    line([(4.2, 5.0), (11.0, 5.8), (12.0, 6.6),
          (13.0, 5.8), (19.8, 5.0)], glyph_color, stroke_w)
    line([(4.2, 19.0), (11.0, 19.8), (12.0, 20.6),
          (13.0, 19.8), (19.8, 19.0)], glyph_color, stroke_w)
    line([(12.0, 6.6), (12.0, 20.6)], glyph_color, stroke_w)
    for y in (9.2, 12.2, 15.2):
        line([(6.6, y), (9.8, y + 0.35)], glyph_color, stroke_w * 0.72)
        line([(14.2, y + 0.35), (17.4, y)], glyph_color, stroke_w * 0.72)

    return img

    return img


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    out_dir = os.path.join(here, "..", "public", "icons")
    os.makedirs(out_dir, exist_ok=True)

    # Обычные иконки (глиф с золотой окантовкой на тёмной обложке).
    for size, stroke in ((192, 1.65), (512, 1.65)):
        img = render(size, size / VIEW, stroke, GOLD_LIGHT, COVER_DARK)
        img.save(os.path.join(out_dir, "icon-{}.png".format(size)))

    # Maskable (без окантовки, с безопасной зоной).
    img = render(512, 512 / VIEW, 1.65, GOLD_LIGHT, COVER_DARK,
                 maskable=True)
    img.save(os.path.join(out_dir, "icon-512-maskable.png"))

    # Apple touch icon 180.
    img = render(180, 180 / VIEW, 1.7, GOLD_LIGHT, COVER_DARK)
    img.save(os.path.join(out_dir, "apple-touch-icon.png"))

    # Favicon.
    for size in (32, 64):
        img = render(size, size / VIEW, 1.8, GOLD, COVER_DARK)
        img.save(os.path.join(out_dir, "favicon-{}.png".format(size)))

    print("Icons written to", os.path.abspath(out_dir))


if __name__ == "__main__":
    main()
