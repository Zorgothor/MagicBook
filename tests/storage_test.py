import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
sys.path.insert(0, PROJECT)
sys.path.insert(0, os.path.join(PROJECT, 'common'))
sys.path.insert(0, os.path.join(PROJECT, 'sections', 'magic-book'))
sys.dont_write_bytecode = True

TEMP = tempfile.mkdtemp(prefix='mbtest_')
os.environ['APPDATA'] = TEMP

import characters
from characters import CharacterManager
from description import blocks_from_stored, blocks_to_text
from spells import Spell

failures = []


def check(label, condition):
    print(('PASS ' if condition else 'FAIL ') + label)
    if not condition:
        failures.append(label)


def esc(value):
    return str(value).encode('unicode_escape').decode()


def save_path():
    return os.path.join(TEMP, 'MagicBook', 'characters.json')


def read_save():
    with open(save_path(), encoding='utf-8') as handle:
        return json.load(handle)


BLOCKS = [
    {'type': 'head', 'runs': [{'text': '8 уровень, преобразование'}]},
    {'type': 'param', 'label': [{'text': 'Время накладывания:', 'bold': True}],
     'value': [{'text': '10 минут'}]},
    {'type': 'p', 'runs': [{'text': 'Вы получаете контроль над погодой.'}]},
    {'type': 'h', 'text': 'Осадки'},
    {'type': 'table', 'header': True,
     'rows': [['Сила', 'Состояние'], ['1', 'Чистое небо'], ['2', 'Дождь']]},
]

LINK = '/spells/22-control-weather/'
A = 'ТестХраненияА'
B = 'ТестХраненияБ'

# --- чистое сохранение ---
if os.path.exists(save_path()):
    os.remove(save_path())
manager = CharacterManager()
manager.create_character(A)
manager.create_character(B)
spell = Spell(8, 'Власть над погодой', 8, False, link=LINK)
manager.add_spell(A, spell)
manager.add_spell(B, spell)
manager.set_description(spell, BLOCKS)
manager.save()

check('save version 2', read_save().get('version') == 2)
raw = read_save()
check('description wrapped', isinstance(raw['descriptions'].get(LINK), dict)
      and 'blocks' in raw['descriptions'][LINK])
check('table saved', any(b['type'] == 'table' for b in raw['descriptions'][LINK]['blocks']))

loaded = CharacterManager()
check('description loaded for A', len(loaded.get_description(spell)) == len(BLOCKS))
check('description loaded for B', len(loaded.get_description(spell)) == len(BLOCKS))
check('table preserved', any(b['type'] == 'table' and b['rows'][1] == ['1', 'Чистое небо']
                             for b in loaded.get_description(spell)))
check('text preserved', 'контроль над погодой' in blocks_to_text(loaded.get_description(spell)))

# --- удаление у одного владельца: описание живо ---
loaded.delete_spell(A, spell)
loaded.save()
reloaded = CharacterManager()
check('shared description kept while B owns', bool(reloaded.get_description(spell)))
check('B still owns spell', any(s.name == 'Власть над погодой'
                                for s in reloaded.get_character(B).spells))

# --- удаление последнего владельца: описание удаляется ---
reloaded.delete_spell(B, spell)
reloaded.save()
after = read_save()
check('description pruned with last owner', LINK not in after['descriptions'])
check('no unowned descriptions', after['descriptions'] == {})

# --- миграция старого текстового кэша ---
legacy_text = ('3 уровень, воплощение\n'
               'Время накладывания: 1 действие\n'
               'Дистанция: 150 футов\n'
               'Компоненты: В, С, М\n'
               'Длительность: Мгновенная\n\n'
               'Яркий луч устремляется к цели.\n\n'
               'На больших уровнях. Урон растёт.')
legacy_link = '/spells/205-fireball/'
fireball = Spell(3, 'Огненный шар', 3, False, link=legacy_link)
doc = {
    'version': 2,
    'characters': [
        {'name': 'Старый', 'spells': [
            {'name': 'Огненный шар', 'level': 3, 'ritual': False, 'link': legacy_link,
             'curse': False}
        ]},
    ],
    'descriptions': {
        legacy_link: legacy_text,
        '/spells/999-ghost/': 'Призрачное описание без владельца',
    },
}
os.makedirs(os.path.dirname(save_path()), exist_ok=True)
with open(save_path(), 'w', encoding='utf-8') as handle:
    json.dump(doc, handle, ensure_ascii=False)

migrated = CharacterManager()
check('legacy char loaded', migrated.get_character('Старый') is not None)
legacy_blocks = migrated.get_description(fireball)
kinds = [b['type'] for b in legacy_blocks]
check('legacy migrated to blocks', bool(legacy_blocks))
check('legacy head', kinds and kinds[0] == 'head')
check('legacy params', kinds.count('param') == 4)
check('legacy paragraphs', kinds.count('p') == 2)
check('legacy content kept',
      'Яркий луч' in blocks_to_text(legacy_blocks))
