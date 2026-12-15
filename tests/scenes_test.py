"""Проверяет инструмент «Боевые сцены» и нумерацию одинаковых существ."""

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

TEMP = tempfile.mkdtemp(prefix='mbscenes_')
os.environ['APPDATA'] = TEMP

import theme
import main as shell_main
import ui
import bestiary_section
from characters import CharacterManager
from description import creature_hit_points
from spells import Spell
from dm_tools_section import (scene_creature_dead, scene_creature_hp_text,
                              scene_creature_labels)

failures = []


def check(label, condition):
    print(('PASS ' if condition else 'FAIL ') + label)
    if not condition:
        failures.append(label)


def walk(widget):
    for child in widget.winfo_children():
        yield child
        yield from walk(child)


def labels(widget):
    result = []
    for child in walk(widget):
        if isinstance(child, tk.Label):
            try:
                result.append(str(child.cget('text')))
            except Exception:
                pass
    return result


def buttons(widget):
    result = []
    for child in walk(widget):
        if isinstance(child, tk.Button):
            try:
                result.append((str(child.cget('text')), child))
            except Exception:
                pass
    return result


ui.check_internet = lambda timeout=5.0: False
ui.fetch_spells = lambda timeout=20: (False, [])
bestiary_section.bestiary_api.get_bestiary = lambda force=False: (False, None)

manager = CharacterManager()
scene = manager.create_scene()
for _ in range(3):
    manager.add_scene_creature(
        scene['id'], '/bestiary/598-harpy/', 'Гарпия', max_hp=7)
manager.add_scene_creature(
    scene['id'], '/bestiary/66-dretch/', 'Дретч', max_hp=18)
scene_labels = scene_creature_labels(manager.get_scene(scene['id'])['creatures'])
check('duplicates are numbered',
      scene_labels == ['Гарпия №1', 'Гарпия №2', 'Гарпия №3', 'Дретч'])

single = manager.create_scene()
manager.add_scene_creature(single['id'], '/bestiary/598-harpy/', 'Гарпия')
check('single creature has no number',
      scene_creature_labels(manager.get_scene(single['id'])['creatures'])
      == ['Гарпия'])

different = manager.create_scene()
manager.add_scene_creature(
    different['id'], '/bestiary/598-harpy/', 'Гарпия')
manager.add_scene_creature(
    different['id'], '/bestiary/599-harpy-queen/', 'Гарпия')
check('different creatures are not numbered',
      scene_creature_labels(manager.get_scene(different['id'])['creatures'])
      == ['Гарпия', 'Гарпия'])

reloaded = CharacterManager()
check('numbering survives reload',
      scene_creature_labels(reloaded.get_scene(scene['id'])['creatures'])
      == ['Гарпия №1', 'Гарпия №2', 'Гарпия №3', 'Дретч'])

stable = manager.create_scene()
for _ in range(3):
    manager.add_scene_creature(
        stable['id'], '/bestiary/598-harpy/', 'Гарпия', max_hp=7)
stable_creatures = manager.get_scene(stable['id'])['creatures']
stable_ids = [item['id'] for item in stable_creatures]
stable_before = dict(zip(
    stable_ids, scene_creature_labels(stable_creatures)))
manager.set_scene_creature_initiative_by_id(stable['id'], stable_ids[1], 42)
stable_creatures = manager.get_scene(stable['id'])['creatures']
stable_after = dict(zip(
    [item['id'] for item in stable_creatures],
    scene_creature_labels(stable_creatures)))
check('number stays with creature after initiative change',
      stable_after == stable_before
      and stable_before[stable_ids[1]] == 'Гарпия №2')
delete_index = next(
    index for index, item in enumerate(stable_creatures)
    if item['id'] == stable_ids[0])
manager.delete_scene_creature(stable['id'], delete_index)
remaining = manager.get_scene(stable['id'])['creatures']
check('deleting a duplicate keeps other numbers',
      sorted(scene_creature_labels(remaining)) == ['Гарпия №2', 'Гарпия №3'])
manager.add_scene_creature(
    stable['id'], '/bestiary/598-harpy/', 'Гарпия', max_hp=7)
stable_creatures = manager.get_scene(stable['id'])['creatures']
stable_labels = dict(zip(
    [item['id'] for item in stable_creatures],
    scene_creature_labels(stable_creatures)))
new_ids = [item['id'] for item in stable_creatures
           if item['id'] not in stable_ids]
check('new duplicate gets next number',
      len(new_ids) == 1 and stable_labels[new_ids[0]] == 'Гарпия №4'
      and stable_labels[stable_ids[1]] == 'Гарпия №2'
      and stable_labels[stable_ids[2]] == 'Гарпия №3')
stable_reloaded = CharacterManager().get_scene(stable['id'])['creatures']
stable_reloaded_labels = dict(zip(
    [item['id'] for item in stable_reloaded],
    scene_creature_labels(stable_reloaded)))
check('stable numbers survive reload',
      stable_reloaded_labels == stable_labels)

hp_blocks = [
    {'type': 'param', 'label': [{'text': 'Класс Доспеха'}],
     'value': [{'text': '15'}]},
    {'type': 'param', 'label': [{'text': 'Хиты'}],
     'value': [{'text': '7 (2к6)'}]},
]
check('hit points parsed from creature card',
      creature_hit_points(hp_blocks) == 7)

