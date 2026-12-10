"""Проверяет прокрутку описания колесом мыши на ПК."""

import os
import sys
import time
import tkinter as tk

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
sys.path.insert(0, PROJECT)
sys.path.insert(0, os.path.join(PROJECT, 'common'))
sys.path.insert(0, os.path.join(PROJECT, 'sections', 'magic-book'))
sys.dont_write_bytecode = True

import theme
import description_view
from description_view import DescriptionView

failures = []


def check(label, condition):
    print(('PASS ' if condition else 'FAIL ') + label)
    if not condition:
        failures.append(label)


def walk(widget):
    for child in widget.winfo_children():
        yield child
        yield from walk(child)


class Wheel:
    def __init__(self, delta):
        self.delta = delta
        self.num = None


BLOCKS = []
for index in range(12):
    BLOCKS.append({'type': 'p', 'runs': [
        {'text': 'Строка %d. ' % index + 'Длинный абзац для проверки прокрутки колесом. ' * 3}
    ]})

root = tk.Tk()
root.geometry('420x300')
theme.configure_root(root)
view = DescriptionView(root)
view.pack(fill='both', expand=True)
view.set_message('Выберите заклинание')
root.update()

view.set_blocks('Проверка прокрутки', BLOCKS)
for _ in range(10):
    root.update()
    time.sleep(0.03)

widgets = [view.canvas, view.inner] + list(walk(view.inner))
missing = [w for w in widgets if not w.bind('<MouseWheel>')]
check('wheel bound to all content widgets', not missing)
if missing:
    print('UNBOUND', [str(w) for w in missing][:5])

start = view.canvas.yview()[0]
view._on_wheel(Wheel(-120))
root.update()
after = view.canvas.yview()[0]
check('wheel scrolls description', after > start)

# Повторная отрисовка (выбор другого заклинания) должна снова привязать колесо.
view.set_message('Другое состояние')
root.update()
view.set_blocks('Второе описание', BLOCKS[:6])
for _ in range(10):
    root.update()
    time.sleep(0.03)
widgets = [view.canvas, view.inner] + list(walk(view.inner))
missing = [w for w in widgets if not w.bind('<MouseWheel>')]
check('wheel still bound after rerender', not missing)

view.canvas.yview_moveto(0)
root.update()
view._on_wheel(Wheel(120))
root.update()
check('wheel up scrolls to top boundary', view.canvas.yview()[0] == 0.0)

# Короткое описание: скроллбар не нужен и не должен занимать место.
view.set_blocks('Коротко', [{'type': 'p', 'runs': [
    {'text': 'Одна короткая строка.'}
]}])
for _ in range(10):
    root.update()
    time.sleep(0.03)
check('short description hides scrollbar', not view.scroll.winfo_manager())
check('short description does not scroll',
      view.canvas.yview() == (0.0, 1.0))

# Длинное описание: скроллбар возвращается и прокрутка заканчивается
# на фактическом конце содержимого.
view.set_blocks('Длинно', BLOCKS)
for _ in range(10):
    root.update()
    time.sleep(0.03)
check('long description shows scrollbar', bool(view.scroll.winfo_manager()))
view.canvas.yview_moveto(1.0)
root.update()
check('long description reaches bottom', view.canvas.yview()[1] == 1.0)
view.canvas.yview_moveto(0.0)
root.update()
check('long description returns to top', view.canvas.yview()[0] == 0.0)

root.destroy()
print('FAILURES', len(failures))
sys.exit(1 if failures else 0)
