"""Проверяет связку разделов через оболочку AppShell: передачу существ
из Бестиария/Книги в боевые сцены и переиспользование обработчиков."""

import os
import sys
import tempfile
import time
import tkinter as tk
from types import SimpleNamespace

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
for folder in (PROJECT,
               os.path.join(PROJECT, 'common'),
               os.path.join(PROJECT, 'sections', 'magic-book'),
               os.path.join(PROJECT, 'sections', 'bestiary'),
               os.path.join(PROJECT, 'sections', 'dm-tools')):
    if folder not in sys.path:
        sys.path.insert(0, folder)
sys.dont_write_bytecode = True
os.environ['APPDATA'] = tempfile.mkdtemp(prefix='mbcross_')

import bestiary_section
import main as shell_main
import ui

failures = []


def check(label, condition):
    print(('PASS ' if condition else 'FAIL ') + label)
    if not condition:
        failures.append(label)


def pump(root, cycles=10, delay=0.03):
    for _ in range(cycles):
        root.update()
        time.sleep(delay)


# Полностью офлайн: без сети и без реальной загрузки бестиария.
ui.check_internet = lambda timeout=5.0: False
ui.fetch_spells = lambda timeout=20: (False, [])
bestiary_section.bestiary_api.get_bestiary = lambda force=False: (False, None)

root = tk.Tk()
root.geometry('1120x760')
app = shell_main.AppShell(root)
pump(root)

# Обработчики книги подключены к оболочке.
magic = app.magic_book
check('book bestiary link handler wired',
      magic.bestiary_link_handler is not None
      and magic.bestiary_link_handler.__func__
      is app.open_bestiary_link.__func__)
check('book bestiary creature handler wired',
      magic.bestiary_creature_handler is not None
      and magic.bestiary_creature_handler.__func__
      is app.open_bestiary_creature.__func__)
check('book scene adder wired',
      magic.scene_adder is not None
      and magic.scene_adder.__func__ is app.add_creature_to_scene.__func__)

# Пользователь открыл сцену в Инструментах Мастера.
manager = magic.manager
scene = manager.create_scene('Сцена')
blocks = [{'type': 'param', 'label': [{'text': 'Хиты'}],
           'value': [{'text': '7'}]}]
manager.set_creature('/bestiary/598-goblin/', 'Гоблин', blocks)
app.show('dm-tools')
pump(root)
check('dm tools opened', app.current == 'dm-tools')
dm = app._dm_tools_controller()
dm.open_scene(scene['id'])
pump(root)

# Кнопка «Добавить существо» в сцене открывает Бестиарий в режиме выбора.
app.open_bestiary_for_scene(scene['id'])
pump(root)
check('bestiary opened for pick', app.current == 'bestiary')
bestiary = app._bestiary_controller()
check('bestiary pick mode active',
      bestiary is not None and bestiary.pick_active
      and app._pending_scene == scene['id'])
check('bestiary scene adder wired',
      bestiary.scene_adder is not None
      and bestiary.scene_adder.__func__ is app.add_creature_to_scene.__func__)

# Выбор существа возвращает в сцену и добавляет участника с HP из кэша.
bestiary._row_map = {
    '0': SimpleNamespace(link='/bestiary/598-goblin/', name='Гоблин'),
}
bestiary._pick_row('0')
pump(root)
creatures = manager.get_scene(scene['id'])['creatures']
check('pick adds creature to scene',
      len(creatures) == 1
      and creatures[0]['name'] == 'Гоблин'
      and creatures[0]['link'] == '/bestiary/598-goblin/'
      and creatures[0]['max_hp'] == 7
      and creatures[0]['hp'] == 7)
check('pick switches back to dm tools', app.current == 'dm-tools')
check('pick opens target scene', dm.current_scene_id == scene['id'])
check('pick state cleared', app._pending_scene is None)

# Прямые переходы оболочки вызывают методы контроллера Бестиария.
recorded = []
bestiary.open_external_link = lambda href: recorded.append(('link', href))
bestiary.open_external_creature = lambda path: recorded.append(
    ('creature', path))
app.open_bestiary_link('/bestiary/?type=31')
check('open_bestiary_link forwards href',
      app.current == 'bestiary'
      and ('link', '/bestiary/?type=31') in recorded)
app.open_bestiary_creature('/bestiary/70-manes/')
check('open_bestiary_creature forwards path',
      ('creature', '/bestiary/70-manes/') in recorded)

# Добавление из книги/бестиария идёт через выбор сцены.
chooser = {}
dm.choose_scene = lambda link, name, callback: chooser.update(
    link=link, name=name, callback=callback)
app.add_creature_to_scene('/bestiary/66-dretch/', 'Дретч')
check('add_creature_to_scene asks to choose scene',
      chooser.get('link') == '/bestiary/66-dretch/'
      and chooser.get('name') == 'Дретч'
      and chooser.get('callback') is not None
      and chooser.get('callback').__func__ is app.open_dm_scene.__func__)

opened = []
dm.open_scene = lambda scene_id: opened.append(scene_id)
app.open_dm_scene(scene['id'])
check('open_dm_scene switches and opens scene',
      app.current == 'dm-tools' and opened == [scene['id']])

root.destroy()
print('FAILURES', len(failures))
sys.exit(1 if failures else 0)
