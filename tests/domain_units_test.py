"""Модульные тесты бизнес-логики (без сети и без интерфейса).

Покрывают доменные функции, которые раньше не проверялись напрямую:
фильтрация заклинаний, разбор ссылок/CR бестиария, границы костей,
краевые случаи хранилища, проверки ссылок и обновлений.
"""

import os
import sys
import tempfile
from types import SimpleNamespace

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
for folder in (os.path.join(PROJECT, 'common'),
               os.path.join(PROJECT, 'sections', 'magic-book'),
               os.path.join(PROJECT, 'sections', 'bestiary'),
               os.path.join(PROJECT, 'sections', 'dm-tools')):
    if folder not in sys.path:
        sys.path.insert(0, folder)
sys.dont_write_bytecode = True
os.environ['APPDATA'] = tempfile.mkdtemp(prefix='mbunits_')

import bestiary_api
import bestiary_links
import description
import links
import theme
import updates
from characters import CharacterManager
from spells import (ALL_FILTER, CURSE_FILTER, Spell, all_sections,
                    filter_spells, get_section_sort_key, level_sections,
                    search_spells, sorted_sections)
from characters import same_spell

failures = []


def check(label, condition):
    print(('PASS ' if condition else 'FAIL ') + label)
    if not condition:
        failures.append(label)


# ---------- spells: модель и фильтрация ----------

normal = Spell(8, 'Власть над погодой', 8, False, link='/spells/1-weather/')
curse = Spell(0, 'Свет', 0, True)
check('spell section by level', normal.section == '8 уровень')
check('spell section for cantrip', curse.section == CURSE_FILTER == 'Заговоры')
check('spell display text level',
      normal.display_text == 'Власть над погодой · 8 уровень')
check('spell display text cantrip',
      curse.display_text == 'Свет · заговор')
check('level sections 1..9',
      level_sections() == ['%d уровень' % i for i in range(1, 10)])
check('all sections order',
      all_sections() == [CURSE_FILTER] + level_sections())
check('section sort key cantrip', get_section_sort_key('Заговоры') == (0, 0))
check('section sort key level', get_section_sort_key('3 уровень') == (1, 3))
check('sorted sections deduplicates and orders',
      sorted_sections(['3 уровень', 'Заговоры', '1 уровень', '3 уровень'])
      == ['Заговоры', '1 уровень', '3 уровень'])

catalog = [
    Spell(1, 'Огненный шар', 3),
    Spell(2, 'Свет', 0, True),
    Spell(3, 'Тёмный луч', 1),
    Spell(4, 'Щит', 1),
]
check('empty filter returns all',
      [s.name for s in filter_spells(catalog, set())]
      == ['Огненный шар', 'Свет', 'Тёмный луч', 'Щит'])
check('filter by cantrip section',
      [s.name for s in filter_spells(catalog, {'Заговоры'})] == ['Свет'])
check('filter by level section',
      [s.name for s in filter_spells(catalog, {'1 уровень'})]
      == ['Тёмный луч', 'Щит'])
check('filter by several sections',
      sorted(s.name for s in filter_spells(
          catalog, {'Заговоры', '3 уровень'}))
      == ['Огненный шар', 'Свет'])
check('search ignores yo letter',
      [s.name for s in search_spells(catalog, 'темный')] == ['Тёмный луч'])
check('all filter constant', ALL_FILTER == 'Все')

# ---------- bestiary_api: нормализация и сортировка CR ----------

check('normalize strips case and yo',
      bestiary_api.normalize_name('  Ёжик!') == 'ежик!')
check('normalize strips leading punctuation',
      bestiary_api.normalize_name('— Древний Дракон') == 'древний дракон')
check('normalize keeps leading digits',
      bestiary_api.normalize_name('123-Гоблин') == '123-гоблин')
check('normalize empty', bestiary_api.normalize_name(None) == '')

check('cr sort empty', bestiary_api.cr_sort_key('') == (1, 998.0, ''))
check('cr sort question', bestiary_api.cr_sort_key('?') == (2, 999.0, '?'))
check('cr sort dash', bestiary_api.cr_sort_key('—') == (2, 999.0, '—'))
check('cr sort hyphen', bestiary_api.cr_sort_key('-') == (2, 999.0, '-'))
check('cr sort invalid', bestiary_api.cr_sort_key('abc') == (1, 997.0, 'abc'))
check('cr sort fraction', bestiary_api.cr_sort_key('1/8') == (0, 0.125, '1/8'))
check('cr sort integer', bestiary_api.cr_sort_key('30') == (0, 30.0, '30'))
check('cr sort division by zero guarded',
      bestiary_api.cr_sort_key('1/0') == (1, 997.0, '1/0'))

check('matches_name empty name',
      not bestiary_api.matches_name('', 'x'))
check('matches_name empty query',
      bestiary_api.matches_name('abc', ''))

# ---------- bestiary_links: офлайн-разбор ----------

