"""Проверяет живой каталог бестиария dnd.su и фильтрацию."""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
for folder in (os.path.join(PROJECT, 'common'),
               os.path.join(PROJECT, 'sections', 'magic-book'),
               os.path.join(PROJECT, 'sections', 'bestiary')):
    sys.path.insert(0, folder)
sys.dont_write_bytecode = True

import bestiary_api
import bestiary_links

failures = []


def check(label, condition):
    print(('PASS ' if condition else 'FAIL ') + label)
    if not condition:
        failures.append(label)


ok, data = bestiary_api.get_bestiary(force=True)
check('live bestiary loaded', bool(ok and data and data.creatures))
if not data:
    print('FAILURES', len(failures))
    raise SystemExit(1)

check('creature count', len(data.creatures) > 2000)
check('sorted alphabetically', [bestiary_api.normalize_name(c.name) for c in data.creatures]
      == sorted(bestiary_api.normalize_name(c.name) for c in data.creatures))
check('letters from source', 'а' in data.letters and 'я' in data.letters)
check('cr values from source', {'0', '1/8', '1', '5', '30'} <= set(data.cr_values))
check('sizes from source', 'Крошечный' in data.size_order and 'Средний' in data.size_order)
check('types from source', 'Исчадие' in data.type_order
      and 'Гуманоид' in data.type_order)
check('creatures have size', all(c.sizes for c in data.creatures))
check('creatures have type', all(c.types for c in data.creatures))

letter_count = sum(1 for c in data.creatures if c.letter == 'а')
cr_count = sum(1 for c in data.creatures if c.cr == '5')
size_count = sum(1 for c in data.creatures if 'Огромный' in c.sizes)
combined = [c for c in data.creatures
            if c.letter == 'а' and c.cr == '0' and 'Средний' in c.sizes]
check('letter filter', letter_count > 0)
check('cr filter', cr_count > 0)
check('size filter', size_count > 0)
check('combined filters', len(combined) > 0)
multi = [c for c in data.creatures
         if c.letter in ('а', 'б')
         and c.cr in ('0', '1/8')
         and ('Средний' in c.sizes or 'Большой' in c.sizes)]
check('multi-value filters', len(multi) > 0)
type_count = sum(1 for c in data.creatures if 'Исчадие' in c.types)
check('type filter', type_count > 0)
typed = [c for c in data.creatures
         if 'Исчадие' in c.types and c.cr in ('0', '1', '5')]
check('type with other filters', len(typed) > 0)

alastra = [c for c in data.creatures if c.name == 'Аластра']
check('known creature found', bool(alastra))
if alastra:
    detail = bestiary_api.fetch_creature_details(alastra[0].link)
    check('creature details loaded', bool(detail[0] and detail[1]
                                          and detail[1].get('blocks')))

example = ('https://dnd.su/bestiary/?search=&kind=демон&type=31'
           '&danger=10%7C11%7C12%7C13%7C14%7C15%7C16%7C17%7C18')
target = bestiary_links.parse_bestiary_link(example, data)
check('external link parsed', target.filters.get('type') == ('Исчадие',)
      and '5' in target.filters.get('cr', ()))
check('external extra kept', target.unsupported.get('kind') == ['демон'])
source_ok, source_links, source_names = bestiary_api.fetch_filtered_links(
    bestiary_links.filtered_page_url(example))
check('external source applied', source_ok and bool(source_links))
matched = [c for c in data.creatures if c.link in source_links
           or bestiary_api.normalize_name(c.name) in source_names]
check('external results matched', len(matched) > 0)

# Кэш живёт только в памяти: после первого успеха повторный вызов
# не должен обращаться к сети.
def offline(*args, **kwargs):
    raise OSError('offline')

original_download = bestiary_api._download
try:
    bestiary_api._download = offline
    cached_ok, cached = bestiary_api.get_bestiary(force=False)
finally:
    bestiary_api._download = original_download
check('memory cache reused', bool(cached_ok and cached is data))
check('no persistent storage api',
      not hasattr(bestiary_api, 'save') and not hasattr(bestiary_api, 'Store'))

root_files = {name.lower() for name in os.listdir(PROJECT)}
check('no bestiary database file',
      not any('bestiary' in name and name.endswith(('.json', '.db', '.sqlite'))
              for name in root_files))

print('FAILURES', len(failures))
raise SystemExit(1 if failures else 0)
