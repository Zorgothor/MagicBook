"""Живая проверка каталога магических предметов dnd.su (нужна сеть)."""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
for folder in (os.path.join(PROJECT, 'common'),
               os.path.join(PROJECT, 'sections', 'magic-items')):
    sys.path.insert(0, folder)
sys.dont_write_bytecode = True

import description
import magic_items_api

failures = []


def check(label, condition):
    print(('PASS ' if condition else 'FAIL ') + label)
    if not condition:
        failures.append(label)


ok, catalog = magic_items_api.get_catalog(force=True)
check('live items catalog loaded', bool(ok and catalog and catalog.items))
if catalog:
    check('live items count', len(catalog.items) > 800)
    check('live items type order',
          'Кольцо' in catalog.type_order
          and 'Чудесный предмет' in catalog.type_order)
    check('live items rarity order',
          'Редкий' in catalog.rarity_order
          and 'Легендарный' in catalog.rarity_order)
    check('live items attunement order',
          'Требуется настройка' in catalog.attunement_order
          and 'Не требуется настройка' in catalog.attunement_order)
    check('live items sorted alphabetically',
          [magic_items_api.normalize_name(item.name)
           for item in catalog.items]
          == sorted(magic_items_api.normalize_name(item.name)
                    for item in catalog.items))
    check('live items have type and rarity',
          all(item.types and item.rarities and item.attunements
              for item in catalog.items))

    ring = magic_items_api.get_item('94')
    check('live item by stable id',
          ring is not None and 'Кольцо защиты' in ring.name
          and ring.link == '/items/94-ring-of-protection/'
          and 'Кольцо' in ring.types and 'Редкий' in ring.rarities
          and ring.requires_attunement)
    check('live item by link',
          magic_items_api.get_item('/items/94-ring-of-protection/') == ring)
    ok_details, details = magic_items_api.get_item_details('94')
    check('live item details loaded',
          ok_details and details and details.get('blocks'))
    if details:
        text = description.blocks_to_text(details['blocks'])
        check('live details have fields and description',
              'требуется настройка' in text.lower()
              and 'Рекомендованная стоимость' in text
              and 'КД' in text)
        check('live details cached',
              magic_items_api.get_item_details('94')[1] is details)

    bag = magic_items_api.get_item('227')
    check('live bag of holding found',
          bag is not None and 'Сумка хранения' in bag.name)
    if bag:
        ok_bag, bag_details = magic_items_api.get_item_details(bag.id)
        found_item_link = False
        if ok_bag and bag_details:
            for block in bag_details['blocks']:
                runs = list(block.get('runs') or [])
                runs += (list(block.get('label') or [])
                         + list(block.get('value') or []))
                for run in runs:
                    if run.get('item') == '/items/242-heward_s_handy_haversack/':
                        found_item_link = True
        check('live item description parses item links', found_item_link)

print('FAILURES', len(failures))
sys.exit(1 if failures else 0)