snapshot = SimpleNamespace(
    cr_by_code={'18': '5'},
    type_by_code={'31': 'Исчадие'},
    size_by_code={'2': 'Средний'},
)
parsed = bestiary_links.parse_bestiary_link(
    'https://dnd.su/bestiary/?type=31&danger=18&size=2&letter=А'
    '&kind=демон&page=2', snapshot)
check('link filters mapped',
      parsed.filters == {'letter': ('а',), 'cr': ('5',),
                         'size': ('Средний',), 'type': ('Исчадие',)})
check('link unsupported kept',
      parsed.unsupported == {'kind': ['демон'], 'page': ['2']})
check('link has extra flag', parsed.has_extra)
described = bestiary_links.describe_unsupported(parsed.unsupported)
check('unsupported described',
      'kind=демон' in described and 'page=2' in described)

creature_link = bestiary_links.parse_bestiary_link(
    'https://dnd.su/bestiary/70-manes/', snapshot)
check('creature link parsed',
      creature_link.creature == '/bestiary/70-manes/'
      and not creature_link.filters and not creature_link.has_extra)
foreign = bestiary_links.parse_bestiary_link(
    'https://dnd.su/spells/?type=31', snapshot)
check('non-bestiary link ignored',
      not foreign.creature and not foreign.filters and not foreign.has_extra)
unknown = bestiary_links.parse_bestiary_link(
    'https://dnd.su/bestiary/?danger=999', snapshot)
check('unknown danger code unsupported',
      unknown.unsupported.get('danger') == ['999'])

check('filtered page url keeps query',
      bestiary_links.filtered_page_url(
          'https://dnd.su/bestiary/?kind=демон&type=31')
      .startswith('https://dnd.su/bestiary/?')
      and 'type=31' in bestiary_links.filtered_page_url(
          'https://dnd.su/bestiary/?kind=демон&type=31'))
check('filtered page url without query',
      bestiary_links.filtered_page_url('https://dnd.su/bestiary/')
      == 'https://dnd.su/bestiary/')
check('normalize creature path homebrew',
      bestiary_links.normalize_creature_path(
          'https://5e14.dnd.su/homebrew/bestiary/8401-reaper_spirit/')
      == '/homebrew/bestiary/8401-reaper_spirit/')
check('normalize creature path foreign host',
      bestiary_links.normalize_creature_path(
          'https://example.com/bestiary/70-manes/') == '')
check('normalize creature path adds slash',
      bestiary_links.normalize_creature_path('/bestiary/70-manes')
      == '/bestiary/70-manes/')

# ---------- links: проверка ссылок на фильтр Бестиария ----------

for href, expected in (
        ('/bestiary/?search=x', True),
        ('https://dnd.su/bestiary/?type=1', True),
        ('https://www.dnd.su/bestiary?a=1', True),
        ('https://5e14.dnd.su/bestiary/?a=1', False),
        ('/bestiary/', False),
        ('/spells/?a=1', False),
        ('https://example.com/bestiary/?a=1', False),
):
    check('is_bestiary_filter_href(%r)' % href,
          links.is_bestiary_filter_href(href) is expected)

# ---------- description: границы костей и утилиты ----------

check('dice max sides accepted',
      description.parse_dice('1к1000')['sides'] == 1000)
check('dice sides above limit rejected',
      description.parse_dice('1к1001') is None)
check('dice max multiplier accepted',
      description.parse_dice('2к6×10000')['multiplier'] == 10000)
check('dice multiplier above limit rejected',
      description.parse_dice('2к6×10001') is None)
check('dice asterisk multiplier accepted',
      description.parse_dice('2к10*500')['multiplier'] == 500
      and description.parse_dice('1к6 × 50')['multiplier'] == 50)

split = description.split_dice_runs([{'text': 'Урон 2к6+3 и всё'}])
dice_parts = [run for run in split if run.get('dice')]
check('split finds dice with bonus',
      len(dice_parts) == 1
      and dice_parts[0]['dice'] == {'count': 2, 'sides': 6,
                                    'bonus': 3, 'multiplier': 1})
check('split keeps spell links unsplit',
      not any(run.get('dice') for run in description.split_dice_runs(
          [{'text': '1к6', 'spell': '/spells/1-x/'}])))

check('hit points english label',
      description.creature_hit_points([
          {'type': 'param', 'label': [{'text': 'Hit Points'}],
           'value': [{'text': '45 (6d10+12)'}]}]) == 45)
check('hit points short label',
      description.creature_hit_points([
          {'type': 'param', 'label': [{'text': 'HP'}],
           'value': [{'text': '12'}]}]) == 12)
check('hit points absent',
      description.creature_hit_points([
          {'type': 'param', 'label': [{'text': 'Класс Доспеха'}],
           'value': [{'text': '15'}]}]) is None)

check('plain blocks empty', description.plain_blocks('   ') == [])
check('plain blocks trims',
      description.plain_blocks('  текст  ')
      == [{'type': 'p', 'runs': [{'text': 'текст'}]}])
