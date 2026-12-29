"""UI-проверка магических предметов и зарядов на Android-эмуляторе.

Требует запущенный эмулятор/устройство с установленным MagicBook.apk.
Проверяет персональный список, счётчик зарядов, модалку зарядов с ручным
максимумом, ручное включение/отключение зарядов в карточке и отсутствие
счётчиков в общем каталоге.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
PACKAGE = 'com.magicbook.app'
DEV = os.environ.get('MAGICBOOK_DEVICE', 'emulator-5554')
TEMP = tempfile.gettempdir()
XML = os.path.join(TEMP, 'magicbook_android_ui.xml')
SEED = os.path.join(TEMP, 'magicbook_android_magic_seed.json')

for folder in (PROJECT,
               os.path.join(PROJECT, 'common'),
               os.path.join(PROJECT, 'sections', 'magic-book'),
               os.path.join(PROJECT, 'sections', 'bestiary'),
               os.path.join(PROJECT, 'sections', 'magic-items'),
               os.path.join(PROJECT, 'sections', 'dm-tools')):
    if folder not in sys.path:
        sys.path.insert(0, folder)


def find_adb():
    configured = os.environ.get('MAGICBOOK_ADB')
    if configured:
        return configured
    found = shutil.which('adb')
    if found:
        return found
    default = os.path.join(TEMP, 'opencode', 'android-sdk',
                           'platform-tools', 'adb.exe')
    return default if os.path.exists(default) else 'adb'


ADB = find_adb()
failures = []


def adb(*args, timeout=60):
    return subprocess.run([ADB, '-s', DEV] + list(args),
                          capture_output=True, timeout=timeout)


def shell(*args, timeout=60):
    return adb('shell', *args, timeout=timeout).stdout.decode(
        'utf-8', errors='replace')


def dump_nodes():
    shell('uiautomator', 'dump', '/sdcard/ui.xml')
    adb('pull', '/sdcard/ui.xml', XML)
    try:
        tree = ET.parse(XML)
    except Exception:
        return []
    nodes = []
    for node in tree.iter('node'):
        text = node.attrib.get('text', '').strip()
        desc = node.attrib.get('content-desc', '').strip()
        bounds = node.attrib.get('bounds', '')
        match = re.match(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]', bounds)
        if (not text and not desc) or not match:
            continue
        x1, y1, x2, y2 = map(int, match.groups())
        nodes.append({
            'text': text, 'desc': desc,
            'cls': node.attrib.get('class', ''),
            'x': (x1 + x2) // 2, 'y': (y1 + y2) // 2,
        })
    return nodes


def matches(node, text, desc, contains):
    if text is not None:
        if not ((text in node['text']) if contains
                else (node['text'] == text)):
            return False
    if desc is not None:
        if not ((desc in node['desc']) if contains
                else (node['desc'] == desc)):
            return False
    return True


def find(text=None, desc=None, contains=False, min_y=0):
    for node in dump_nodes():
        if node['y'] >= min_y and matches(node, text, desc, contains):
            return node
    return None


def check(label, condition):
    print(('PASS ' if condition else 'FAIL ') + label)
    if not condition:
        failures.append(label)


def tap(node):
    if node is None:
        return False
    shell('input', 'tap', str(node['x']), str(node['y']))
    time.sleep(0.7)
    return True


def edit_texts():
    return sorted([n for n in dump_nodes()
                   if n['cls'] == 'android.widget.EditText'],
                  key=lambda n: n['y'])


def clear_and_type(node, count, value):
    tap(node)
    shell('input', 'keyevent', '123')
    for _ in range(count):
        shell('input', 'keyevent', '67')
    if value:
        shell('input', 'text', str(value))
    time.sleep(0.6)


def prepare_seed():
    os.environ['APPDATA'] = tempfile.mkdtemp(prefix='mb_android_seed_')
    import description
    from characters import CharacterManager
    manager = CharacterManager()
    manager.create_character('Ария')
    charged = description.blocks_from_html(
        '<div itemprop="description"><p>У этого предмета 7 зарядов. '
        'Вы можете потратить 1 заряд, чтобы выстрелить.</p></div>')
    plain = description.blocks_from_html(
        '<div itemprop="description"><p>Простое кольцо без зарядов.</p>'
        '</div>')
    manager.add_character_item(
        'Ария', '999920', name='Волшебная палочка',
        link='/items/999920-wand/', types=('Палочка',),
        rarities=('Необычный',), attunements=('Требуется настройка',),
        blocks=charged)
    manager.add_character_item(
        'Ария', '999921', name='Обычное кольцо',
        link='/items/999921-ring/', types=('Кольцо',),
        rarities=('Обычный',), attunements=('Не требуется настройка',),
        blocks=plain)
    with open(manager.path, encoding='utf-8') as handle:
        data = json.load(handle)
    for character in data.get('characters', []):
        for item in character.get('items', []):
            for key in list(item):
                if key.startswith('charges_'):
                    del item[key]
    for record in data.get('magic_items', {}).values():
        record.pop('charges_detected', None)
        record.pop('charges_max', None)
    with open(SEED, 'w', encoding='utf-8') as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2)


def read_store():
    result = adb('exec-out', 'run-as', PACKAGE,
                 'cat', 'files/characters.json')
    return json.loads(result.stdout.decode('utf-8', errors='replace'))


prepare_seed()
shell('am', 'force-stop', PACKAGE)
shell('pm', 'clear', PACKAGE)
adb('push', SEED, '/data/local/tmp/magic_seed.json')
shell("run-as {0} sh -c 'mkdir -p files && cat "
      "/data/local/tmp/magic_seed.json > files/characters.json'".format(
          PACKAGE))
shell('am', 'start', '-n', PACKAGE + '/.MainActivity')
time.sleep(2.5)

tap(find(text='Ария'))
time.sleep(0.8)
check('character screen opened', find(text='заклинания персонажа') is not None)
tap(find(desc='Магические предметы', min_y=900))
time.sleep(0.8)
nodes = dump_nodes()
check('personal items screen has search and filters',
      any(n['text'] == 'Поиск по названию' for n in nodes)
      and any(n['text'] == 'Фильтры' for n in nodes)
      and any(n['text'] == 'ТИП' for n in nodes)
      and any(n['text'] == 'РЕДКОСТЬ' for n in nodes)
      and any(n['text'] == 'НАСТРОЙКА' for n in nodes))
check('charged item detected on Android and counter shown',
      any(n['text'] == 'Волшебная палочка' for n in nodes)
      and any(n['text'] == '0/7' and n['desc'] == 'Заряды'
              for n in nodes))
check('plain item has no charge counter initially',
      any(n['text'] == 'Обычное кольцо' for n in nodes)
      and len([n for n in nodes if n['desc'] == 'Заряды']) == 1)

tap(find(desc='Заряды'))
time.sleep(0.7)
nodes = dump_nodes()
edits = edit_texts()
check('charge modal shows maximum and fields',
      any(n['text'] == 'Заряды предмета' for n in nodes)
      and any(n['text'] == 'Максимум зарядов: 7' for n in nodes)
      and len(edits) == 2 and edits[0]['text'] == '7'
      and edits[1]['text'] == '0')
tap(find(text='+'))
tap(find(text='+'))
edits = edit_texts()
check('Android plus button increments charges',
      len(edits) == 2 and edits[1]['text'] == '2')
edits = edit_texts()
clear_and_type(edits[0], 2, '5')
check('Android max field updates maximum info',
      find(text='Максимум зарядов: 5') is not None)
for _ in range(5):
    tap(find(text='+'))
edits = edit_texts()
check('Android plus does not exceed edited maximum',
      len(edits) == 2 and edits[1]['text'] == '5')
tap(find(text='Закрыть'))
time.sleep(1.0)
check('Android counter updated to 5/5 after closing',
      find(text='5/5', desc='Заряды') is not None)

tap(find(desc='Заряды'))
time.sleep(0.7)
edits = edit_texts()
clear_and_type(edits[0], 2, '3')
edits = edit_texts()
check('Android lowering max clamps current value',
      len(edits) == 2 and edits[0]['text'] == '3'
      and edits[1]['text'] == '3')
tap(find(text='Закрыть'))
time.sleep(1.0)
check('Android clamped max and current saved',
      find(text='3/3', desc='Заряды') is not None)

tap(find(desc='Заряды'))
time.sleep(0.7)
edits = edit_texts()
clear_and_type(edits[0], 2, '')
check('Android clearing max shows unknown maximum',
      find(text='Максимум зарядов не указан') is not None)
tap(find(text='Закрыть'))
time.sleep(1.0)
check('Android unknown max displays current only',
      find(text='3', desc='Заряды') is not None
      and find(text='3/3', desc='Заряды') is None)
store = read_store()
wand = next(i for i in store['characters'][0]['items']
            if str(i['item_id']) == '999920')
check('Android store persisted manual max override',
      wand.get('charges_max') == 0
      and wand.get('charges_max_manual') is True
      and wand.get('charges_current') == 3)

tap(find(text='Обычное кольцо'))
time.sleep(1.5)
check('Android personal item sheet opened',
      find(text='Обычное кольцо') is not None
      and find(text='Добавить заряды') is not None)
tap(find(text='Добавить заряды'))
time.sleep(0.6)
check('Android sheet button toggles to remove charges',
      find(text='Удалить заряды') is not None)
tap(find(desc='Закрыть'))
time.sleep(1.0)
nodes = dump_nodes()
check('Android manual enable shows zero counter in list',
      len([n for n in nodes if n['desc'] == 'Заряды']) == 2
      and any(n['text'] == '0' and n['desc'] == 'Заряды'
              for n in nodes))
store = read_store()
ring = next(i for i in store['characters'][0]['items']
            if str(i['item_id']) == '999921')
check('Android store enabled charges manually for ring',
      ring.get('charges_enabled') is True
      and ring.get('charges_manual') is True
      and ring.get('charges_current') == 0
      and ring.get('charges_max') == 0)

tap(find(text='Обычное кольцо'))
time.sleep(1.5)
check('Android sheet shows remove charges for enabled ring',
      find(text='Удалить заряды') is not None)
tap(find(text='Удалить заряды'))
time.sleep(0.6)
check('Android sheet button toggles back to add charges',
      find(text='Добавить заряды') is not None)
tap(find(desc='Закрыть'))
time.sleep(1.0)
nodes = dump_nodes()
check('Android manual disable hides counter in list',
      len([n for n in nodes if n['desc'] == 'Заряды']) == 1)
store = read_store()
ring = next(i for i in store['characters'][0]['items']
            if str(i['item_id']) == '999921')
check('Android store disabled charges manually for ring',
      ring.get('charges_enabled') is False
      and ring.get('charges_manual') is True)

tap(find(text='Магические предметы', min_y=400))
time.sleep(4.0)
nodes = dump_nodes()
check('Android general catalog has no charge counters',
      len([n for n in nodes if n['desc'] == 'Заряды']) == 0)

print('FAILURES', len(failures))
sys.exit(1 if failures else 0)
