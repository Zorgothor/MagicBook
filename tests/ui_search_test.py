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

TEMP = tempfile.mkdtemp(prefix='mbsearch_')
os.environ['APPDATA'] = TEMP

import ui
from characters import CharacterManager
from dnd_api import fetch_spell_description
from spells import Spell

failures = []


def check(label, condition):
    print(('PASS ' if condition else 'FAIL ') + label)
    if not condition:
        failures.append(label)


with open(os.path.join(HERE, 'data', 'weather_blocks.json'), encoding='utf-8') as handle:
    BLOCKS = json.load(handle)
LINK = '/spells/22-control-weather/'
FIREBALL = '/spells/205-fireball/'
manager = CharacterManager()
manager.create_character('Книжник')
spell = Spell(8, 'Власть над погодой', 8, False, link=LINK)
manager.add_spell('Книжник', spell)
manager.set_description(spell, BLOCKS)
manager.save()


def walk(widget):
    for child in widget.winfo_children():
        yield child
        yield from walk(child)


def labels_text(widget):
    out = []
    for child in walk(widget):
        if isinstance(child, tk.Label):
            try:
                out.append(child.cget('text'))
            except Exception:
                pass
    return out


ui.check_internet = lambda timeout=5.0: True
catalog = [Spell(8, 'Власть над погодой', 8, False, link=LINK),
           Spell(3, 'Огненный шар', 3, False, link=FIREBALL)]
ui.fetch_spells = lambda timeout=20: (True, catalog)
ui.fetch_spell_description = lambda link, timeout=20: (True, BLOCKS)

root = tk.Tk()
root.geometry('1120x760')
app = ui.MagicBookApp(root)
for _ in range(5):
    root.update()
    time.sleep(0.05)

app.fetched_spells = catalog
app._open_character('Книжник')
for _ in range(10):
    root.update()
    time.sleep(0.05)
app._open_spell_search()
for _ in range(10):
    root.update()
    time.sleep(0.05)

tops = [w for w in root.winfo_children() if isinstance(w, tk.Toplevel)]
check('search dialog opened', len(tops) == 1)
top = tops[0] if tops else None
if top:
    boxes = [w for w in walk(top) if isinstance(w, tk.Listbox)]
    check('suggestions list present', len(boxes) == 1)
    box = boxes[0]
    labels = [box.get(i) for i in range(box.size())]
    check('weather suggested', any('Власть над погодой' in text for text in labels))

    def add_button():
        for child in walk(top):
            if isinstance(child, tk.Button):
                try:
                    text = str(child.cget('text'))
                except Exception:
                    continue
                if ('Добавить в книгу' in text
                        or 'Заклинание уже добавлено' in text):
                    return child
        return None

    weather_index = next((i for i, text in enumerate(labels)
                          if 'Власть над погодой' in text), None)
    fireball_index = next((i for i, text in enumerate(labels)
                           if 'Огненный шар' in text), None)
    if weather_index is not None:
        box.selection_clear(0, tk.END)
        box.selection_set(weather_index)
        box.event_generate('<<ListboxSelect>>')
        for _ in range(15):
            root.update()
            time.sleep(0.05)
        texts = labels_text(top)
        check('dialog description title', 'Власть над погодой' in texts)
        check('dialog headings', 'Осадки' in texts and 'Ветер' in texts)
        check('dialog tables', 'Чистое небо' in texts and 'Шторм' in texts)
        owned = add_button()
        check('owned spell marked as added',
              owned is not None
              and str(owned.cget('text')) == 'Заклинание уже добавлено')
        check('owned spell add disabled',
              owned is not None and str(owned.cget('state')) == 'disabled')
    else:
        check('weather row present', False)

    if fireball_index is not None:
        box.selection_clear(0, tk.END)
        box.selection_set(fireball_index)
        box.event_generate('<<ListboxSelect>>')
        for _ in range(15):
            root.update()
            time.sleep(0.05)
        fresh = add_button()
        check('new spell add enabled',
              fresh is not None
              and str(fresh.cget('text')) == 'Добавить в книгу'
              and str(fresh.cget('state')) == 'normal')
    else:
        check('fireball row present', False)
    top.destroy()

root.destroy()
print('FAILURES', len(failures))
sys.exit(1 if failures else 0)
