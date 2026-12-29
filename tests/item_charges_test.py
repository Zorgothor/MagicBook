"""Автоопределение зарядов магических предметов и их хранение."""

import json
import os
import sys
import tempfile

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

import description
import item_charges
from characters import CharacterManager

failures = []


def check(label, condition):
    print(('PASS ' if condition else 'FAIL ') + label)
    if not condition:
        failures.append(label)


def blocks_for(html_text):
    return description.blocks_from_html(
        '<div itemprop="description">' + html_text + '</div>')


def fresh_manager():
    folder = tempfile.mkdtemp(prefix='mbcharges_')
    os.environ['APPDATA'] = folder
    return CharacterManager(), folder


def save_json(manager):
    with open(manager.path, encoding='utf-8') as handle:
        return json.load(handle)


# ---------- Парсер описаний ----------

PARSER_CASES = [
    ('У этого предмета 7 зарядов.', (True, 7)),
    ('Предмет имеет 5 зарядов.', (True, 5)),
    ('Содержит 10 зарядов.', (True, 10)),
    ('У палочки 7 зарядов. Пока вы держите её, вы можете потратить 1 заряд.',
     (True, 7)),
    ('Предмет имеет заряды.', (True, 0)),
    ('У предмета есть заряды.', (True, 0)),
    ('У предмета имеется 7 зарядов.', (True, 7)),
    ('Обладает 3 зарядами.', (True, 3)),
    ('В палочке 7 зарядов.', (True, 7)),
    ('Внутри палочки находится 5 зарядов.', (True, 5)),
    ('Палочка с 5 зарядами.', (True, 5)),
    ('Максимальное количество зарядов: 7', (True, 7)),
    ('Максимум зарядов — 7', (True, 7)),
    ('Заряды: 7', (True, 7)),
    ('Заряды | 7', (True, 7)),
    ('Зарядов у предмета: 7', (True, 7)),
    ('Предмет с запасом из 12 зарядов.', (True, 12)),
    ('7 зарядов позволяют использовать свойство.', (True, 7)),
    ('Заряды восстанавливаются на рассвете.', (True, 0)),
    ('Предмет не имеет зарядов.', (False, 0)),
    ('У предмета нет зарядов.', (False, 0)),
    ('Предмет без зарядов.', (False, 0)),
    ('Не требуется зарядов.', (False, 0)),
    ('Заряды не требуются.', (False, 0)),
    ('У предмета есть свойство заряда.', (False, 0)),
    ('У него есть способность тратить 1 заряд.', (False, 0)),
    ('Каждый раз тратит 1 заряд.', (False, 0)),
    ('Восстанавливает 1к6 зарядов на рассвете.', (False, 0)),
    ('Заряженный клинок светится.', (False, 0)),
    ('На мече выгравирован знак заряда.', (False, 0)),
    ('У предмета 0 зарядов.', (False, 0)),
    ('', (False, 0)),
]
for source, expected in PARSER_CASES:
    got = item_charges.parse_charge_text(source)
    check('parser: %r -> %r' % (source, expected), got == expected)

blocks = blocks_for(
    '<p>У этого предмета 7 зарядов.</p>'
    '<p>Вы можете потратить 1 заряд, чтобы совершить выстрел.</p>')
check('parser reads item description blocks',
      item_charges.parse_charge_blocks(blocks) == (True, 7))
check('parser reads table blocks',
      item_charges.parse_charge_blocks([
          {'type': 'table', 'rows': [['Заряды', '7']]}
      ]) == (True, 7))
check('charges display known maximum',
      item_charges.charges_display(3, 7) == '3/7')
check('charges display unknown maximum',
      item_charges.charges_display(3, 0) == '3')
check('charges clamp to known maximum',
      item_charges.clamp_charges(20, 7) == 7
      and item_charges.clamp_charges(-5, 7) == 0)
