"""Проверяет магические предметы в листе персонажа (Windows + хранилище)."""

import json
import os
import sys
import tempfile
import time
import tkinter as tk
from tkinter import ttk

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
for folder in (PROJECT,
               os.path.join(PROJECT, 'common'),
               os.path.join(PROJECT, 'sections', 'magic-book'),
               os.path.join(PROJECT, 'sections', 'bestiary'),
               os.path.join(PROJECT, 'sections', 'magic-items'),
               os.path.join(PROJECT, 'sections', 'dm-tools')):
    if folder not in sys.path:
        sys.path.insert(0, folder)
sys.dont_write_bytecode = True

import bestiary_section
import description
import magic_items_api as api
import main as shell_main
import theme
import ui
from characters import CharacterManager
from magic_items_api import MagicItem, MagicItemsCatalog

failures = []


def check(label, condition):
    print(('PASS ' if condition else 'FAIL ') + label)
    if not condition:
        failures.append(label)


def pump(root, cycles=8, delay=0.03):
    for _ in range(cycles):
        root.update()
        time.sleep(delay)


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


def find_item_tree(widget):
    for child in walk(widget):
        if isinstance(child, ttk.Treeview):
            return child
    return None


def item_tree_rows(widget):
    tree = find_item_tree(widget)
    if tree is None:
        return []
    result = []
    for iid in tree.get_children():
        values = tuple(str(value) for value in tree.item(iid, 'values'))
        result.append((iid, values))
    return result


def item_tree_names(widget):
    return [values[0] for _iid, values in item_tree_rows(widget)]


