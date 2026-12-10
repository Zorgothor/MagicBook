"""Проверяет инициативу, игроков и панель порядка инициативы."""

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

TEMP = tempfile.mkdtemp(prefix='mbinitiative_')
os.environ['APPDATA'] = TEMP

import main as shell_main
from characters import CharacterManager
from dm_tools_section import (
    scene_creature_dead, scene_creature_is_player,
    scene_creature_labels, scene_initiative_order,
)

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


def entries(widget):
    return [child for child in walk(widget) if isinstance(child, tk.Entry)]


def participant(scene, name):
    return next((item for item in scene.get('creatures') or []
                 if item.get('name') == name), None)


def index_of(scene, name):
    for index, item in enumerate(scene.get('creatures') or []):
        if item.get('name') == name:
            return index
    return -1


def names(scene):
    return [item.get('name') for item in scene.get('creatures') or []]


def panel_names(scene):
    return [item.get('name') for item in
            scene_initiative_order(scene.get('creatures') or [])]


manager = CharacterManager()
scene = manager.create_scene('Инициатива')
manager.add_scene_creature(scene['id'], '/bestiary/598-goblin/', 'Гоблин',
                           max_hp=7)
manager.add_scene_player(scene['id'], 'Ария', 20)
manager.add_scene_player(scene['id'], 'Борис', 15)
scene = manager.get_scene(scene['id'])

check('player added to scene', participant(scene, 'Ария') is not None)
check('player has player type',
      scene_creature_is_player(participant(scene, 'Ария')))
check('player starts at full hp',
      participant(scene, 'Ария')['hp'] == 20
      and participant(scene, 'Ария')['max_hp'] == 20)
check('all new participants start at zero initiative',
      all(item['initiative'] == 0 for item in scene['creatures']))
check('participants have unique ids',
      len({item['id'] for item in scene['creatures']}) == 3)
check('zero initiative not shown in order', panel_names(scene) == [])

manager.set_scene_creature_initiative(
    scene['id'], index_of(scene, 'Гоблин'), 10)
manager.set_scene_creature_initiative(
    scene['id'], index_of(scene, 'Ария'), 15)
manager.set_scene_creature_initiative(
    scene['id'], index_of(scene, 'Борис'), 20)
scene = manager.get_scene(scene['id'])
check('participants sorted by initiative desc',
      names(scene) == ['Борис', 'Ария', 'Гоблин'])
check('order panel sorted by initiative desc',
      panel_names(scene) == ['Борис', 'Ария', 'Гоблин'])

manager.set_scene_creature_initiative(
    scene['id'], index_of(scene, 'Ария'), 20)
scene = manager.get_scene(scene['id'])
check('equal initiative sorted by name',
      names(scene) == ['Ария', 'Борис', 'Гоблин'])

manager.set_scene_creature_hp(
    scene['id'], index_of(scene, 'Гоблин'), 0)
scene = manager.get_scene(scene['id'])
check('dead creature stays in scene list',
      participant(scene, 'Гоблин') is not None)
check('dead creature hidden from initiative',
      panel_names(scene) == ['Ария', 'Борис'])
check('dead state is stored',
      participant(scene, 'Гоблин')['dead'] is True)

manager.set_scene_creature_hp(
    scene['id'], index_of(scene, 'Гоблин'), 7)
scene = manager.get_scene(scene['id'])
check('healed creature returns to initiative',
      panel_names(scene) == ['Ария', 'Борис', 'Гоблин'])
check('healed creature is not dead',
      participant(scene, 'Гоблин')['dead'] is False)

manager.set_scene_creature_hp(
    scene['id'], index_of(scene, 'Ария'), 0)
scene = manager.get_scene(scene['id'])
check('player with zero hp remains in initiative',
      panel_names(scene) == ['Ария', 'Борис', 'Гоблин'])
check('player zero hp is dead', scene_creature_dead(participant(scene, 'Ария')))

manager.set_scene_creature_initiative(
    scene['id'], index_of(scene, 'Ария'), 0)
scene = manager.get_scene(scene['id'])
check('player with zero initiative hidden',
      panel_names(scene) == ['Борис', 'Гоблин'])