check('unowned description dropped on load',
      '/spells/999-ghost/' not in migrated.descriptions)

migrated.save()
check('legacy cache rewritten as blocks',
      isinstance(read_save()['descriptions'][legacy_link], dict))
check('legacy still readable after save',
      'Яркий луч' in blocks_to_text(CharacterManager().get_description(fireball)))

# --- блоки не теряются при повторных сохранениях ---
repeat = CharacterManager()
repeat.set_description(fireball, [])
blocked = blocks_from_stored(read_save()['descriptions'][legacy_link])
check('stored value readable', len(blocked) == len(legacy_blocks))

# --- защита от повторного добавления ---
dup = CharacterManager()
dup.create_character('Дубли')
light = Spell(0, 'Свет', 0, False, link='/spells/307-light/')
dup.add_spell('Дубли', light)
dup.add_spell('Дубли', Spell(0, 'Свет', 0, False, link='/spells/307-light/'))
check('duplicate spell not added', len(dup.get_spells('Дубли')) == 1)
check('has_spell finds by link', dup.has_spell('Дубли', light))
check('has_spell finds by name', dup.has_spell(
    'Дубли', Spell(0, 'свет', 0, False, link='')))
check('has_spell ignores other spell', not dup.has_spell(
    'Дубли', Spell(1, 'Щит', 1, False, link='/spells/309-shield/')))
dup.save()

# Дубли из старых сохранений схлопываются при загрузке.
duplicate_doc = {
    'version': 2,
    'characters': [
        {'name': 'Старые дубли', 'spells': [
            {'name': 'Свет', 'level': 0, 'link': '/spells/307-light/'},
            {'name': 'Свет', 'level': 0, 'link': '/spells/307-light/'},
        ]},
    ],
    'descriptions': {},
}
os.makedirs(os.path.dirname(save_path()), exist_ok=True)
with open(save_path(), 'w', encoding='utf-8') as handle:
    json.dump(duplicate_doc, handle, ensure_ascii=False)
legacy_dups = CharacterManager()
check('legacy duplicates collapsed on load',
      len(legacy_dups.get_spells('Старые дубли')) == 1)

# --- резервная копия и восстановление ---
def backup_path():
    base, _ = os.path.splitext(save_path())
    return base + '.backup.json'


def reset_files():
    for path in (save_path(), backup_path(), save_path() + '.tmp',
                 backup_path() + '.tmp'):
        if os.path.exists(path):
            os.remove(path)


reset_files()
keeper = CharacterManager()
keeper.create_character('Резерв')
keeper.add_spell('Резерв', Spell(0, 'Свет', 0, False, link='/spells/307-light/'))
keeper.save()
check('first save writes main', os.path.exists(save_path()))
check('backup exists after writes', os.path.exists(backup_path()))

keeper.save()  # ещё одна запись: копия предыдущего валидного файла
check('backup created on second save', os.path.exists(backup_path()))
with open(backup_path(), encoding='utf-8') as handle:
    backup_raw = json.load(handle)
check('backup valid json', isinstance(backup_raw, dict))
check('backup keeps previous data',
      backup_raw['characters'][0]['name'] == 'Резерв')

# Повреждение основного файла: данные читаются из копии.
with open(save_path(), 'w', encoding='utf-8') as handle:
    handle.write('{ это не json')
restored = CharacterManager()
check('corrupted main restored from backup', restored.get_character('Резерв') is not None)
check('restored spell kept', any(s.name == 'Свет'
                                 for s in restored.get_character('Резерв').spells))

# Сохранение поверх повреждённого файла не должно затирать валидную копию.
restored.save()
with open(backup_path(), encoding='utf-8') as handle:
    backup_after = json.load(handle)
check('backup not overwritten by corrupted main',
      backup_after['characters'][0]['name'] == 'Резерв')
check('save rewritten as valid json', isinstance(read_save(), dict))
reload_after_restore = CharacterManager()
check('data survives reload', reload_after_restore.get_character('Резерв') is not None)

# Повреждены и основной файл, и копия: приложение не падает.
reset_files()
with open(save_path(), 'w', encoding='utf-8') as handle:
    handle.write('не json')
with open(backup_path(), 'w', encoding='utf-8') as handle:
    handle.write('тоже не json')
broken = CharacterManager()
broken.save()
check('broken files do not crash', isinstance(read_save(), dict))

print('TEMP', esc(TEMP))
print('FAILURES', len(failures))
sys.exit(1 if failures else 0)
