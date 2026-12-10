"""Критичные проверки инициативы, игроков и панели на ПК."""

import json
import os
import sys
import tempfile
import time
import tkinter as tk
from tkinter import ttk

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
sys.path.insert(0, PROJECT)
sys.path.insert(0, os.path.join(PROJECT, 'common'))
sys.path.insert(0, os.path.join(PROJECT, 'sections', 'magic-book'))
sys.path.insert(0, os.path.join(PROJECT, 'sections', 'bestiary'))
sys.path.insert(0, os.path.join(PROJECT, 'sections', 'dm-tools'))
sys.dont_write_bytecode = True

TEMP = tempfile.mkdtemp(prefix='mbinitpanel_')
os.environ['APPDATA'] = TEMP

import main as shell_main
from characters import CharacterManager

failures = []


def check(label, condition):
    print(('PASS ' if condition else 'FAIL ') + label)
    if not condition:
        failures.append(label)


def walk(widget):
    for child in widget.winfo_children():
        yield child
        yield from walk(child)


def participant(scene, name):
    return next((item for item in scene.get('creatures') or []
                 if item.get('name') == name), None)


def index_of(scene, name):
    for index, item in enumerate(scene.get('creatures') or []):
        if item.get('name') == name:
            return index
    return -1


# ---------- 1. Старые сцены мигрируют без потери данных ----------
folder = os.path.join(TEMP, 'MagicBook')
os.makedirs(folder, exist_ok=True)
legacy_path = os.path.join(folder, 'characters.json')
with open(legacy_path, 'w', encoding='utf-8') as handle:
    json.dump({
        'version': 2,
        'characters': [],
        'descriptions': {},
        'creatures': {},
        'scenes': [{
            'id': 'legacy-scene',
            'name': 'Старая сцена',
            'creatures': [{
                'link': '/bestiary/598-goblin/',
                'name': 'Гоблин',
                'hp': 5,
                'max_hp': 7,
            }],
        }],
    }, handle, ensure_ascii=False)

legacy = CharacterManager()
legacy_scene = legacy.get_scene('legacy-scene')
legacy_item = legacy_scene['creatures'][0]
check('legacy scene keeps hp and max hp',
      legacy_item['hp'] == 5 and legacy_item['max_hp'] == 7)
check('legacy scene gets id, type and zero initiative',
      bool(legacy_item['id'])
      and legacy_item['type'] == 'creature'
      and legacy_item['initiative'] == 0
      and legacy_item['dead'] is False)
with open(legacy_path, encoding='utf-8') as handle:
    saved_legacy = json.load(handle)
check('legacy scene is migrated on disk',
      'id' in saved_legacy['scenes'][0]['creatures'][0]
      and 'initiative' in saved_legacy['scenes'][0]['creatures'][0])

# ---------- 2. Инициатива ограничена 0..99 и обновляется по id ----------
manager = CharacterManager()
scene = manager.create_scene('Инициатива')
for name, value in [('Ария', 10), ('Борис', 20), ('Гоблин', 30)]:
    if name == 'Ария':
        manager.add_scene_player(scene['id'], name, 20)
    else:
        manager.add_scene_creature(
            scene['id'], '/bestiary/598-goblin/', name, 7)
    current = manager.get_scene(scene['id'])
    manager.set_scene_creature_initiative(
        scene['id'], index_of(current, name), value)

scene = manager.get_scene(scene['id'])
check('negative initiative clamped to zero',
      manager.set_scene_creature_initiative(
          scene['id'], index_of(scene, 'Ария'), -5) is not None
      and participant(manager.get_scene(scene['id']), 'Ария')['initiative'] == 0)
manager.set_scene_creature_initiative(
    scene['id'], index_of(manager.get_scene(scene['id']), 'Ария'), 150)
check('initiative above 99 clamped',
      participant(manager.get_scene(scene['id']), 'Ария')['initiative'] == 99)

scene = manager.get_scene(scene['id'])
boris_id = participant(scene, 'Борис')['id']
manager.set_scene_creature_initiative(
    scene['id'], index_of(scene, 'Борис'), 20)
