"""Проверяет обновление описаний сохранённых заклинаний при старте приложения."""

import json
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
sys.dont_write_bytecode = True

TEMP = tempfile.mkdtemp(prefix='mbrefresh_')
os.environ['APPDATA'] = TEMP

import characters
import ui
from characters import CharacterManager
from description import blocks_to_text
from spells import Spell

failures = []


def check(label, condition):
    print(('PASS ' if condition else 'FAIL ') + label)
    if not condition:
        failures.append(label)


def esc(value):
    return str(value).encode('unicode_escape').decode()


NAME = 'Обновляемый'
LINK = '/spells/205-fireball/'
CREATURE = '/bestiary/64-barlgura/'
OLD = [{'type': 'p', 'runs': [
    {'text': 'Старое описание огненного шара. '},
    {'text': 'Барлгура', 'creature': CREATURE}]}]
NEW = [
    {'type': 'head', 'runs': [{'text': '3 уровень, воплощение'}]},
    {'type': 'param', 'label': [{'text': 'Время накладывания:', 'bold': True}],
     'value': [{'text': '1 действие'}]},
    {'type': 'p', 'runs': [
        {'text': 'Новое описание: яркий луч. '},
        {'text': 'Барлгура', 'creature': CREATURE}]},
]
OLD_CREATURE = [{'type': 'p', 'runs': [{'text': 'Обрезанный вариант.'}]}]
NEW_CREATURE = [{'type': 'p', 'runs': [
    {'text': 'Полный вариант: призыватель не отпустит.'}]}]

manager = CharacterManager()
manager.create_character(NAME)
spell = Spell(3, 'Огненный шар', 3, False, link=LINK)
manager.add_spell(NAME, spell)
manager.set_description(spell, OLD)
manager.set_creature(CREATURE, 'Барлгура [Barlgura]', OLD_CREATURE)
manager.save()

calls = []
creature_calls = []


def fake_description(link, timeout=20):
    calls.append(link)
    if link == LINK:
        return True, [dict(block) for block in NEW]
    return False, []


def fake_creature(path, timeout=20):
    creature_calls.append(path)
    if path == CREATURE:
        return True, {
            'link': CREATURE,
            'name': 'Барлгура [Barlgura]',
            'blocks': [dict(block) for block in NEW_CREATURE],
        }
    return False, None


ui.check_internet = lambda timeout=5.0: True
ui.fetch_spells = lambda timeout=20: (False, [])
ui.fetch_spell_description = fake_description
ui.fetch_creature = fake_creature

root = tk.Tk()
root.geometry('1120x760')
app = ui.MagicBookApp(root)

deadline = time.time() + 15
while time.time() < deadline:
    root.update()
    time.sleep(0.05)
    text = blocks_to_text(app.manager.get_description(spell))
    creature = app.manager.get_creature(CREATURE)
    creature_text = blocks_to_text((creature or {}).get('blocks'))
    if 'Новое описание' in text and 'не отпустит' in creature_text:
        break

text = blocks_to_text(app.manager.get_description(spell))
check('stale description replaced', 'Новое описание' in text)
check('old text gone', 'Старое описание' not in text)
check('refresh fetched by link', calls.count(LINK) == 1)

creature_record = app.manager.get_creature(CREATURE) or {}
creature_text = blocks_to_text(creature_record.get('blocks'))
check('stored creature refreshed', 'не отпустит' in creature_text)
check('truncated creature text gone', 'Обрезанный вариант' not in creature_text)
check('creature refresh fetched stored path', creature_calls.count(CREATURE) == 1)

saved = json.load(open(manager.path, encoding='utf-8'))
stored = json.dumps(saved['descriptions'].get(LINK), ensure_ascii=False)
check('refreshed description persisted', 'Новое описание' in stored)
stored_creature = json.dumps(saved['creatures'].get(CREATURE), ensure_ascii=False)
check('refreshed creature persisted', 'не отпустит' in stored_creature)

reloaded = CharacterManager()
check('refreshed description readable after restart',
      'Новое описание' in blocks_to_text(reloaded.get_description(spell)))
check('refreshed creature readable after restart',
      'не отпустит' in blocks_to_text(
          (reloaded.get_creature(CREATURE) or {}).get('blocks')))

before = len(calls)
app._refresh_saved_descriptions()
for _ in range(10):
    root.update()
    time.sleep(0.05)
check('refresh runs once per session', len(calls) == before)

root.destroy()

# --- ошибка сети: старое описание остаётся ---
manager2 = CharacterManager()
manager2.set_description(spell, OLD)
manager2.set_creature(CREATURE, 'Барлгура [Barlgura]', OLD_CREATURE)
manager2.save()


def broken_description(link, timeout=20):
    raise OSError('нет сети')


def broken_creature(path, timeout=20):
    raise OSError('нет сети')


ui.fetch_spell_description = broken_description
ui.fetch_creature = broken_creature
root2 = tk.Tk()
root2.geometry('1120x760')
app2 = ui.MagicBookApp(root2)

deadline = time.time() + 10
while time.time() < deadline:
    root2.update()
    time.sleep(0.05)
    if app2._refresh_started and not app2.manager.descriptions:
        break

kept = blocks_to_text(app2.manager.get_description(spell))
check('failed refresh keeps cache', 'Старое описание' in kept)
kept_creature = blocks_to_text(
    (app2.manager.get_creature(CREATURE) or {}).get('blocks'))
check('failed creature refresh keeps cache', 'Обрезанный вариант' in kept_creature)
reloaded2 = CharacterManager()
check('failed refresh keeps persisted cache',
      'Старое описание' in blocks_to_text(reloaded2.get_description(spell)))
check('failed creature refresh keeps persisted cache',
      'Обрезанный вариант' in blocks_to_text(
          (reloaded2.get_creature(CREATURE) or {}).get('blocks')))
root2.destroy()

print('TEMP', esc(TEMP))
print('FAILURES', len(failures))
sys.exit(1 if failures else 0)