# Сортировка при разнице 56 и 1: без пустых промежутков.
manager.set_scene_creature_initiative(
    scene['id'], index_of(scene, 'Ария'), 56)
manager.set_scene_creature_initiative(
    scene['id'], index_of(scene, 'Борис'), 1)
scene = manager.get_scene(scene['id'])
check('large initiative gap does not create gaps',
      names(scene) == ['Ария', 'Гоблин', 'Борис'])

# Очистка затрагивает только текущую сцену.
other = manager.create_scene('Другая')
manager.add_scene_creature(
    other['id'], '/bestiary/66-dretch/', 'Дретч', max_hp=18)
manager.set_scene_creature_initiative(
    other['id'], 0, 12)
hp_before = participant(scene, 'Гоблин')['hp']
dead_before = participant(scene, 'Ария')['dead']
manager.clear_scene_initiative(scene['id'])
scene = manager.get_scene(scene['id'])
check('clear resets all initiative',
      all(item['initiative'] == 0 for item in scene['creatures']))
check('clear keeps participants and hp',
      len(scene['creatures']) == 3
      and participant(scene, 'Гоблин')['hp'] == hp_before
      and participant(scene, 'Ария')['dead'] == dead_before)
check('clear leaves other scenes untouched',
      manager.get_scene(other['id'])['creatures'][0]['initiative'] == 12)
check('cleared order is empty', panel_names(scene) == [])

# Сохранение и загрузка.
manager.set_scene_creature_initiative(
    scene['id'], index_of(scene, 'Борис'), 33)
manager.set_scene_creature_hp(
    scene['id'], index_of(scene, 'Борис'), 0)
reloaded = CharacterManager()
saved = reloaded.get_scene(scene['id'])
saved_player = participant(saved, 'Борис')
check('initiative survives reload', saved_player['initiative'] == 33)
check('player type survives reload', scene_creature_is_player(saved_player))
check('player hp and dead survive reload',
      saved_player['hp'] == 0 and saved_player['dead'] is True)
check('initiative order survives reload',
      panel_names(saved) == ['Борис'])
check('unique ids survive reload',
      len({item['id'] for item in saved['creatures']}) == 3)
check('numbering works with players in scene',
      scene_creature_labels(saved['creatures']) == ['Борис', 'Ария', 'Гоблин'])

# ---------- Интерфейс ----------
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
controller = app._dm_tools_controller()

# Подготовим сцену для интерфейсных проверок.
ui_manager = controller.manager
ui_scene = ui_manager.create_scene('UI инициатива')
ui_manager.add_scene_creature(
    ui_scene['id'], '/bestiary/598-goblin/', 'Гоблин', max_hp=7)
ui_manager.add_scene_player(ui_scene['id'], 'Ария', 20)
ui_manager.add_scene_player(ui_scene['id'], 'Борис', 15)
ui_scene = ui_manager.get_scene(ui_scene['id'])
ui_manager.set_scene_creature_initiative(
    ui_scene['id'], index_of(ui_scene, 'Гоблин'), 5)
ui_manager.set_scene_creature_initiative(
    ui_scene['id'], index_of(ui_scene, 'Ария'), 15)
ui_manager.set_scene_creature_initiative(
    ui_scene['id'], index_of(ui_scene, 'Борис'), 20)
controller.open_scene(ui_scene['id'])
for _ in range(10):
    root.update()
    time.sleep(0.03)

texts = labels(frame)
check('scene shows initiative label', 'Инициатива' in texts)
check('split add buttons exist',
      any(text == 'Добавить существо' for text, _ in buttons(frame))
      and any(text == 'Добавить игрока' for text, _ in buttons(frame)))
check('initiative toggle exists',
      any(text == 'Показать порядок инициативы'
          for text, _ in buttons(frame)))

# Поле инициативы редактируется.
init_entries = entries(frame)
check('initiative fields editable', len(init_entries) >= 3)
aria_entry = next((item for item in init_entries
                   if item.get() == '15'), None)