check('charges clamp to global maximum',
      item_charges.clamp_charges(150, 0) == 99)
check('charges input helpers validate values',
      item_charges.parse_max_value('') == 0
      and item_charges.parse_max_value('0') == 0
      and item_charges.parse_max_value('7') == 7
      and item_charges.parse_max_value('1.5') is None
      and item_charges.parse_max_value('120') is None
      and item_charges.parse_current_value('3', 7) == 3
      and item_charges.parse_current_value('8', 7) is None
      and item_charges.parse_current_value('abc', 7) is None
      and item_charges.parse_current_value('0', 7) == 0)

# ---------- Хранилище: автоопределение и независимость экземпляров ----------

manager, _folder = fresh_manager()
aria = manager.create_character('Ария')
boris = manager.create_character('Борис')
charged_blocks = blocks_for(
    '<p>У этого предмета 7 зарядов. Вы можете потратить 1 заряд.</p>')
wand = manager.add_character_item(
    'Ария', '20', name='Волшебная палочка',
    link='/items/20-wand/', types=['Палочка'], rarities=['Необычный'],
    attunements=['Требуется настройка'], blocks=charged_blocks)
check('charged item detected automatically', wand.charges_enabled is True
      and wand.charges_manual is False and wand.charges_current == 0
      and wand.charges_max == 7 and wand.charges_max_manual is False)
check('charges text for new instance', manager.character_item_charges_text(
    wand) == '0/7')
wand2 = manager.add_character_item(
    'Ария', '20', name='Волшебная палочка',
    link='/items/20-wand/', types=['Палочка'], rarities=['Необычный'],
    attunements=['Требуется настройка'])
check('second duplicate gets independent counter',
      wand2.charges_enabled is True and wand2.charges_current == 0
      and wand2.charges_max == 7 and wand2.id != wand.id)
manager.set_character_item_charges_current('Ария', wand.id, 3)
check('current charges update only selected instance',
      manager.get_character_item('Ария', wand.id).charges_current == 3
      and manager.get_character_item('Ария', wand2.id).charges_current == 0)
check('current charges capped by maximum',
      manager.set_character_item_charges_current(
          'Ария', wand.id, 20).charges_current == 7)
check('invalid current value rejected',
      manager.set_character_item_charges_current(
          'Ария', wand.id, 'abc') is None
      and manager.get_character_item('Ария', wand.id).charges_current == 7)
manager.set_character_item_charges_current('Ария', wand.id, 3)

# Ручное отключение первого экземпляра не затрагивает второй и каталог.
catalog_before = json.dumps(manager.get_magic_item('20'), sort_keys=True)
disabled = manager.set_character_item_charges_enabled(
    'Ария', wand.id, False)
check('manual disable first instance only',
      disabled.charges_enabled is False
      and disabled.charges_manual is True
      and manager.get_character_item('Ария', wand2.id).charges_enabled
      is True)
check('manual toggle does not change general catalog',
      json.dumps(manager.get_magic_item('20'), sort_keys=True)
      == catalog_before)
# Повторный разбор описания не возвращает отключённый счётчик.
manager.cache_magic_item('20', blocks=charged_blocks)
check('reparse keeps manual disable',
      manager.get_character_item('Ария', wand.id).charges_enabled is False
      and manager.get_character_item('Ария', wand2.id).charges_enabled
      is True)
enabled = manager.set_character_item_charges_enabled(
    'Ария', wand.id, True)
check('manual enable starts from zero and keeps maximum',
      enabled.charges_enabled is True and enabled.charges_current == 0
      and enabled.charges_max == 7 and enabled.charges_manual is True)
manager.set_character_item_charges_current('Ария', wand.id, 5)

# Второй персонаж получает свои независимые заряды.
boris_wand = manager.add_character_item(
    'Борис', '20', name='Волшебная палочка',
    link='/items/20-wand/', blocks=charged_blocks)