def click_tree_cell(root, tree, iid, column):
    tree.see(iid)
    root.update_idletasks()
    bbox = tree.bbox(iid, column)
    if not bbox:
        root.update()
        bbox = tree.bbox(iid, column)
    if not bbox:
        return False
    x = bbox[0] + max(1, bbox[2] // 2)
    y = bbox[1] + max(1, bbox[3] // 2)
    tree.event_generate('<ButtonRelease-1>', x=x, y=y)
    return True


def find_toplevel(root, title_part):
    for child in root.winfo_children():
        if isinstance(child, tk.Toplevel) and title_part in str(child.title()):
            return child
    for child in walk(root):
        if isinstance(child, tk.Toplevel) and title_part in str(child.title()):
            return child
    return None


def schedule_dialog_button(root, title, text, capture=None, attempts=80):
    def action(left):
        for child in walk(root):
            if isinstance(child, tk.Toplevel) and child.title() == title:
                if capture is not None:
                    capture.append(labels(child))
                for label, button in buttons(child):
                    if label == text:
                        button.invoke()
                        return
        if left > 0:
            root.after(30, lambda: action(left - 1))
    root.after(30, lambda: action(attempts))


def fresh_manager():
    folder = tempfile.mkdtemp(prefix='mbcharitems_')
    os.environ['APPDATA'] = folder
    return CharacterManager(), folder


def save_json(manager):
    with open(manager.path, encoding='utf-8') as handle:
        return json.load(handle)


# ---------- Фикстуры каталога и описаний ----------

ITEM_RING = MagicItem(
    id='10', name='Кольцо защиты', link='/items/10-ring-of-protection/',
    letter='к', types=('Кольцо',), rarities=('Редкий',),
    attunements=('Требуется настройка',))
ITEM_BAG = MagicItem(
    id='11', name='Сумка хранения', link='/items/11-bag-of-holding/',
    letter='с', types=('Чудесный предмет',), rarities=('Необычный',),
    attunements=('Не требуется настройка',))
ITEM_SWORD = MagicItem(
    id='12', name='Меч +1', link='/items/12-sword-plus-one/',
    letter='м', types=('Оружие',), rarities=('Необычный',),
    attunements=('Не требуется настройка',))
ITEMS = (ITEM_RING, ITEM_BAG, ITEM_SWORD)
CATALOG = MagicItemsCatalog(
    items=ITEMS,
    type_order=('Кольцо', 'Оружие', 'Чудесный предмет'),
    rarity_order=('Необычный', 'Редкий'),
    attunement_order=('Требуется настройка', 'Не требуется настройка'),
    letters=('к', 'м', 'с'),
    type_by_code={'3': 'Кольцо', '9': 'Оружие', '1': 'Чудесный предмет'},
    rarity_by_code={'1': 'Необычный', '2': 'Редкий'},
    attunement_by_code={'2': 'Требуется настройка',
                        '1': 'Не требуется настройка'},
)

RING_BODY = (
    "<ul class=\"params card__article-body\">"
    "<li class='size-type-alignment'>Кольцо, редкое (требуется настройка)</li>"
    "<li class='price'><strong>Рекомендованная стоимость:</strong> "
    "501-5 000 зм</li>"
    "<li class=\"subsection desc\"><div itemprop=\"description\">"
    "<p>Вы получаете <strong>+1</strong> к КД и спасброскам.</p>"
    "<ul><li>Первый пункт</li><li>Второй пункт</li></ul>"
    "</div></li></ul>"
)
BAG_BODY = (
    "<ul class=\"params card__article-body\">"
    "<li class='size-type-alignment'>Чудесный предмет, необычный</li>"
    "<li class=\"subsection desc\"><div itemprop=\"description\">"
    "<p>Сумка внутри больше, чем снаружи.</p>"
    "</div></li></ul>"
)
SWORD_BODY = (
    "<ul class=\"params card__article-body\">"
    "<li class='size-type-alignment'>Оружие, необычный</li>"
    "<li class=\"subsection desc\"><div itemprop=\"description\">"
    "<p>Вы получаете +1 к броскам атаки и урона.</p>"
    "</div></li></ul>"
)
DETAILS = {
    '10': {'id': '10', 'name': 'Кольцо защиты [Ring of protection]',
           'link': ITEM_RING.link,
           'blocks': description.blocks_from_html(RING_BODY)},
    '11': {'id': '11', 'name': 'Сумка хранения [Bag of holding]',
           'link': ITEM_BAG.link,
           'blocks': description.blocks_from_html(BAG_BODY)},
    '12': {'id': '12', 'name': 'Меч +1 [Sword +1]',
           'link': ITEM_SWORD.link,
           'blocks': description.blocks_from_html(SWORD_BODY)},
}


def fake_item(identifier):
    key = api.normalize_item_id(identifier)
    for item in ITEMS:
        if item.id == key:
            return item
    return None


def fake_details(identifier, timeout=20):
    key = api.normalize_item_id(identifier)
    value = DETAILS.get(key)
    if value is None:
        return False, None
    return True, value


def fake_cached_details(identifier):
    key = api.normalize_item_id(identifier)
    return DETAILS.get(key)


api.get_catalog = lambda force=False: (True, CATALOG)
api.get_cached_item = fake_item
api.get_item = fake_item
api.get_item_details = fake_details
api.get_cached_item_details = fake_cached_details

# ---------- Хранилище: экземпляры, нумерация, персистентность ----------

manager, folder = fresh_manager()
aria = manager.create_character('Ария')
boris = manager.create_character('Борис')
check('character gets stable id',
      bool(aria.id) and bool(boris.id) and aria.id != boris.id)

first = manager.add_character_item(
    'Ария', '10', name='Кольцо защиты', link=ITEM_RING.link,
    types=ITEM_RING.types, rarities=ITEM_RING.rarities,
    attunements=ITEM_RING.attunements)
check('first instance fields',
      first is not None and bool(first.id) and first.item_id == '10'
      and first.character_id == aria.id and first.number == 1)
check('single instance displayed without number',
      manager.character_item_display_name('Ария', first) == 'Кольцо защиты')
check('instance owner stored in character record',
      len(manager.get_character_items('Ария')) == 1
      and manager.get_character_items('Борис') == [])

second = manager.add_character_item(
    'Ария', '10', name='Кольцо защиты', link=ITEM_RING.link,
    types=ITEM_RING.types, rarities=ITEM_RING.rarities,
    attunements=ITEM_RING.attunements)
third = manager.add_character_item(
    'Ария', '10', name='Кольцо защиты', link=ITEM_RING.link,
    types=ITEM_RING.types, rarities=ITEM_RING.rarities,
    attunements=ITEM_RING.attunements)
check('duplicate instances get unique ids and numbers',
      first.id != second.id != third.id and first.id != third.id
      and [first.number, second.number, third.number] == [1, 2, 3])
check('duplicates displayed with numbers',
      [manager.character_item_display_name('Ария', item)
       for item in (first, second, third)]
      == ['Кольцо защиты №1', 'Кольцо защиты №2', 'Кольцо защиты №3'])

boris_first = manager.add_character_item(
    'Борис', '10', name='Кольцо защиты', link=ITEM_RING.link,
    types=ITEM_RING.types, rarities=ITEM_RING.rarities,
    attunements=ITEM_RING.attunements)
check('other character has independent numbering',
      boris_first.number == 1 and boris_first.id != first.id
      and boris_first.character_id == boris.id)
check('other character sees only own items',
      len(manager.get_character_items('Борис')) == 1
      and manager.get_character_items('Борис')[0].id == boris_first.id)

check('delete by unique id only selected instance',
      manager.delete_character_item('Ария', second.id) is True
      and [item.id for item in manager.get_character_items('Ария')]
      == [first.id, third.id])
check('numbers stay after deleting middle instance',
      [manager.character_item_display_name('Ария', item)
       for item in manager.get_character_items('Ария')]
      == ['Кольцо защиты №1', 'Кольцо защиты №3'])
check('delete with wrong id does nothing',
      manager.delete_character_item('Ария', 'missing-id') is False
      and len(manager.get_character_items('Ария')) == 2)
check('delete one instance does not affect other character',
      len(manager.get_character_items('Борис')) == 1)

fourth = manager.add_character_item(
    'Ария', '10', name='Кольцо защиты', link=ITEM_RING.link,
    types=ITEM_RING.types, rarities=ITEM_RING.rarities,
    attunements=ITEM_RING.attunements)
check('next instance gets next free number',
      fourth.number == 4 and fourth.id not in
      (first.id, second.id, third.id))

manager.cache_magic_item(
    '11', name='Сумка хранения', link=ITEM_BAG.link,
    types=ITEM_BAG.types, rarities=ITEM_BAG.rarities,
    attunements=ITEM_BAG.attunements,
    blocks=description.blocks_from_html(BAG_BODY))
bag_instance = manager.add_character_item(
    'Ария', '11', name='Сумка хранения', link=ITEM_BAG.link,
    types=ITEM_BAG.types, rarities=ITEM_BAG.rarities,
    attunements=ITEM_BAG.attunements,
    blocks=description.blocks_from_html(BAG_BODY))
check('different item starts numbering at one',
      bag_instance.number == 1)

raw = save_json(manager)
raw_aria = next(c for c in raw['characters'] if c['name'] == 'Ария')
raw_item = raw_aria['items'][0]
check('saved format has character id and items',
      raw.get('version') == 2 and raw_aria.get('id') == aria.id
      and len(raw_aria['items']) == 4)
check('instance json has id, item_id, character_id, number, charges and rarity',
      set(raw_item.keys()) == {
          'id', 'item_id', 'character_id', 'number',
          'charges_enabled', 'charges_manual', 'charges_current',
          'charges_max', 'charges_max_manual', 'rarity'}
      and raw_item['character_id'] == aria.id)
check('full description not copied into character instance',
      'blocks' not in raw_item and 'name' not in raw_item)
check('item descriptions kept in shared cache',
      '11' in raw.get('magic_items', {})
      and raw['magic_items']['11'].get('blocks'))

reloaded = CharacterManager()
check('character id survives reload',
      reloaded.get_character('Ария').id == aria.id)
check('items and unique ids survive reload',
      [item.id for item in reloaded.get_character_items('Ария')]
      == [first.id, third.id, fourth.id, bag_instance.id])
check('numbers survive reload',
      [item.number for item in reloaded.get_character_items('Ария')]
      == [1, 3, 4, 1])
check('shared cache survives reload',
      reloaded.get_magic_item('11') is not None
      and bool(reloaded.get_magic_item('11')['blocks'])
      and reloaded.get_magic_item('11')['types'] == ['Чудесный предмет'])
reloaded.delete_character_item('Ария', bag_instance.id)
check('deleting instance prunes unused shared cache',
      reloaded.get_magic_item('11') is None
      and reloaded.get_magic_item('10') is not None)

# ---------- Миграция старого сохранения ----------

legacy_manager, legacy_folder = fresh_manager()
legacy_path = os.path.join(legacy_folder, 'MagicBook', 'characters.json')
os.makedirs(os.path.dirname(legacy_path), exist_ok=True)
with open(legacy_path, 'w', encoding='utf-8') as handle:
    json.dump({
        'version': 2,
        'characters': [{'name': 'Старый', 'spells': []}],
        'descriptions': {},
        'creatures': {},
        'scenes': [],
    }, handle, ensure_ascii=False)
migrated = CharacterManager()
check('legacy character gets id and empty items',
      bool(migrated.get_character('Старый').id)
      and migrated.get_character_items('Старый') == [])
saved_legacy = save_json(migrated)
check('legacy migrated file has new fields',
      'id' in saved_legacy['characters'][0]
      and saved_legacy['characters'][0]['items'] == []
      and 'magic_items' in saved_legacy)

# ---------- UI: переключение, каталог, выдача, удаление, карточка ----------

ui.check_internet = lambda timeout=5.0: False
ui.fetch_spells = lambda timeout=20: (False, [])
bestiary_section.bestiary_api.get_bestiary = lambda force=False: (False, None)

os.environ['APPDATA'] = tempfile.mkdtemp(prefix='mbcharui_')
root = tk.Tk()
root.geometry('1120x760')
app = shell_main.AppShell(root)
pump(root)
book = app.magic_book
ui_manager = book.manager
ui_manager.create_character('Ария')
ui_manager.create_character('Борис')
ui_manager.add_character_item(
    'Борис', '12', name='Меч +1', link=ITEM_SWORD.link,
    types=ITEM_SWORD.types, rarities=ITEM_SWORD.rarities,
    attunements=ITEM_SWORD.attunements)
book._open_character('Ария')
pump(root)
frame = book.character_frame
check('spell book view has switch button',
      any(text == 'Магические предметы' for text, _ in buttons(frame)))

toggle = next(button for text, button in buttons(frame)
              if text == 'Магические предметы')
toggle.invoke()
pump(root)
frame = book.character_frame
check('switch opens character magic items view',
      book.current_character == 'Ария' and book.character_view == 'items'
      and any(text == 'Книга заклинаний' for text, _ in buttons(frame))
      and any(text == 'Добавить предмет' for text, _ in buttons(frame)))
check('empty items state shown',
      any('нет магических предметов' in text for text in labels(frame)))

toggle = next(button for text, button in buttons(frame)
              if text == 'Книга заклинаний')
toggle.invoke()
pump(root)
frame = book.character_frame
check('switch back returns to same character spell book',
      book.current_character == 'Ария' and book.character_view == 'spells'
      and any(text == 'Магические предметы' for text, _ in buttons(frame)))

toggle = next(button for text, button in buttons(frame)
              if text == 'Магические предметы')
toggle.invoke()
pump(root)
frame = book.character_frame
add_item_button = next(button for text, button in buttons(frame)
                       if text == 'Добавить предмет')
add_item_button.invoke()
pump(root, 10)
section = app._magic_items_controller()
check('add item opens general catalog in assign mode',
      app.current == 'magic-items' and section is not None
      and section.assign_character == 'Ария'
      and any('Выбор предмета для персонажа «Ария»' in text
              for text in labels(section.cover))
      and any(text == 'Вернуться к предметам персонажа'
              for text, _ in buttons(section.cover)))

# Оба способа выдачи должны идти через один механизм.
calls = []
original_assign = section.assign_handler


def counting_assign(character_name, item):
    calls.append((character_name, item.id))
    return original_assign(character_name, item)


section.assign_handler = counting_assign

ring_row = next(row for row, item in section._row_map.items()
                if item.id == '10')
capture = []
schedule_dialog_button(root, 'Готово', 'Понятно', capture)
section._open_row(ring_row, add=True)
pump(root, 12)
instances = ui_manager.get_character_items('Ария')
check('plus adds item to character',
      len(instances) == 1 and instances[0].item_id == '10'
      and instances[0].number == 1)
check('success confirmation shown',
      capture and any(any('Кольцо защиты' in text and 'Ария' in text
                          for text in dialog_labels)
                      for dialog_labels in capture))

# Кнопка «Выдать персонажу» в карточке общего каталога.
section.open_item('10')
pump(root, 10)
card = find_toplevel(root, 'Кольцо защиты')
check('catalog item card opened', card is not None)
if card is not None:
    assign_in_card = next(
        (button for text, button in buttons(card)
         if text == 'Выдать персонажу'), None)
    check('card has assign button', assign_in_card is not None)
    capture = []
    schedule_dialog_button(root, 'Готово', 'Понятно', capture)
    assign_in_card.invoke()
    pump(root, 12)
    instances = ui_manager.get_character_items('Ария')
    check('card button adds new instance',
          len(instances) == 2 and sorted(i.number for i in instances)
          == [1, 2] and instances[0].id != instances[1].id)
    check('card assignment confirmation shown',
          capture and any(any('Кольцо защиты' in text and 'Ария' in text
                              for text in dialog_labels)
                          for dialog_labels in capture))
    card.destroy()
    pump(root, 3)

# Третий экземпляр через «+».
capture = []
schedule_dialog_button(root, 'Готово', 'Понятно', capture)
section._open_row(ring_row, add=True)
pump(root, 12)
instances = ui_manager.get_character_items('Ария')
check('both add buttons use shared mechanism',
      calls == [('Ария', '10'), ('Ария', '10'), ('Ария', '10')]
      and len(instances) == 3
      and [i.number for i in instances] == [1, 2, 3])

# Повторное нажатие во время обработки игнорируется.
section._assigning = True
before_reentry = len(ui_manager.get_character_items('Ария'))
reentry_result = section._assign_item(ITEM_RING)
section._assigning = False
check('repeated click during processing ignored',
      reentry_result is None
      and len(ui_manager.get_character_items('Ария')) == before_reentry)

# Возврат в персональный раздел по кнопке.
return_button = next(button for text, button in buttons(section.cover)
                     if text == 'Вернуться к предметам персонажа')
return_button.invoke()
pump(root, 10)
frame = book.character_frame
check('return button opens personal items view',
      app.current == 'magic-book' and book.current_character == 'Ария'
      and book.character_view == 'items')
texts = labels(frame)
rows = item_tree_rows(frame)
check('personal list shows numbered duplicates',
      item_tree_names(frame) == [
          'Кольцо защиты №1', 'Кольцо защиты №2', 'Кольцо защиты №3'])
check('personal list shows type, rarity and attunement',
      len(rows) == 3 and all(
          values[1] == 'Кольцо' and values[2] == 'Редкий'
          and values[3] == 'Требуется' and values[4] == ''
          and values[5] == '✕'
          for _iid, values in rows))

# Удаление второго экземпляра через кнопку и подтверждение.
second_id = ui_manager.get_character_items('Ария')[1].id
tree = find_item_tree(frame)
check('every item row has delete affordance',
      len(rows) == 3 and all(values[5] == '✕' for _iid, values in rows))
capture = []
schedule_dialog_button(root, 'Удалить магический предмет', 'Удалить',
                       capture)
click_tree_cell(root, tree, second_id, '#6')
pump(root, 10)
frame = book.character_frame
texts = labels(frame)
check('delete confirmation has clear text',
      capture and any(any('Удалить этот магический предмет у персонажа?'
                          in text for text in dialog_labels)
                      for dialog_labels in capture))
check('deleting instance keeps others and their numbers',
      second_id not in [i.id for i in
                        ui_manager.get_character_items('Ария')]
      and item_tree_names(frame) == [
          'Кольцо защиты №1', 'Кольцо защиты №3'])

# Отмена удаления ничего не меняет.
capture = []
tree = find_item_tree(frame)
first_id = tree.get_children()[0]
schedule_dialog_button(root, 'Удалить магический предмет', 'Отмена',
                       capture)
click_tree_cell(root, tree, first_id, '#6')
pump(root, 8)
frame = book.character_frame
check('cancel delete changes nothing',
      len(ui_manager.get_character_items('Ария')) == 2)

# Следующий добавленный экземпляр получает №4.
add_item_button = next(button for text, button in buttons(frame)
                       if text == 'Добавить предмет')
add_item_button.invoke()
pump(root, 10)
section = app._magic_items_controller()
ring_row = next(row for row, item in section._row_map.items()
                if item.id == '10')
schedule_dialog_button(root, 'Готово', 'Понятно')
section._open_row(ring_row, add=True)
pump(root, 12)
return_button = next(button for text, button in buttons(section.cover)
                     if text == 'Вернуться к предметам персонажа')
return_button.invoke()
pump(root, 10)
frame = book.character_frame
texts = labels(frame)
check('next instance after deletion gets next free number',
      item_tree_names(frame) == [
          'Кольцо защиты №1', 'Кольцо защиты №3', 'Кольцо защиты №4'])

# Открытие карточки из персонального списка.
tree = find_item_tree(frame)
first_id = next(
    iid for iid, values in item_tree_rows(frame)
    if values[0] == 'Кольцо защиты №1')
click_tree_cell(root, tree, first_id, '#1')
pump(root, 12)
personal_card = find_toplevel(root, 'Кольцо защиты')
check('personal item opens full card', personal_card is not None)
if personal_card is not None:
    card_texts = labels(personal_card)
    check('personal card shows metadata and description',
          any('Кольцо' in text and 'Редкий' in text
              and 'Требуется настройка' in text for text in card_texts))
    plain = ''
    for child in walk(personal_card):
        if hasattr(child, 'get_plain_text'):
            plain = child.get_plain_text()
    check('personal card shows cached/full description',
          'Вы получаете +1 к КД' in plain
          and 'Первый пункт' in plain)
    personal_card.destroy()
    pump(root, 4)
record = ui_manager.get_magic_item('10')
check('opened item description cached locally for offline',
      record is not None and bool(record.get('blocks')))
raw_ui = save_json(ui_manager)
saved_aria = next(c for c in raw_ui['characters'] if c['name'] == 'Ария')
check('character items remain references in save',
      all('blocks' not in item for item in saved_aria['items'])
      and bool(raw_ui['magic_items']['10']['blocks']))

# Другой персонаж показывает только свои предметы.
book._open_character('Борис')
pump(root, 8)
frame = book.character_frame
toggle = next(button for text, button in buttons(frame)
              if text == 'Магические предметы')
toggle.invoke()
pump(root, 8)
frame = book.character_frame
texts = labels(frame)
check('other character sees own items only',
      'Меч +1' in item_tree_names(frame)
      and all('Кольцо' not in name
              for name in item_tree_names(frame)))

# Выдача напрямую из общего каталога текущему персонажу.
book._open_character('Ария')
pump(root, 6)
app.open_magic_items_for_character('Ария')
pump(root, 10)
section = app._magic_items_controller()
# Возврат и прямой переход по вкладке очищает режим выбора,
# но получатель определяется по текущему персонажу.
app._on_nav('magic-items')
pump(root, 4)
section = app._magic_items_controller()
check('direct nav clears assign banner',
      section.assign_character is None)
capture = []
schedule_dialog_button(root, 'Готово', 'Понятно', capture)
before_count = len(ui_manager.get_character_items('Ария'))
section._assign_item(ITEM_BAG)
pump(root, 12)
aria_items = ui_manager.get_character_items('Ария')
check('direct catalog plus adds to current character',
      len(aria_items) == before_count + 1
      and any(item.item_id == '11' for item in aria_items)
      and len(ui_manager.get_character_items('Борис')) == 1)

# Плашка поиска, фильтры и колонки в персональном разделе.
app.open_character_items('Ария')
pump(root, 10)
frame = book.character_frame
rows = item_tree_rows(frame)
check('personal list shows type, rarity and attunement for mixed items',
      len(rows) == 4
      and any(values[0] == 'Сумка хранения'
              and values[1] == 'Чудесный предмет'
              and values[2] == 'Необычный' and values[3] == '—'
              for _iid, values in rows)
      and sum(1 for _iid, values in rows
              if values[0].startswith('Кольцо защиты')) == 3)
check('character items search and filters panel present',
      any(text == 'Сбросить' for text, _ in buttons(frame))
      and any(text == 'Свернуть' for text, _ in buttons(frame))
      and set(book.character_items_filters.keys())
      == {'type', 'rarity', 'attunement'})

book.character_items_search_var.set('сумка')
pump(root, 3)
check('personal search finds item',
      item_tree_names(frame) == ['Сумка хранения'])
book.character_items_search_var.set('кольцо')
pump(root, 3)
check('personal search works for duplicate names',
      item_tree_names(frame) == [
          'Кольцо защиты №1', 'Кольцо защиты №3', 'Кольцо защиты №4'])
book.character_items_search_var.set('неттакого')
pump(root, 3)
check('personal search shows empty result',
      item_tree_names(frame) == []
      and 'Ничего не найдено' in labels(frame))
book.character_items_search_var.set('')
pump(root, 3)

book.character_items_filters['type'].set_selected({'Чудесный предмет'})
book._apply_character_item_filters()
pump(root, 3)
check('personal type filter works',
      item_tree_names(frame) == ['Сумка хранения'])
book.character_items_search_var.set('кольцо')
pump(root, 3)
check('personal search combines with filter',
      item_tree_names(frame) == []
      and 'Ничего не найдено' in labels(frame))
book.character_items_search_var.set('')
pump(root, 2)
book.character_items_filters['type'].set_selected(
    {'Кольцо', 'Чудесный предмет'})
book.character_items_filters['rarity'].set_selected({'Редкий'})
book.character_items_filters['attunement'].set_selected(
    {'Требуется настройка'})
book._apply_character_item_filters()
pump(root, 3)
check('personal multiple filters combine',
      item_tree_names(frame) == [
          'Кольцо защиты №1', 'Кольцо защиты №3', 'Кольцо защиты №4'])

filters_frame = (
    book.character_items_filters['type'].button.master.master)
toggle = next(button for text, button in buttons(frame)
              if text == 'Свернуть')
toggle.invoke()
pump(root, 3)
check('personal filters collapse and keep values',
      book.character_item_filters_collapsed
      and not filters_frame.winfo_manager()
      and book.character_items_filters['type'].selected
      == {'Кольцо', 'Чудесный предмет'}
      and book.character_items_filters['rarity'].selected == {'Редкий'}
      and book.character_items_filters['attunement'].selected
      == {'Требуется настройка'}
      and item_tree_names(frame) == [
          'Кольцо защиты №1', 'Кольцо защиты №3', 'Кольцо защиты №4'])
toggle = next(button for text, button in buttons(frame)
              if text == 'Показать')
toggle.invoke()
pump(root, 3)
check('personal filters expand and keep values',
      not book.character_item_filters_collapsed
      and bool(filters_frame.winfo_manager())
      and book.character_items_filters['type'].selected
      == {'Кольцо', 'Чудесный предмет'})
reset = next(button for text, button in buttons(frame)
             if text == 'Сбросить')
reset.invoke()
pump(root, 3)
check('personal reset clears search and filters',
      book.character_items_search_var.get() == ''
      and all(not widget.selected
              for widget in book.character_items_filters.values())
      and len(item_tree_names(frame)) == 4)

# Ошибка: нет выбранного персонажа.
app._magic_assign_character = None
book.current_character = None
before_total = (len(ui_manager.get_character_items('Ария'))
                + len(ui_manager.get_character_items('Борис')))
capture = []
schedule_dialog_button(root, 'Выдать предмет', 'Понятно', capture)
section._assign_item(ITEM_SWORD)
pump(root, 10)
check('assignment without character explains error',
      capture and any(any('откройте лист персонажа' in text.lower()
                          for text in dialog_labels)
                      for dialog_labels in capture)
      and before_total == (len(ui_manager.get_character_items('Ария'))
                           + len(ui_manager.get_character_items('Борис'))))

# ---------- Заряды в персональном разделе (UI) ----------

charged_blocks = description.blocks_from_html(
    '<div itemprop="description"><p>У этого предмета 7 зарядов. '
    'Вы можете потратить 1 заряд, чтобы выстрелить.</p></div>')
plain_blocks = description.blocks_from_html(
    '<div itemprop="description"><p>Простое кольцо без зарядов.</p></div>')
wand_instance = ui_manager.add_character_item(
    'Ария', '20', name='Волшебная палочка', link='/items/20-wand/',
    types=('Палочка',), rarities=('Необычный',),
    attunements=('Требуется настройка',), blocks=charged_blocks)
plain_instance = ui_manager.add_character_item(
    'Ария', '21', name='Обычное кольцо', link='/items/21-ring/',
    types=('Кольцо',), rarities=('Обычный',),
    attunements=('Не требуется настройка',), blocks=plain_blocks)
app.open_character_items('Ария')
pump(root, 10)
frame = book.character_frame
rows = item_tree_rows(frame)
wand_row = next(((iid, values) for iid, values in rows
                 if values[0] == 'Волшебная палочка'), None)
check('charged item shows counter in personal list',
      wand_row is not None and wand_row[1][4] == '0/7')
charge_buttons = [button for text, button in buttons(frame)
                  if text == '0/7']
check('square charge counter button exists', len(charge_buttons) == 1)

if charge_buttons:
    charge_buttons[0].invoke()
    pump(root, 8)
    charges_dialog = find_toplevel(root, 'Заряды')
    check('charge counter opens modal dialog', charges_dialog is not None)
    if charges_dialog is not None:
        dialog_texts = labels(charges_dialog)
        check('charge dialog shows maximum',
              any('Максимум зарядов: 7' in text for text in dialog_texts))
        dialog_buttons = dict(buttons(charges_dialog))
        check('charge dialog has minus, plus and close buttons',
              '−' in dialog_buttons and '+' in dialog_buttons
              and 'Закрыть' in dialog_buttons)
        entries = [child for child in walk(charges_dialog)
                   if isinstance(child, tk.Entry)]
        check('charge dialog shows current and maximum fields',
              len(entries) >= 2 and entries[0].get() == '7'
              and entries[-1].get() == '0')
        if entries and '+' in dialog_buttons and '−' in dialog_buttons:
            entry = entries[-1]
            plus = dialog_buttons['+']
            minus = dialog_buttons['−']
            plus.invoke()
            pump(root, 2)
            plus.invoke()
            pump(root, 2)
            check('plus button increments charges', entry.get() == '2')
            minus.invoke()
            pump(root, 2)
            minus.invoke()
            pump(root, 2)
            minus.invoke()
            pump(root, 2)
            check('minus button stops at zero', entry.get() == '0')
            entry.delete(0, 'end')
            entry.insert(0, 'abc')
            pump(root, 2)
            check('charge input rejects letters',
                  not entry.get() or entry.get().isdigit())
            entry.delete(0, 'end')
            entry.insert(0, '3')
            pump(root, 2)
            check('charge input accepts valid integer', entry.get() == '3')
            entry.delete(0, 'end')
            entry.insert(0, '9')
            pump(root, 2)
            check('charge input warns above maximum',
                  entry.get() == '9'
                  and any('Не более 7' in text
                          for text in labels(charges_dialog)))
            close_button = dialog_buttons.get('Закрыть')
            if close_button is not None:
                close_button.invoke()
                pump(root, 18)
            wand_now = ui_manager.get_character_item(
                'Ария', wand_instance.id)
            check('closing dialog saves last valid charges only',
                  wand_now.charges_current == 3)
            frame = book.character_frame
            check('counter in personal list updates after closing',
                  any(text == '3/7' for text, _ in buttons(frame)))
            check('personal list shows updated charges value',
                  any(values[0] == 'Волшебная палочка'
                      and values[4] == '3/7'
                      for _iid, values in item_tree_rows(frame)))

# Редактирование максимума и ограничение кнопки «+» в той же модалке.
frame = book.character_frame
charge_buttons = [button for text, button in buttons(frame)
                  if text == '3/7']
if charge_buttons:
    charge_buttons[0].invoke()
    pump(root, 8)
    charges_dialog = find_toplevel(root, 'Заряды')
    if charges_dialog is not None:
        entries = [child for child in walk(charges_dialog)
                   if isinstance(child, tk.Entry)]
        dialog_buttons = dict(buttons(charges_dialog))
        if len(entries) >= 2:
            max_entry = entries[0]
            current_entry = entries[-1]
            current_entry.delete(0, 'end')
            current_entry.insert(0, '7')
            pump(root, 2)
            max_entry.delete(0, 'end')
            max_entry.insert(0, '5')
            pump(root, 2)
            check('max field updates maximum info',
                  any('Максимум зарядов: 5' in text
                      for text in labels(charges_dialog)))
            check('changing maximum clamps current value',
                  current_entry.get() == '5')
        if '+' in dialog_buttons:
            dialog_buttons['+'].invoke()
            pump(root, 2)
        check('plus button does not exceed edited maximum',
              len(entries) >= 2 and entries[-1].get() == '5')
        if 'Закрыть' in dialog_buttons:
            dialog_buttons['Закрыть'].invoke()
            pump(root, 18)
wand_after_max = ui_manager.get_character_item(
    'Ария', wand_instance.id)
check('edited maximum and clamped value saved',
      wand_after_max.charges_current == 5
      and wand_after_max.charges_max == 5
      and wand_after_max.charges_max_manual is True)
ui_manager.set_character_item_charges_max(
    'Ария', wand_instance.id, 7)
ui_manager.set_character_item_charges_current(
    'Ария', wand_instance.id, 3)
app.open_character_items('Ария')
pump(root, 8)
frame = book.character_frame

# Ручное включение для нераспознанного предмета через карточку.
plain_id = next(iid for iid, values in item_tree_rows(frame)
                if values[0] == 'Обычное кольцо')
tree = find_item_tree(frame)
click_tree_cell(root, tree, plain_id, '#1')
pump(root, 12)
plain_card = find_toplevel(root, 'Обычное кольцо')
check('plain item card opened from personal list',
      plain_card is not None)
if plain_card is not None:
    add_charges = next((button for text, button in buttons(plain_card)
                        if text == 'Добавить заряды'), None)
    check('card has add charges button', add_charges is not None)
    if add_charges is not None:
        add_charges.invoke()
        pump(root, 6)
        check('card button becomes remove charges',
              any(text == 'Удалить заряды'
                  for text, _ in buttons(plain_card)))
    memory_plain = ui_manager.get_character_item('Ария', plain_instance.id)
    check('manual enable creates zero counter without maximum',
          memory_plain.charges_enabled is True
          and memory_plain.charges_manual is True
          and memory_plain.charges_current == 0
          and memory_plain.charges_max == 0)
    plain_card.close()
    pump(root, 6)
frame = book.character_frame
check('manual enabled item shows counter in list',
      any(values[0] == 'Обычное кольцо' and values[4] == '0'
          for _iid, values in item_tree_rows(frame))
      and any(text == '0' for text, _ in buttons(frame)))

# Окно зарядов при неизвестном максимуме.
zero_buttons = [button for text, button in buttons(frame) if text == '0']
if zero_buttons:
    zero_buttons[0].invoke()
    pump(root, 8)
    charges_dialog = find_toplevel(root, 'Заряды')
    if charges_dialog is not None:
        check('unknown maximum shown in dialog',
              any('не указан' in text for text in labels(charges_dialog)))
        entries = [child for child in walk(charges_dialog)
                   if isinstance(child, tk.Entry)]
        dialog_buttons = dict(buttons(charges_dialog))
        if '+' in dialog_buttons:
            dialog_buttons['+'].invoke()
            pump(root, 2)
        check('unknown maximum allows increment', entries
              and entries[-1].get() == '1')
        if len(entries) >= 2:
            entries[0].delete(0, 'end')
            entries[0].insert(0, '4')
            pump(root, 2)
            check('maximum can be set from unknown',
                  any('Максимум зарядов: 4' in text
                      for text in labels(charges_dialog)))
        if 'Закрыть' in dialog_buttons:
            dialog_buttons['Закрыть'].invoke()
            pump(root, 18)
plain_after_max = ui_manager.get_character_item(
    'Ария', plain_instance.id)
check('unknown maximum value saved',
      plain_after_max.charges_current == 1
      and plain_after_max.charges_max == 4
      and plain_after_max.charges_max_manual is True)

# Ручное отключение и повторное включение в карточке.
app.open_character_items('Ария')
pump(root, 8)
frame = book.character_frame
plain_id = next(iid for iid, values in item_tree_rows(frame)
                if values[0] == 'Обычное кольцо')
click_tree_cell(root, find_item_tree(frame), plain_id, '#1')
pump(root, 12)
plain_card = find_toplevel(root, 'Обычное кольцо')
if plain_card is not None:
    remove_charges = next((button for text, button in buttons(plain_card)
                           if text == 'Удалить заряды'), None)
    check('card has remove charges button', remove_charges is not None)
    if remove_charges is not None:
        remove_charges.invoke()
        pump(root, 6)
        check('card button returns to add charges',
              any(text == 'Добавить заряды'
                  for text, _ in buttons(plain_card)))
    plain_card.close()
    pump(root, 6)
check('manual disable hides counter',
      ui_manager.get_character_item(
          'Ария', plain_instance.id).charges_enabled is False
      and all(values[4] == '' for iid, values in item_tree_rows(
          book.character_frame) if iid == plain_instance.id))

# Автоопределённый предмет: выключение не перетирается повторным разбором.
app.open_character_items('Ария')
pump(root, 8)
frame = book.character_frame
wand_id = next(iid for iid, values in item_tree_rows(frame)
               if values[0] == 'Волшебная палочка')
click_tree_cell(root, find_item_tree(frame), wand_id, '#1')
pump(root, 12)
wand_card = find_toplevel(root, 'Волшебная палочка')
if wand_card is not None:
    remove = next((button for text, button in buttons(wand_card)
                   if text == 'Удалить заряды'), None)
    check('auto-detected item card has remove charges button',
          remove is not None)
    if remove is not None:
        remove.invoke()
        pump(root, 6)
    wand_card.close()
    pump(root, 6)
ui_manager.cache_magic_item('20', blocks=charged_blocks)
check('manual disable is not overridden by reparsing',
      ui_manager.get_character_item(
          'Ария', wand_instance.id).charges_enabled is False
      and ui_manager.get_character_item(
          'Ария', wand_instance.id).charges_manual is True)
app.open_character_items('Ария')
pump(root, 8)
frame = book.character_frame
wand_id = next(iid for iid, values in item_tree_rows(frame)
               if values[0] == 'Волшебная палочка')
check('disabled auto item has no counter in list',
      all(values[4] == '' for iid, values in item_tree_rows(frame)
          if iid == wand_id)
      and not any(text == '3/7' for text, _ in buttons(frame)))

# Повторное ручное включение сохраняет найденный максимум.
click_tree_cell(root, find_item_tree(frame), wand_id, '#1')
pump(root, 12)
wand_card = find_toplevel(root, 'Волшебная палочка')
if wand_card is not None:
    add = next((button for text, button in buttons(wand_card)
                if text == 'Добавить заряды'), None)
    if add is not None:
        add.invoke()
        pump(root, 6)
    wand_card.close()
    pump(root, 6)
memory_wand = ui_manager.get_character_item('Ария', wand_instance.id)
check('manual re-enable starts at zero and keeps maximum',
      memory_wand.charges_enabled is True
      and memory_wand.charges_current == 0
      and memory_wand.charges_max == 7)

# Дубликаты предметов имеют независимые счётчики.
wand2 = ui_manager.add_character_item(
    'Ария', '20', name='Волшебная палочка', link='/items/20-wand/',
    types=('Палочка',), rarities=('Необычный',),
    attunements=('Требуется настройка',), blocks=charged_blocks)
ui_manager.set_character_item_charges_current(
    'Ария', wand_instance.id, 3)
app.open_character_items('Ария')
pump(root, 8)
frame = book.character_frame
rows = item_tree_rows(frame)
check('duplicate items show independent counters',
      any(values[0] == 'Волшебная палочка №1' and values[4] == '3/7'
          for _iid, values in rows)
      and any(values[0] == 'Волшебная палочка №2' and values[4] == '0/7'
              for _iid, values in rows))
first_charge = next((button for text, button in buttons(frame)
                     if text == '3/7'), None)
if first_charge is not None:
    first_charge.invoke()
    pump(root, 8)
    charges_dialog = find_toplevel(root, 'Заряды')
    if charges_dialog is not None:
        dialog_buttons = dict(buttons(charges_dialog))
        if '+' in dialog_buttons:
            dialog_buttons['+'].invoke()
            pump(root, 2)
        if 'Закрыть' in dialog_buttons:
            dialog_buttons['Закрыть'].invoke()
            pump(root, 18)
check('changing one duplicate counter leaves other unchanged',
      ui_manager.get_character_item(
          'Ария', wand_instance.id).charges_current == 4
      and ui_manager.get_character_item(
          'Ария', wand2.id).charges_current == 0)

# В общем каталоге счётчиков и кнопок зарядов нет.
app.show('magic-items')
pump(root, 8)
section = app._magic_items_controller()
catalog_rows = [
    tuple(str(value) for value in section.tree.item(iid, 'values'))
    for iid in section.tree.get_children()
]
check('general catalog has no charge counters',
      bool(catalog_rows) and all(len(values) == 5 for values in catalog_rows)
      and all(values[4] in ('+', '') for values in catalog_rows)
      and not any(text in ('0/7', '3/7', '4/7', '0')
                  for text, _ in buttons(section.cover)))

# Ручные настройки сохраняются после перезапуска UI-хранилища.
reloaded_ui = CharacterManager()
reloaded_wand = reloaded_ui.get_character_item(
    'Ария', wand_instance.id)
check('manual max and current persist after reload',
      reloaded_wand is not None
      and reloaded_wand.charges_current == 4
      and reloaded_wand.charges_max == 7
      and reloaded_wand.charges_max_manual is True)

root.destroy()
print('FAILURES', len(failures))
sys.exit(1 if failures else 0)
