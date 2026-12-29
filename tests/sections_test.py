"""Проверяет оболочку приложения и переключение разделов."""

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

TEMP = tempfile.mkdtemp(prefix='mbsections_')
os.environ['APPDATA'] = TEMP

import main as shell_main
import theme
import ui
import bestiary_section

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


ui.check_internet = lambda timeout=5.0: False
ui.fetch_spells = lambda timeout=20: (False, [])
bestiary_section.bestiary_api.get_bestiary = lambda force=False: (False, None)

root = tk.Tk()
root.geometry('1120x760')
app = shell_main.AppShell(root)
for _ in range(8):
    root.update()
    time.sleep(0.03)

check('plaque shown', 'MagicBook' in labels(root))
check('four tabs', all(name in labels(root) for name in (
    'Книга заклинаний', 'Бестиарий', 'Магические предметы',
    'Инструменты Мастера')))

magic_frame = app.frames.get('magic-book')
check('book section built', magic_frame is not None)
check('book is current', app.current == 'magic-book')
check('book visible', bool(labels(magic_frame)))

chips = {str(widget.cget('text')): widget for widget in walk(root)
         if isinstance(widget, theme.ToggleChip)}
check('tabs are clickable chips', len(chips) == 4)
if 'Бестиарий' in chips:
    chips['Бестиарий'].event_generate('<Button-1>')
    root.update()
    time.sleep(0.1)
check('click switches section', app.current == 'bestiary')

app.show('bestiary')
for _ in range(5):
    root.update()
    time.sleep(0.03)
check('bestiary current', app.current == 'bestiary')
check('bestiary frame separate', app.frames.get('bestiary') is not None
      and app.frames['bestiary'] is not magic_frame)
check('bestiary title visible', 'Бестиарий' in labels(app.frames['bestiary']))
check('bestiary has filters', all(name in labels(app.frames['bestiary'])
                                  for name in ('Буква', 'CR', 'Размер')))
check('bestiary has no book shelf', 'ПОЛКА ГЕРОЕВ' not in labels(app.frames['bestiary']))

app.show('dm-tools')
for _ in range(5):
    root.update()
    time.sleep(0.03)
check('dm tools current', app.current == 'dm-tools')
check('dm tools frame separate', app.frames.get('dm-tools') not in (None, magic_frame))
check('dm tools title visible', 'Инструменты Мастера' in labels(app.frames['dm-tools']))
check('dm tools has scenes tool', any(
    isinstance(widget, tk.Button) and str(widget.cget('text')) == 'Боевые сцены'
    for widget in walk(app.frames['dm-tools'])))
app._dm_tools_controller()._show_main()
for _ in range(5):
    root.update()
    time.sleep(0.03)
check('dm tools has scenes', 'БОЕВЫЕ СЦЕНЫ' in labels(app.frames['dm-tools']))

before = app.frames['magic-book']
app.show('magic-book')
for _ in range(5):
    root.update()
    time.sleep(0.03)
check('book returns', app.current == 'magic-book')
check('book instance kept', app.frames['magic-book'] is before)

# Книга заклинаний продолжает работать: добавляем персонажа без диалога.
app.magic_book.manager.create_character('Проверка')
app.magic_book._refresh_characters()
root.update()
check('book still works', 'Проверка' in labels(app.frames['magic-book']))

app.magic_book._open_character('Проверка')
root.update()
check('character screen opens', app.magic_book.character_frame is not None)
app.show('bestiary')
root.update()
check('switch from character screen', app.current == 'bestiary')
app.show('magic-book')
root.update()
check('character screen kept', app.magic_book.character_frame is not None)
app.magic_book._back_to_main()
root.update()
check('back to shelf works', app.magic_book.main_frame is not None)

app.show('bestiary')
root.update()
check('switch again works', app.current == 'bestiary')

# Кнопка удаления заклинания видна только при выбранном заклинании.
app.show('magic-book')
for _ in range(4):
    root.update()
    time.sleep(0.03)
if app.magic_book.character_frame is None:
    app.magic_book._open_character('Проверка')
for _ in range(4):
    root.update()
    time.sleep(0.03)
delete_button = getattr(app.magic_book, 'delete_spell_button', None)
check('delete spell button hidden without selection',
      delete_button is not None and not delete_button.winfo_manager())
app.magic_book.selected_spell = object()
app.magic_book._update_delete_button()
check('delete spell button shown for selection',
      bool(delete_button.winfo_manager()))


root.destroy()
print('TEMP', TEMP.encode('unicode_escape').decode())
print('FAILURES', len(failures))
sys.exit(1 if failures else 0)