check('other character has independent charges',
      boris_wand.charges_enabled is True and boris_wand.charges_current == 0
      and manager.get_character_item('Ария', wand.id).charges_current == 5)

# Предмет без распознанных зарядов: ручное включение.
plain_blocks = blocks_for('<p>Простое кольцо без особых свойств.</p>')
ring = manager.add_character_item(
    'Ария', '21', name='Кольцо', link='/items/21-ring/',
    blocks=plain_blocks)
check('unrecognized item has no counter',
      ring.charges_enabled is False and ring.charges_max == 0)
ring_manual = manager.set_character_item_charges_enabled(
    'Ария', ring.id, True)
check('manual enable works for unrecognized item',
      ring_manual.charges_enabled is True
      and ring_manual.charges_manual is True
      and ring_manual.charges_current == 0
      and ring_manual.charges_max == 0)
manager.set_character_item_charges_current('Ария', ring.id, 42)
check('unknown maximum allows up to 99',
      manager.get_character_item('Ария', ring.id).charges_current == 42
      and manager.set_character_item_charges_current(
          'Ария', ring.id, 150).charges_current == 99)

# Сохранение и загрузка.
raw = save_json(manager)
check('charges saved in instance json',
      all(key in raw['characters'][0]['items'][0]
          for key in ('charges_enabled', 'charges_manual',
                      'charges_current', 'charges_max',
                      'charges_max_manual')))
check('parser result saved in magic item cache',
      raw['magic_items']['20'].get('charges_detected') is True
      and raw['magic_items']['20'].get('charges_max') == 7)
reloaded = CharacterManager()
r_wand = reloaded.get_character_item('Ария', wand.id)
r_wand2 = reloaded.get_character_item('Ария', wand2.id)
r_ring = reloaded.get_character_item('Ария', ring.id)
check('charges survive reload',
      r_wand.charges_enabled is True and r_wand.charges_manual is True
      and r_wand.charges_current == 5 and r_wand.charges_max == 7
      and r_wand2.charges_enabled is True
      and r_wand2.charges_current == 0
      and r_ring.charges_enabled is True
      and r_ring.charges_current == 99 and r_ring.charges_max == 0)
check('manual override survives reparse after reload',
      reloaded.set_character_item_charges_enabled(
          'Ария', wand.id, False) is not None
      and reloaded.get_character_item('Ария', wand.id).charges_enabled
      is False)
reloaded.cache_magic_item('20', blocks=charged_blocks)
check('manual disable persists after cache refresh',
      reloaded.get_character_item('Ария', wand.id).charges_enabled is False)
check('reload keeps other character charges',
      reloaded.get_character_item('Борис', boris_wand.id).charges_current
      == 0)

# Удаление экземпляра удаляет и его заряды.
reloaded.delete_character_item('Ария', wand.id)
check('deleting instance removes its charges',
      reloaded.get_character_item('Ария', wand.id) is None
      and reloaded.get_character_item('Ария', wand2.id) is not None)

# ---------- Ручное редактирование максимума зарядов ----------

max_manager, _max_folder = fresh_manager()
max_manager.create_character('Ария')
max_wand = max_manager.add_character_item(
    'Ария', '40', name='Палочка максимума', link='/items/40-wand/',
    blocks=charged_blocks)
check('maximum starts from parser and is not manual',
      max_wand.charges_max == 7
      and max_wand.charges_max_manual is False)
max_manager.set_character_item_charges_current('Ария', max_wand.id, 6)
updated_max = max_manager.set_character_item_charges_max(
    'Ария', max_wand.id, 5)
check('manual maximum lowers max and clamps current',
      updated_max.charges_max == 5
      and updated_max.charges_max_manual is True
      and updated_max.charges_current == 5)
updated_max = max_manager.set_character_item_charges_max(
    'Ария', max_wand.id, 10)
check('manual maximum can be increased',
      updated_max.charges_max == 10
      and updated_max.charges_current == 5)