combat = manager.create_scene()
for _ in range(3):
    manager.add_scene_creature(
        combat['id'], '/bestiary/598-goblin/', 'Гоблин', max_hp=7)
fighters = manager.get_scene(combat['id'])['creatures']
check('new scene creatures start at full health',
      [item['hp'] for item in fighters] == [7, 7, 7]
      and [item['max_hp'] for item in fighters] == [7, 7, 7])
check('health text shown', scene_creature_hp_text(fighters[0]) == '7/7 HP')
manager.set_scene_creature_hp(combat['id'], 0, 4)
fighters = manager.get_scene(combat['id'])['creatures']
check('damage affects only one instance',
      [item['hp'] for item in fighters] == [4, 7, 7])
check('damage is clamped at zero',
      manager.set_scene_creature_hp(combat['id'], 1, -5) is not None
      and manager.get_scene(combat['id'])['creatures'][1]['hp'] == 0)
check('zero hp means dead', scene_creature_dead(fighters[1]))
manager.set_scene_creature_hp(combat['id'], 1, 30)
fighters = manager.get_scene(combat['id'])['creatures']
check('heal is clamped at maximum', fighters[1]['hp'] == 7)
check('positive hp removes dead state', not scene_creature_dead(fighters[1]))
manager.set_scene_creature_hp(combat['id'], 0, 0)
check('dead state follows current hp',
      scene_creature_dead(manager.get_scene(combat['id'])['creatures'][0]))

other_scene = manager.create_scene()
manager.add_scene_creature(
    other_scene['id'], '/bestiary/598-goblin/', 'Гоблин', max_hp=7)
manager.set_scene_creature_hp(other_scene['id'], 0, 2)
manager.set_scene_creature_hp(combat['id'], 2, 0)
check('health is isolated between scenes',
      manager.get_scene(other_scene['id'])['creatures'][0]['hp'] == 2
      and manager.get_scene(combat['id'])['creatures'][2]['hp'] == 0)

health_reloaded = CharacterManager()
health_fighters = health_reloaded.get_scene(combat['id'])['creatures']
check('health survives reload',
      [item['hp'] for item in health_fighters] == [0, 7, 0]
      and [item['max_hp'] for item in health_fighters] == [7, 7, 7])

manage_scene = manager.create_scene("Временная сцена")
for _ in range(2):
    manager.add_scene_creature(
        manage_scene['id'], '/bestiary/598-harpy/', 'Гарпия', max_hp=7)
check('scene can be renamed',
      manager.rename_scene(manage_scene['id'], 'Новая сцена') is not None
      and manager.get_scene(manage_scene['id'])['name'] == 'Новая сцена'
      and manager.get_scene(manage_scene['id'])['id'] == manage_scene['id'])
check('participant can be deleted',
      manager.delete_scene_creature(manage_scene['id'], 0) is not None
      and len(manager.get_scene(manage_scene['id'])['creatures']) == 1
      and len(manager.get_scene(combat['id'])['creatures']) == 3)
check('scene can be deleted',
      manager.delete_scene(manage_scene['id'])
      and manager.get_scene(manage_scene['id']) is None
      and manager.get_scene(combat['id']) is not None)

manager.create_character('Ария')
manager.add_spell(
    'Ария', Spell(1, 'Свет', 0, False, link='/spells/1-light/'))
manager.create_character('Борис')
check('character can be renamed',
      manager.rename_character('Ария', 'Ария Новая')
      and manager.get_character('Ария') is None
      and manager.get_character('Ария Новая') is not None)
check('character rename keeps spells',
      [spell.name for spell in manager.get_spells('Ария Новая')] == ['Свет'])
check('character rename rejects duplicate',
      not manager.rename_character('Ария Новая', 'Борис'))
renamed = CharacterManager()
check('character rename survives reload',
      renamed.get_character('Ария Новая') is not None
      and [spell.name for spell in renamed.get_spells('Ария Новая')]
      == ['Свет'])
check('scene rename and delete survive reload',
      renamed.get_scene(combat['id']) is not None
      and renamed.get_scene(manage_scene['id']) is None)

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
frame = app.frames['dm-tools']
check('tools screen is shown', 'ДОСТУПНЫЕ ИНСТРУМЕНТЫ' in labels(frame))
scene_buttons = [button for text, button in buttons(frame)
                 if text == 'Боевые сцены']
check('battle scenes button exists', len(scene_buttons) == 1)
if scene_buttons:
    scene_buttons[0].invoke()
    for _ in range(8):
        root.update()
        time.sleep(0.03)
check('button opens scenes', 'БОЕВЫЕ СЦЕНЫ' in labels(frame))
check('scenes screen has back button',
      any(text == 'К инструментам' for text, _ in buttons(frame)))

controller = app._dm_tools_controller()
controller.open_scene(scene['id'])
for _ in range(8):
    root.update()
    time.sleep(0.03)
scene_texts = labels(frame)
check('scene list shows numbered creatures',
      all(label in scene_texts for label in
          ['Гарпия №1', 'Гарпия №2', 'Гарпия №3', 'Дретч']))

root.destroy()
print('TEMP', TEMP.encode('unicode_escape').decode())
print('FAILURES', len(failures))
sys.exit(1 if failures else 0)
