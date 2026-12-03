"""MagicBook — оболочка приложения.

Держит общую плашку MagicBook и переключатель разделов, а содержимое
отдаёт независимым разделам из папки sections.
"""

import os
import sys
import tkinter as tk

BASE = os.path.dirname(os.path.abspath(__file__))
if getattr(sys, "frozen", False):
    BASE = getattr(sys, "_MEIPASS", BASE)

COMMON = os.path.join(BASE, "common")
SECTIONS = os.path.join(BASE, "sections")

# Каждый раздел — самостоятельная папка со своими модулями. Общий
# визуальный набор (theme) лежит в common.
for folder in (COMMON, os.path.join(SECTIONS, "magic-book"),
               os.path.join(SECTIONS, "bestiary"),
               os.path.join(SECTIONS, "dm-tools")):
    if folder not in sys.path:
        sys.path.insert(0, folder)

import theme  # noqa: E402
import ui as magic_book_ui  # noqa: E402
import bestiary_section  # noqa: E402
import dm_tools_section  # noqa: E402

SECTIONS_ORDER = (
    ("magic-book", "Книга заклинаний"),
    ("bestiary", "Бестиарий"),
    ("dm-tools", "Инструменты Мастера"),
)


class AppShell:
    """Окно приложения: плашка, панель разделов и область содержимого."""

    def __init__(self, root):
        self.root = root
        theme.configure_root(root)
        self.frames = {}
        self.tab_vars = {}
        self.current = None
        self._build_header()

        self.content = tk.Frame(root, bg=theme.COVER)
        self.content.pack(fill="both", expand=True)
        self.show("magic-book")

    # ---------- Верхняя часть ----------

    def _build_header(self):
        strip = tk.Frame(self.root, bg=theme.COVER)
        strip.pack(fill="x")
        outer = tk.Frame(strip, bg=theme.GOLD_DARK)
        outer.pack(fill="x", padx=10, pady=(10, 6))
        middle = tk.Frame(outer, bg=theme.GOLD)
        middle.pack(fill="x", padx=1, pady=1)
        page = tk.Frame(middle, bg=theme.PAGE)
        page.pack(fill="x", padx=2, pady=2)

        tk.Label(
            page, text="MagicBook", font=theme.FONT_TITLE,
            bg=theme.PAGE, fg=theme.ACCENT_DARK
        ).pack(pady=(8, 0))

        tabs = tk.Frame(page, bg=theme.PAGE)
        tabs.pack(pady=(4, 10))
        for column, (key, label) in enumerate(SECTIONS_ORDER):
            variable = tk.BooleanVar(value=False)
            self.tab_vars[key] = variable
            chip = theme.ToggleChip(
                tabs, text=label, variable=variable, font=theme.FONT_BUTTON,
                padx=18, pady=7,
                command=lambda name=key: self.show(name),
            )
            chip.grid(row=0, column=column, padx=6)

    def _sync_tabs(self):
        for key, variable in self.tab_vars.items():
            variable.set(key == self.current)

    # ---------- Разделы ----------

    def _frame_for(self, key):
        frame = self.frames.get(key)
        if frame is not None:
            return frame
        frame = tk.Frame(self.content, bg=theme.COVER)
        if key == "magic-book":
            self.magic_book = magic_book_ui.MagicBookApp(frame, configure=False)
            self.magic_book.bestiary_link_handler = self.open_bestiary_link
            self.magic_book.bestiary_creature_handler = self.open_bestiary_creature
        elif key == "bestiary":
            self.bestiary = bestiary_section.build(frame)
        elif key == "dm-tools":
            self.dm_tools = dm_tools_section.build(frame)
        else:
            raise KeyError(key)
        self.frames[key] = frame
        return frame

    def _bestiary_controller(self):
        frame = self.frames.get("bestiary")
        return getattr(frame, "bestiary_section", None)

    def open_bestiary_link(self, href):
        """Открывает Бестиарий и применяет фильтры из ссылки dnd.su."""
        self.show("bestiary")
        controller = self._bestiary_controller()
        if controller is not None:
            controller.open_external_link(href)

    def open_bestiary_creature(self, path):
        """Открывает конкретное существо в контексте Бестиария."""
        self.show("bestiary")
        controller = self._bestiary_controller()
        if controller is not None:
            controller.open_external_creature(path)

    def show(self, key):
        if key not in dict(SECTIONS_ORDER):
            raise KeyError(key)
        if self.current != key:
            for frame in self.frames.values():
                frame.pack_forget()
            frame = self._frame_for(key)
            frame.pack(fill="both", expand=True)
            self.current = key
        self._sync_tabs()


def main():
    root = tk.Tk()
    root.title("MagicBook — Книга заклинаний")
    root.geometry("1120x760")
    root.minsize(960, 640)
    AppShell(root)
    root.mainloop()


if __name__ == "__main__":
    main()