check('initiative entry contains value', aria_entry is not None)
if aria_entry is not None:
    aria_entry.delete(0, 'end')
    aria_entry.insert(0, '25')
    aria_entry.focus_force()
    for _ in range(4):
        root.update()
        time.sleep(0.03)
    try:
        aria_entry.event_generate('<Return>')
    except Exception:
        pass
    for _ in range(10):
        root.update()
        time.sleep(0.03)
    ui_scene = controller.manager.get_scene(ui_scene['id'])
    check('initiative change reorders scene',
          names(ui_scene) == ['Ария', 'Борис', 'Гоблин']
          and participant(ui_scene, 'Ария')['initiative'] == 25)

# Открываем панель порядка инициативы.
toggle = next((button for text, button in buttons(frame)
               if text == 'Показать порядок инициативы'), None)
if toggle is not None:
    toggle.invoke()
    for _ in range(10):
        root.update()
        time.sleep(0.03)
texts = labels(frame)
check('initiative panel shows names',
      'Ария' in texts and 'Борис' in texts and 'Гоблин' in texts)
check('initiative panel shows hp',
      any('20/20 HP' in text for text in texts)
      and any('15/15 HP' in text for text in texts))
check('initiative panel has clear button',
      any(text == 'Очистить' for text, _ in buttons(frame)))
check('initiative panel toggles text',
      any(text == 'Скрыть порядок инициативы'
          for text, _ in buttons(frame)))
check('initiative panel is horizontally scrollable',
      any(isinstance(child, ttk.Scrollbar)
          and str(child.cget('orient')) == 'horizontal'
          for child in walk(frame)))

# «Очистить» → «Нет» не меняет данные.
def click_top_button(title, text):
    for child in root.winfo_children():
        if isinstance(child, tk.Toplevel) and child.title() == title:
            for label_text, button in buttons(child):
                if label_text == text:
                    button.invoke()
                    return True
    return False


clear_button = next((button for text, button in buttons(frame)
                     if text == 'Очистить'), None)
if clear_button is not None:
    root.after(250, lambda: click_top_button(
        'Очистить порядок инициативы', 'Нет'))
    clear_button.invoke()
    for _ in range(10):
        root.update()
        time.sleep(0.03)
    ui_scene = controller.manager.get_scene(ui_scene['id'])
    check('clear no keeps initiative',
          participant(ui_scene, 'Ария')['initiative'] == 25)

# «Очистить» → «Да» сбрасывает только инициативу.
clear_button = next((button for text, button in buttons(frame)
                     if text == 'Очистить'), None)
hp_before = participant(ui_scene, 'Ария')['hp']
if clear_button is not None:
    root.after(250, lambda: click_top_button(
        'Очистить порядок инициативы', 'Да'))
    clear_button.invoke()
    for _ in range(10):
        root.update()
        time.sleep(0.03)
    ui_scene = controller.manager.get_scene(ui_scene['id'])
    check('clear yes resets initiative',
          all(item['initiative'] == 0 for item in ui_scene['creatures']))
    check('clear yes keeps participants and hp',
          len(ui_scene['creatures']) == 3
          and participant(ui_scene, 'Ария')['hp'] == hp_before)
    check('cleared panel shows empty state',
          any('Нет участников с инициативой.' in text for text in labels(frame)))

# Добавление игрока через модалку.
def fill_player_dialog():
    for child in root.winfo_children():
        if isinstance(child, tk.Toplevel) and child.title() == 'Добавить игрока':
            fields = entries(child)
            if len(fields) >= 2:
                fields[0].insert(0, 'Игрок Тест')
                fields[1].delete(0, 'end')
                fields[1].insert(0, '12')
            for text, button in buttons(child):
                if text == 'Добавить':
                    button.invoke()
                    return True
    return False


add_player = next((button for text, button in buttons(frame)
                   if text == 'Добавить игрока'), None)
if add_player is not None:
    root.after(300, fill_player_dialog)
    add_player.invoke()
    for _ in range(10):
        root.update()
        time.sleep(0.03)
    ui_scene = controller.manager.get_scene(ui_scene['id'])
    added = participant(ui_scene, 'Игрок Тест')
    check('player added from dialog', added is not None)
    check('dialog player starts at full hp',
          added is not None and added['hp'] == 12
          and added['max_hp'] == 12 and added['initiative'] == 0)

root.destroy()
print('TEMP', TEMP.encode('unicode_escape').decode())
print('FAILURES', len(failures))
sys.exit(1 if failures else 0)
