"""Проверяет офлайн-описание существа, добавленного в сцену."""

import os
import sys
import tempfile
import time
import tkinter as tk

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
sys.path.insert(0, PROJECT)
sys.path.insert(0, os.path.join(PROJECT, 'common'))
sys.path.insert(0, os.path.join(PROJECT, 'sections', 'magic-book'))
sys.path.insert(0, os.path.join(PROJECT, 'sections', 'bestiary'))
sys.path.insert(0, os.path.join(PROJECT, 'sections', 'dm-tools'))
sys.dont_write_bytecode = True
os.environ['APPDATA'] = tempfile.mkdtemp(prefix='mboffline_')

from characters import CharacterManager
from creature_window import CreatureWindow
from description import plain_blocks

failures = []


def check(label, condition):
    print(('PASS ' if condition else 'FAIL ') + label)
    if not condition:
        failures.append(label)


def walk(widget):
    for child in widget.winfo_children():
        yield child
        yield from walk(child)


manager = CharacterManager()
scene = manager.create_scene('Сцена')
manager.add_scene_creature(
    scene['id'], '/bestiary/598-goblin/', 'Гоблин', max_hp=7)
manager.set_creature(
    '/bestiary/598-goblin/', 'Гоблин', plain_blocks('Офлайн-описание гоблина'))
manager.save()

reloaded = CharacterManager()
cached = reloaded.get_creature('/bestiary/598-goblin/')
check('scene creature description survives reload',
      cached is not None and 'Офлайн-описание' in str(cached.get('blocks')))

root = tk.Tk()
root.withdraw()
window = CreatureWindow(
    root, '/bestiary/598-goblin/', name='Гоблин',
    blocks=cached.get('blocks') if cached else None,
    fetch=lambda path: (False, None),
)
for _ in range(20):
    root.update()
    time.sleep(0.03)

texts = []
for child in walk(window):
    if isinstance(child, tk.Text):
        try:
            texts.append(child.get('1.0', 'end-1c'))
        except Exception:
            pass
check('offline creature window shows cached description',
      any('Офлайн-описание гоблина' in text for text in texts))
window.close()
root.destroy()

print('FAILURES', len(failures))
sys.exit(1 if failures else 0)