check('runs text joins', description.runs_text(
    [{'text': 'a'}, {'text': 'b'}]) == 'ab')
check('runs text handles non-list', description.runs_text(None) == '')
check('spell path rejects filter',
      description.spell_path('/spells/?a=1') == '')

sanitized = description.sanitize_blocks([{
    'type': 'p',
    'runs': [
        {'text': 'плохо', 'creature': 'https://evil.com/bestiary/1-x/',
         'spell': 'https://evil.com/spells/1-x/',
         'bestiary': 'https://evil.com/bestiary/?a=1'},
        {'text': 'ок', 'creature': 'https://dnd.su/bestiary/70-manes/',
         'spell': 'https://dnd.su/spells/353-darkness/',
         'bestiary': 'https://dnd.su/bestiary/?type=1'},
    ],
}])
runs = sanitized[0]['runs']
check('sanitize drops foreign links',
      runs[0] == {'text': 'плохо'})
check('sanitize normalizes valid links',
      runs[1].get('creature') == '/bestiary/70-manes/'
      and runs[1].get('spell') == '/spells/353-darkness/'
      and runs[1].get('bestiary') == 'https://dnd.su/bestiary/?type=1')

# ---------- characters: краевые случаи хранилища ----------

check('same_spell by link',
      same_spell(Spell(1, 'Свет', 0, link='/spells/1/'),
                 Spell(2, 'Иное', 1, link='/spells/1/')))
check('same_spell by name case-insensitive',
      same_spell(Spell(1, 'Свет', 0), Spell(2, 'свет', 1)))
check('same_spell different', not same_spell(
    Spell(1, 'Свет', 0), Spell(2, 'Щит', 1)))
check('same_spell empty names not equal',
      not same_spell(Spell(1, '', 0), Spell(2, '', 0)))

manager = CharacterManager()
first = manager.create_character('А')
second = manager.create_character('А')
check('create_character is idempotent', first is second
      and manager.list_characters() == ['А'])
manager.add_spell('Новый', Spell(1, 'Свет', 0, link='/spells/1/'))
check('add_spell creates missing character',
      manager.get_character('Новый') is not None
      and len(manager.get_spells('Новый')) == 1)
check('delete missing character returns false',
      manager.delete_character('НетТакого') is False)
check('rename character empty rejected',
      manager.rename_character('А', '   ') is False)
check('rename character same name is ok',
      manager.rename_character('А', 'А') is True)
check('rename character duplicate rejected',
      manager.rename_character('А', 'Новый') is False)

scene = manager.create_scene('Сцена')
check('add scene creature invalid scene',
      manager.add_scene_creature('missing', '/bestiary/1-x/', 'X') is None)
check('add scene creature empty link',
      manager.add_scene_creature(scene['id'], '', 'X') is None)
check('initiative by missing id returns none',
      manager.set_scene_creature_initiative_by_id(
          scene['id'], 'missing-id', 5) is None)
check('delete missing scene returns false',
      manager.delete_scene('missing') is False)
check('delete creature out of range returns none',
      manager.delete_scene_creature(scene['id'], 99) is None)

# ---------- updates: краевые случаи ----------

check('parse_version rejects four parts',
      updates.parse_version('1.2.3.4') is None)
check('parse_version rejects empty', updates.parse_version('') is None)
check('parse_version accepts capital V',
      updates.parse_version('V2.0') == (2, 0, 0))
check('double digit comparison',
      updates.is_newer('3.4.9', '3.4.10')
      and not updates.is_newer('3.4.10', '3.4.9'))
check('parse_release ignores non-dict',
      updates.parse_release('not a dict') is None)
check('parse_release rejects foreign html_url',
      updates.parse_release({
          'tag_name': 'v1.0.0',
          'html_url': 'https://evil.com/release',
          'assets': [],
      }) is None)

release = updates.Release(
    version=(1, 0, 0), tag='v1.0.0', name='n', body='',
    html_url='https://github.com/Zorgothor/MagicBook/releases/tag/v1.0.0',
    assets=[
        updates.Asset('other.exe', 'https://example.com/other.exe'),
        updates.Asset('MagicBook.apk', 'https://example.com/app.apk'),
    ],
)
check('windows fallback to any exe',
      updates.pick_asset(release, 'windows').name == 'other.exe')
check('android picks apk',
      updates.pick_asset(release, 'android').name == 'MagicBook.apk')
check('unknown platform has no asset',
      updates.pick_asset(release, 'linux') is None)

# ---------- tokens: смешивание цветов ----------

check('lighten to white', theme.lighten('#000000', 1.0) == '#ffffff')
check('darken to black', theme.darken('#ffffff', 1.0) == '#000000')
check('zero amount keeps color', theme.lighten('#808080', 0.0) == '#808080')

print('FAILURES', len(failures))
sys.exit(1 if failures else 0)
