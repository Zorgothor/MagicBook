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

TEMP = tempfile.mkdtemp(prefix='mbui_')
os.environ['APPDATA'] = TEMP

import characters
import theme
import ui
from characters import CharacterManager
from dnd_api import fetch_spell_description
from spells import Spell

failures = []


def check(label, condition):
    print(('PASS ' if condition else 'FAIL ') + label)
    if not condition:
        failures.append(label)


def esc(value):
    return str(value).encode('unicode_escape').decode()


def walk(widget):
    for child in widget.winfo_children():
        yield child
        yield from walk(child)


def labels_text(widget):
    values = []
    for child in walk(widget):
        if isinstance(child, tk.Label):
            try:
                values.append(child.cget('text'))
            except Exception:
                pass
    return values


NAME = 'Книжник'
LINK = '/spells/22-control-weather/'
ok, blocks = fetch_spell_description(LINK)
check('live control weather fetched', ok and len(blocks) == 15)

manager = CharacterManager()
manager.create_character(NAME)
spell = Spell(8, 'Власть над погодой', 8, False, link=LINK)
manager.add_spell(NAME, spell)
manager.set_description(spell, blocks)
manager.save()

ui.check_internet = lambda timeout=5.0: False
ui.fetch_spells = lambda timeout=20: (False, [])
ui.theme.confirm = lambda *args, **kwargs: True

root = tk.Tk()
root.geometry('1120x760')
app = ui.MagicBookApp(root)
for _ in range(10):
    root.update()
    time.sleep(0.05)

check('character card shown', NAME in labels_text(app.main_frame))
print('ONLINE_VALUE', app.online)
check('offline flag', app.online is False)

app._open_character(NAME)
for _ in range(10):
    root.update()
    time.sleep(0.05)

saved = [spell for spell in app.list_spell_map if spell is not None]
print('MAP', len(app.list_spell_map), 'SAVED', len(saved),
      'SPELLS', len(app.manager.get_spells(NAME)))
check('spell list filled', len(saved) == 1)

if saved:
    app._select_saved_spell(saved[0])
else:
    check('saved spell available for selection', False)
for _ in range(15):
    root.update()
    time.sleep(0.05)

shown = app.description_view.get_blocks()
check('description blocks rendered', len(shown) == len(blocks))
check('title rendered', 'Власть над погодой' in labels_text(app.description_view))
check('head rendered', '8 уровень' in app.description_view.get_plain_text())
texts = labels_text(app.description_view)
check('section headings rendered',
      'Осадки' in texts and 'Температура' in texts and 'Ветер' in texts)
check('table headers rendered', texts.count('Сила') >= 3 and texts.count('Состояние') >= 3)
check('table cells rendered',
      'Чистое небо' in texts and 'Арктическая стужа' in texts and 'Шторм' in texts)
check('table widgets built', len(app.description_view._tables) == 3)

heights = [text.winfo_height() for text in app.description_view._texts]
check('paragraph heights multi-line', any(h >= 54 for h in heights))

app._delete_selected_spell()
for _ in range(10):
    root.update()
    time.sleep(0.05)
raw = json.load(open(manager.path, encoding='utf-8'))
check('spell deleted from character', raw['characters'][0]['spells'] == [])
check('description deleted with owner', raw['descriptions'] == {})

root.destroy()
print('TEMP', esc(TEMP))
print('FAILURES', len(failures))
sys.exit(1 if failures else 0)