cleared_max = max_manager.set_character_item_charges_max(
    'Ария', max_wand.id, 0)
check('zero maximum means unknown',
      cleared_max.charges_max == 0
      and cleared_max.charges_max_manual is True
      and max_manager.character_item_charges_text(cleared_max) == '5')
max_manager.cache_magic_item('40', blocks=charged_blocks)
check('reparse does not overwrite manual maximum',
      max_manager.get_character_item(
          'Ария', max_wand.id).charges_max == 0)
check('invalid manual maximum rejected',
      max_manager.set_character_item_charges_max(
          'Ария', max_wand.id, 'abc') is None
      and max_manager.get_character_item(
          'Ария', max_wand.id).charges_max == 0)
check('manual maximum above 99 is capped',
      max_manager.set_character_item_charges_max(
          'Ария', max_wand.id, 120).charges_max == 99)
max_manager.set_character_item_charges_max('Ария', max_wand.id, 12)
max_manager.set_character_item_charges_current('Ария', max_wand.id, 9)
r_max_manager = CharacterManager()
r_max_item = r_max_manager.get_character_item('Ария', max_wand.id)
check('manual maximum and max_manual survive reload',
      r_max_item.charges_max == 12
      and r_max_item.charges_max_manual is True
      and r_max_item.charges_current == 9)
r_max_manager.cache_magic_item('40', blocks=charged_blocks)
r_max_item = r_max_manager.get_character_item('Ария', max_wand.id)
check('manual maximum survives reparse after reload',
      r_max_item.charges_max == 12
      and r_max_item.charges_max_manual is True)
# Ручное переключение счётчика не перетирает ручной максимум.
r_max_manager.set_character_item_charges_enabled(
    'Ария', max_wand.id, False)
r_max_manager.set_character_item_charges_enabled(
    'Ария', max_wand.id, True)
r_max_item = r_max_manager.get_character_item('Ария', max_wand.id)
check('toggle charges keeps manual maximum',
      r_max_item.charges_enabled is True
      and r_max_item.charges_max == 12
      and r_max_item.charges_max_manual is True)

# ---------- Миграция старого сохранения с кэшем описания ----------

legacy_manager, legacy_folder = fresh_manager()
legacy_path = os.path.join(legacy_folder, 'MagicBook', 'characters.json')
os.makedirs(os.path.dirname(legacy_path), exist_ok=True)
legacy_blocks = blocks_for('<p>Предмет имеет 5 зарядов.</p>')
with open(legacy_path, 'w', encoding='utf-8') as handle:
    json.dump({
        'version': 2,
        'characters': [{
            'id': 'char-1',
            'name': 'Старый',
            'spells': [],
            'items': [{
                'id': 'inst-1', 'item_id': '30',
                'character_id': 'char-1', 'number': 1,
            }],
        }],
        'descriptions': {},
        'creatures': {},
        'magic_items': {
            '30': {
                'name': 'Старая палочка',
                'link': '/items/30-old-wand/',
                'types': ['Палочка'], 'rarities': ['Редкий'],
                'attunements': ['Требуется настройка'],
                'blocks': description.stored_value(legacy_blocks),
            },
        },
        'scenes': [],
    }, handle, ensure_ascii=False)
migrated = CharacterManager()
legacy_item = migrated.get_character_item('Старый', 'inst-1')
check('legacy instance gets charges from cached description',
      legacy_item is not None and legacy_item.charges_enabled is True
      and legacy_item.charges_manual is False
      and legacy_item.charges_max_manual is False
      and legacy_item.charges_current == 0
      and legacy_item.charges_max == 5)
saved_migrated = save_json(migrated)
check('migrated save contains charges fields',
      'charges_enabled' in saved_migrated['characters'][0]['items'][0])

print('FAILURES', len(failures))
sys.exit(1 if failures else 0)