manager.set_scene_creature_initiative_by_id(scene['id'], boris_id, 45)
scene = manager.get_scene(scene['id'])
check('initiative by id changes only the target',
      participant(scene, 'Борис')['initiative'] == 45
      and participant(scene, 'Ария')['initiative'] == 99
      and [item['name'] for item in scene['creatures']]
      == ['Ария', 'Борис', 'Гоблин'])

# ---------- 3. Валидация игрока ----------
validation = manager.create_scene('Валидация')
check('player rejects empty name',
      manager.add_scene_player(validation['id'], '   ', 10) is None)
check('player rejects zero max hp',
      manager.add_scene_player(validation['id'], 'Игрок', 0) is None)
check('player accepts valid name and hp',
      manager.add_scene_player(validation['id'], 'Игрок', 10) is not None
      and len(manager.get_scene(validation['id'])['creatures']) == 1)
player = manager.get_scene(validation['id'])['creatures'][0]
check('valid player starts at full hp',
      player['hp'] == 10 and player['max_hp'] == 10
      and player['type'] == 'player' and player['initiative'] == 0)


# ---------- 4. Панель инициативы не прокручивается в пустоту ----------
def open_panel(scene_id, count):
    root = tk.Tk()
    root.geometry('1120x760')
    app = shell_main.AppShell(root)
    for _ in range(8):
        root.update()
        time.sleep(0.03)
    app.show('dm-tools')
    for _ in range(8):
        root.update()
        time.sleep(0.03)
    controller = app._dm_tools_controller()
    target = controller.manager.create_scene('Панель %d' % count)
    for index in range(count):
        name = 'Участник %02d' % (index + 1)
        if index % 2 == 0:
            controller.manager.add_scene_player(target['id'], name, 10 + index)
        else:
            controller.manager.add_scene_creature(
                target['id'], '/bestiary/598-goblin/', name, 10 + index)
        current = controller.manager.get_scene(target['id'])
        controller.manager.set_scene_creature_initiative(
            target['id'],
            index_of(current, name), 100 - index)
    controller.open_scene(target['id'])
    for _ in range(8):
        root.update()
        time.sleep(0.03)
    controller.initiative_open = True
    controller.open_scene(target['id'])
    for _ in range(12):
        root.update()
        time.sleep(0.03)
    return root, app, target['id']


def panel_parts(app):
    frame = app.frames['dm-tools']
    canvases = []
    horizontal = []
    vertical = []
    for child in walk(frame):
        if isinstance(child, tk.Canvas) and child.winfo_height() <= 150:
            canvases.append(child)
        if isinstance(child, ttk.Scrollbar):
            try:
                orient = str(child.cget('orient'))
                if orient == 'horizontal' and child.winfo_manager():
                    horizontal.append(child)
                if orient == 'vertical' and child.winfo_manager():
                    vertical.append(child)
            except Exception:
                pass
    return canvases, horizontal, vertical


small_root, small_app, _ = open_panel('small', 3)
small_canvases, small_scrollbars, small_vertical = panel_parts(small_app)
check('small panel does not show empty horizontal scroll',
      len(small_scrollbars) == 0
      and all(canvas.xview() == (0.0, 1.0) for canvas in small_canvases))
check('small participant list hides empty vertical scroll',
      len(small_vertical) == 0)
small_root.destroy()

large_root, large_app, _ = open_panel('large', 20)
large_canvases, large_scrollbars, large_vertical = panel_parts(large_app)
check('large panel has horizontal scrollbar', len(large_scrollbars) == 1)
check('large participant list shows vertical scroll',
      len(large_vertical) == 1)
if large_canvases:
    canvas = large_canvases[0]
    canvas.xview_moveto(1.0)
    large_root.update()
    view = canvas.xview()
    check('large panel scroll ends at content edge',
          abs(view[1] - 1.0) < 0.001)
    inner_name = None
    for item in canvas.find_all():
        if canvas.type(item) == 'window':
            inner_name = canvas.itemcget(item, 'window')
            break
    if inner_name:
        inner = large_root.nametowidget(inner_name)
        children = inner.winfo_children()
        last = children[-1]
        check('no empty space after last initiative block',
              last.winfo_x() + last.winfo_width() <= inner.winfo_width())
large_root.destroy()

print('FAILURES', len(failures))
sys.exit(1 if failures else 0)
