import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
sys.path.insert(0, PROJECT)
sys.path.insert(0, os.path.join(PROJECT, 'common'))
sys.path.insert(0, os.path.join(PROJECT, 'sections', 'magic-book'))
sys.dont_write_bytecode = True

from description import stored_value
from dnd_api import fetch_creature, fetch_spells, fetch_spell_description

ok, spells = fetch_spells()
print('FETCH', ok, len(spells))
byname = {s.name: s for s in spells}


def spell_json(spell):
    return {
        'id': spell.spell_id,
        'name': spell.name,
        'level': spell.level,
        'is_curse': spell.is_curse,
        'link': spell.link,
    }


wanted = ['Огненный шар', 'Свет', 'Щит', 'Ускорение']
picked = []
for name in wanted:
    spell = byname.get(name)
    if spell is None:
        print('MISSING', name.encode('unicode_escape').decode())
        continue
    picked.append(spell)
    print('PICK', name.encode('unicode_escape').decode(), spell.level,
          spell.is_curse, spell.link)

fireball = byname.get('Огненный шар')
weather = byname.get('Власть над погодой')
summon = byname.get('Призыв низших демонов')
garvan = [s for s in (fireball, weather, summon) if s is not None]

descriptions = {}
for name in ['Огненный шар', 'Свет', 'Власть над погодой', 'Призыв низших демонов']:
    spell = byname.get(name)
    if spell is None:
        continue
    good, blocks = fetch_spell_description(spell.link)
    print('DESC', name.encode('unicode_escape').decode(), good, len(blocks))
    if good and blocks:
        descriptions[spell.link] = stored_value(blocks)

creatures = {}
for path in ('/bestiary/70-manes/', '/bestiary/66-dretch/'):
    good, creature = fetch_creature(path)
    print('CREATURE', path, good)
    if good and creature:
        creatures[path] = {
            'name': creature['name'],
            'link': path,
            'blocks': stored_value(creature['blocks']),
        }

data = {
    'version': 2,
    'characters': [
        {
            'name': 'Ария',
            'spells': [spell_json(spell) for spell in picked],
        },
        {
            'name': 'Гарван',
            'spells': [spell_json(spell) for spell in garvan],
        },
    ],
    'descriptions': descriptions,
    'creatures': creatures,
}

out_dir = os.environ.get('MAGICBOOK_SEED_DIR',
                         os.path.join(tempfile.gettempdir(), 'magicbook_seed'))
os.makedirs(out_dir, exist_ok=True)
out = os.path.join(out_dir, 'characters.json')
with open(out, 'w', encoding='utf-8') as f:
    json.dump(data, f, ensure_ascii=False, indent=2)
print('SEED_SAVED', out, os.path.getsize(out))
print('GARVAN_SPELLS', len(garvan))
print('DESC_KEYS', len(descriptions))
