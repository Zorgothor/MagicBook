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
TEMP_ROOT = tempfile.gettempdir()
PACKAGE = 'com.magicbook.app'

APK = os.environ.get('MAGICBOOK_APK', os.path.join(PROJECT, 'MagicBook.apk'))
SHOTS = os.environ.get('MAGICBOOK_SHOTS',
                       os.path.join(TEMP_ROOT, 'magicbook_shots', 'android'))
XML = os.path.join(SHOTS, 'ui.xml')
SEED = os.environ.get('MAGICBOOK_SEED',
                      os.path.join(TEMP_ROOT, 'magicbook_seed', 'characters.json'))


def find_adb():
    """adb: переменная окружения, PATH, затем Android SDK во временной папке."""
    configured = os.environ.get('MAGICBOOK_ADB')
    if configured:
        return configured
    found = shutil.which('adb')
    if found:
        return found
    default = os.path.join(TEMP_ROOT, 'opencode', 'android-sdk',
                           'platform-tools', 'adb.exe')
    return default if os.path.exists(default) else 'adb'


ADB = find_adb()

os.makedirs(SHOTS, exist_ok=True)
if not os.path.exists(APK):
    print('APK_NOT_FOUND', APK)
    raise SystemExit(1)
failures = []


def esc(value):
    out = []
    for c in str(value):
        if ord(c) < 128:
            out.append(c)
        else:
            out.append('\\u%04x' % ord(c))
    return ''.join(out)


def adb(*args, timeout=90, binary=False):
    result = subprocess.run([ADB] + list(args), capture_output=True, timeout=timeout)
    if binary:
        return result.stdout
    return result


def shell(*args, timeout=90):
    return adb('shell', *args, timeout=timeout)


def check(label, condition):
    print(('PASS ' if condition else 'FAIL ') + label)
    if not condition:
        failures.append(label)


def screen(name):
    data = adb('exec-out', 'screencap', '-p', timeout=90, binary=True)
    path = os.path.join(SHOTS, name + '.png')
    with open(path, 'wb') as f:
        f.write(data)
    print('SHOT', name, len(data))
    return path


def dump_nodes():
    shell('uiautomator', 'dump', '/sdcard/ui.xml', timeout=60)
    adb('pull', '/sdcard/ui.xml', XML, timeout=60)
    try:
        tree = ET.parse(XML)
    except Exception as exception:
        print('DUMP_ERROR', exception)
        return []
    nodes = []
    for node in tree.iter('node'):
        text = node.attrib.get('text', '').strip()
        desc = node.attrib.get('content-desc', '').strip()
        if not text and not desc:
            continue
        bounds = node.attrib.get('bounds', '')
        match = re.match(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]', bounds)
        if match:
            x1, y1, x2, y2 = map(int, match.groups())
            nodes.append({'text': text, 'desc': desc,
                          'x': (x1 + x2) // 2, 'y': (y1 + y2) // 2,
                          'x1': x1, 'y1': y1, 'x2': x2, 'y2': y2})
    return nodes


def find(text, exact=True, min_y=0):
    nodes = dump_nodes()
    matches = [n for n in nodes
               if (n['text'] == text if exact else text in n['text']) and n['y'] >= min_y]
    if not matches:
        print('NOT_FOUND', esc(text))
        print('VISIBLE', [esc(n['text']) for n in nodes[:40]])
        return None
    matches.sort(key=lambda n: n['y'])
    node = matches[0]
    print('FOUND', esc(text), 'at', node['x'], node['y'])
    return node


def tap_text(text, exact=True, min_y=0):
    node = find(text, exact=exact, min_y=min_y)
    if node is None:
        return False
    shell('input', 'tap', str(node['x']), str(node['y']))
    time.sleep(0.8)
    return True


def tap_xy(x, y):
    shell('input', 'tap', str(x), str(y))
    time.sleep(0.8)


def swipe(x1, y1, x2, y2, duration=400):
    shell('input', 'swipe', str(x1), str(y1), str(x2), str(y2), str(duration))
    time.sleep(0.8)


def read_store():
    result = shell('run-as', PACKAGE, 'cat', 'files/characters.json', timeout=60)
    text = result.stdout.decode('utf-8', errors='replace')
    try:
        return json.loads(text)
    except Exception:
        print('STORE_RAW', esc(text[:500]))
        return None


def start_app():
    shell('am', 'force-stop', PACKAGE)
    shell('am', 'start', '-n', PACKAGE + '/.MainActivity')


print('WAIT_BOOT')
started = time.time()
booted = False
while time.time() - started < 600:
    result = shell('getprop', 'sys.boot_completed', timeout=20)
    if b'1' in result.stdout:
        booted = True
        break
    time.sleep(3)
check('emulator booted', booted)
if not booted:
    raise SystemExit(1)

shell('input', 'keyevent', '224')
shell('wm', 'dismiss-keyguard')
shell('settings', 'put', 'system', 'screen_off_timeout', '1800000')
time.sleep(1)

print('INSTALL')
install = adb('install', '-r', APK, timeout=300)
install_out = (install.stdout + install.stderr).decode('ascii', 'ignore')
print(install_out.strip())
check('apk installed', 'Success' in install_out)

start_app()
time.sleep(4)
shell('am', 'force-stop', PACKAGE)
time.sleep(1)

if not os.path.exists(SEED) or os.path.getsize(SEED) < 1000:
    print('MAKE_SEED')
    seed_script = os.path.join(HERE, 'make_seed.py')
    made = subprocess.run([sys.executable, seed_script],
                          capture_output=True, text=True)
    print(made.stdout[-1500:].encode('ascii', 'ignore').decode())
    if not os.path.exists(SEED):
        print('SEED_NOT_FOUND', SEED)
        raise SystemExit(1)

seed_data = open(SEED, 'rb').read()
result = subprocess.run(
    [ADB, 'shell', "run-as %s sh -c 'cat > files/characters.json'" % PACKAGE],
    input=seed_data, capture_output=True, timeout=90,
)
print('SEED_RC', result.returncode, result.stderr.decode('ascii', 'ignore')[:200])
store = read_store()
check('seed written', store is not None and len(store.get('characters', [])) == 2)
seed_fireball = (store or {}).get('descriptions', {}).get('/spells/205-fireball/')
check('seed description is structured', isinstance(seed_fireball, dict)
      and 'blocks' in seed_fireball and len(seed_fireball['blocks']) > 0)
seed_weather = (store or {}).get('descriptions', {}).get('/spells/22-control-weather/')
check('seed weather has tables',
      isinstance(seed_weather, dict)
      and any(block.get('type') == 'table' for block in seed_weather.get('blocks', [])))
seed_creatures = (store or {}).get('creatures', {})
check('seed has summoned creatures',
      '/bestiary/70-manes/' in seed_creatures
      and '/bestiary/66-dretch/' in seed_creatures)
check('seed creature has stats',
      isinstance(seed_creatures.get('/bestiary/70-manes/'), dict)
      and any(block.get('type') == 'table'
              for block in seed_creatures['/bestiary/70-manes/'].get('blocks', {}).get('blocks', [])))

# Отдельный запуск сразу на шторке существа (тестовый extra).
shell('am', 'force-stop', PACKAGE)
shell('am', 'start', '-n', PACKAGE + '/.MainActivity',
      '--es', 'creature', '/bestiary/70-manes/')
time.sleep(8)
screen('00_creature_sheet')
nodes = dump_nodes()
check('creature sheet opens', any('Мэйн' in n['text'] for n in nodes))
check('creature sheet has stats',
      any('Класс Доспеха' in n['text'] for n in nodes))
check('creature sheet has actions',
      any(n['text'] == 'Действия' for n in nodes)
      or any('Когти.' in n['text'] for n in nodes))
check('creature sheet has close button', any(
    n['text'] == '×' or n.get('desc') == 'Закрыть' for n in nodes))
shell('input', 'keyevent', '4')
time.sleep(1.2)
nodes = dump_nodes()
check('back closes creature sheet',
      not any('Класс Доспеха' in n['text'] for n in nodes))
shell('am', 'force-stop', PACKAGE)
time.sleep(1)

start_app()
time.sleep(10)
check('app running', b'' != shell('pidof', PACKAGE).stdout.strip())

screen('01_main')
nodes = dump_nodes()
print('MAIN_TEXTS', [esc(n['text']) for n in nodes][:25])
check('main has shelf', any('ПОЛКА ГЕРОЕВ' in n['text'] for n in nodes))
check('main has characters', any(n['text'] == 'Ария' for n in nodes)
      and any(n['text'] == 'Гарван' for n in nodes))

tap_text('Ария', exact=True)
time.sleep(1)
screen('02_character')
nodes = dump_nodes()
print('CHAR_TEXTS', [esc(n['text']) for n in nodes][:30])
check('character screen opens', any('заклинания персонажа' in n['text'] for n in nodes))
check('spell rows visible', any('Огненный шар · 3 уровень' in n['text'] for n in nodes))
check('filters visible', any(n['text'] == 'Все' for n in nodes)
      and any(n['text'] == 'Сбросить' for n in nodes))

tap_text('Огненный шар · 3 уровень', exact=True)
time.sleep(2)
screen('03_sheet')
nodes = dump_nodes()
print('SHEET_TEXTS', [esc(n['text']) for n in nodes][:25])
check('sheet shows description', any('Время накладывания' in n['text'] for n in nodes))
check('sheet has delete button', any(n['text'] == 'Удалить из книги' for n in nodes))

print('SWIPE_DOWN')
swipe(540, 420, 540, 1650, 500)
time.sleep(1.2)
screen('04_after_swipe')
nodes = dump_nodes()
check('swipe down closes sheet',
      not any('Время накладывания' in n['text'] for n in nodes))

tap_text('Огненный шар · 3 уровень', exact=True)
time.sleep(1.2)
shell('input', 'keyevent', '4')
time.sleep(1.2)
screen('05_after_back')
nodes = dump_nodes()
check('system back closes sheet',
      not any('Время накладывания' in n['text'] for n in nodes))

tap_text('3 уровень', exact=True)
time.sleep(0.8)
screen('06_filter_3')
nodes = dump_nodes()
headers = [n['text'] for n in nodes
           if n['text'].startswith('◆')
           and ('уровень' in n['text'] or 'Заговоры' in n['text'])]
print('HEADERS', [esc(h) for h in headers])
check('filter shows only level 3', headers and all('3 уровень' in h for h in headers))

tap_text('Сбросить', exact=True)
time.sleep(0.8)
screen('07_reset')
nodes = dump_nodes()
headers = [n['text'] for n in nodes
           if n['text'].startswith('◆')
           and ('уровень' in n['text'] or 'Заговоры' in n['text'])]
print('HEADERS_RESET', [esc(h) for h in headers])
check('reset shows all sections', len(headers) >= 3)

print('DELETE_SPELL')
tap_text('Огненный шар · 3 уровень', exact=True)
time.sleep(1.2)
tap_text('Удалить из книги', exact=True)
time.sleep(1)
screen('08_confirm_spell')
tap_text('Удалить', exact=True)
time.sleep(2)
screen('09_after_delete_spell')
store = read_store()
aria = next((c for c in store['characters'] if c['name'] == 'Ария'), None) if store else None
fireball_link = '/spells/205-fireball/'
check('spell deleted from Aria', aria is not None and len(aria['spells']) == 3)
check('shared description kept while Garvan owns it',
      store is not None and fireball_link in store.get('descriptions', {}))

print('DELETE_CHARACTER')
shell('input', 'keyevent', '4')
time.sleep(1)
tap_text('Гарван', exact=True)
time.sleep(1)

print('TABLE_SHEET')
tap_text('Власть над погодой · 8 уровень', exact=True)
time.sleep(2)
screen('10a_weather_sheet')
nodes = dump_nodes()
check('weather sheet opens', any('Время накладывания' in n['text'] for n in nodes))
check('weather params split', any(n['text'].startswith('Компоненты:') for n in nodes))
swipe(540, 1350, 540, 520, 450)
swipe(540, 1350, 540, 520, 450)
time.sleep(0.8)
screen('10b_weather_tables')
nodes = dump_nodes()
print('WEATHER_TEXTS', [esc(n['text']) for n in nodes][:40])
check('weather has section headings',
      any(n['text'] == 'Осадки' for n in nodes)
      or any(n['text'] == 'Температура' for n in nodes)
      or any(n['text'] == 'Ветер' for n in nodes))
check('weather table header visible',
      any(n['text'] == 'Сила' for n in nodes)
      and any(n['text'] == 'Состояние' for n in nodes))
check('weather table cells visible',
      any(n['text'] == 'Чистое небо' for n in nodes)
      or any(n['text'] == 'Невыносимая жара' for n in nodes)
      or any(n['text'] == 'Штиль' for n in nodes))

# Ячейки одной строки должны иметь общие границы даже при переносе текста.
left_cells = [n for n in nodes if n['text'] == '3']
right_cells = [n for n in nodes if n['text'] == 'Пасмурно или густой туман']
aligned = False
for left in left_cells:
    for right in right_cells:
        if abs(left['y'] - right['y']) < 120:
            aligned = True
            check('table row cells share top edge', left['y1'] == right['y1'])
            check('table row cells share bottom edge', left['y2'] == right['y2'])
check('wrapped row cells found', aligned)
swipe(540, 1350, 540, 520, 450)
time.sleep(0.8)
screen('10c_weather_more')
nodes = dump_nodes()
print('WEATHER_MORE', [esc(n['text']) for n in nodes][:40])
check('weather second table visible',
      any(n['text'] == 'Арктическая стужа' for n in nodes)
      or any(n['text'] == 'Шторм' for n in nodes))
shell('input', 'keyevent', '4')
time.sleep(1.2)
nodes = dump_nodes()
check('back closes weather sheet',
      not any(n['text'] == 'Власть над погодой' for n in nodes))

print('SUMMON_SHEET')
tap_text('Призыв низших демонов · 3 уровень', exact=True)
time.sleep(2)
screen('10d_summon_sheet')
nodes = dump_nodes()
summon_text = ' '.join(n['text'] for n in nodes)
check('summon sheet opens', any('Время накладывания' in n['text'] for n in nodes))
check('summon names visible',
      'мэйны' in summon_text and 'дретчи' in summon_text)
store = read_store()
summon_creatures = (store or {}).get('creatures', {})
check('summoned creatures kept with spell',
      '/bestiary/70-manes/' in summon_creatures
      and '/bestiary/66-dretch/' in summon_creatures)

link_node = next((n for n in nodes if 'мэйны' in n['text']), None)
if link_node is None:
    check('summon link found', False)
    shell('input', 'keyevent', '4')
else:
    check('summon link found', True)
    # Ссылка стоит не в начале абзаца, а в конце первой строки.
    # Подбираем позицию по ширине абзаца, чтобы тест не зависел от переносов.
    opened = False
    for fraction in (0.62, 0.68, 0.56, 0.74, 0.50):
        link_x = link_node['x1'] + int(
            (link_node['x2'] - link_node['x1']) * fraction)
        link_y = link_node['y1'] + int(
            (link_node['y2'] - link_node['y1']) * 0.22)
        print('TAP_CREATURE_LINK', link_x, link_y)
        tap_xy(link_x, link_y)
        time.sleep(1.5)
        nodes = dump_nodes()
        if any(n['text'] == 'Мэйн [Manes]' for n in nodes):
            opened = True
            break
    screen('10e_creature_sheet')
    check('creature sheet opens from link', opened)
    check('creature sheet shows stats',
          any('Класс Доспеха' in n['text'] for n in nodes))
    shell('input', 'keyevent', '4')
    time.sleep(1.2)
    nodes = dump_nodes()
    check('back closes creature sheet only',
          not any('Класс Доспеха' in n['text'] for n in nodes)
          and any(n['text'] == 'Призыв низших демонов' for n in nodes))
    shell('input', 'keyevent', '4')
    time.sleep(1.2)
    nodes = dump_nodes()
    check('back closes summon sheet',
          not any(n['text'] == 'Призыв низших демонов' for n in nodes))

tap_text('Удалить персонажа', exact=True)
time.sleep(1)
screen('10_confirm_character')
tap_text('Удалить', exact=True)
time.sleep(2)
screen('11_main_after_delete_character')
store = read_store()
names = [c['name'] for c in store['characters']] if store else []
check('character deleted', names == ['Ария'])
check('description pruned after last owner',
      store is not None and fireball_link not in store.get('descriptions', {}))
check('light description still owned',
      store is not None and '/spells/307-light/' in store.get('descriptions', {}))
check('summoned creatures pruned with last owner',
      store is not None
      and '/bestiary/70-manes/' not in store.get('creatures', {})
      and '/bestiary/66-dretch/' not in store.get('creatures', {}))

print('ADD_FROM_SEARCH')
tap_text('Ария', exact=True)
time.sleep(0.8)
tap_text('Заклинание', exact=True)
time.sleep(2.5)
screen('12_search')
nodes = dump_nodes()
status = [n['text'] for n in nodes if 'Загружено' in n['text'] or 'Найдено' in n['text']]
print('SEARCH_STATUS', [esc(s) for s in status])
check('search catalog loaded', bool(status) and ('524' in status[0] or 'Найдено' in status[0]))

suggestions = [n for n in nodes if ' · ' in n['text'] and n['y'] > 280]
suggestions.sort(key=lambda n: n['y'])
if suggestions:
    print('TAP_SUGGESTION', esc(suggestions[0]['text']))
    tap_xy(suggestions[0]['x'], suggestions[0]['y'])
    time.sleep(3)
    screen('13_search_sheet')
    nodes = dump_nodes()
    check('search sheet opens', any(n['text'] == 'Добавить в книгу' for n in nodes))
    tap_text('Добавить в книгу', exact=True)
    time.sleep(2.5)
    screen('14_book_after_add')
    store = read_store()
    aria = next((c for c in store['characters'] if c['name'] == 'Ария'), None) if store else None
    check('spell added from search', aria is not None and len(aria['spells']) == 4)
else:
    check('search suggestions visible', False)

print('DUPLICATE_SEARCH')
tap_text('Заклинание', exact=True)
time.sleep(2.5)
screen('14b_search_again')
nodes = dump_nodes()
suggestions = [n for n in nodes if ' · ' in n['text'] and n['y'] > 280]
suggestions.sort(key=lambda n: n['y'])
if suggestions:
    print('TAP_DUPLICATE', esc(suggestions[0]['text']))
    tap_xy(suggestions[0]['x'], suggestions[0]['y'])
    time.sleep(3)
    screen('14c_duplicate_sheet')
    nodes = dump_nodes()
    check('duplicate sheet marked',
          any(n['text'] == 'Заклинание уже добавлено' for n in nodes))
    check('duplicate has no add button',
          not any(n['text'] == 'Добавить в книгу' for n in nodes))
    tap_text('Закрыть', exact=True)
    time.sleep(1.5)
    store = read_store()
    aria = next((c for c in store['characters'] if c['name'] == 'Ария'), None) if store else None
    check('duplicate not added to book',
          aria is not None and len(aria['spells']) == 4)
    # Закрыть шторку — возвращаемся на экран поиска; выходим из него в книгу.
    shell('input', 'keyevent', '4')
    time.sleep(1.2)
else:
    check('duplicate suggestion visible', False)

print('BACK_NAVIGATION')
shell('input', 'keyevent', '4')
time.sleep(1.2)
screen('15_back_to_main')
nodes = dump_nodes()
check('back returns to shelf', any('ПОЛКА ГЕРОЕВ' in n['text'] for n in nodes))

print('UPGRADE_PERSISTENCE')
before_store = read_store()
before_names = [c['name'] for c in before_store['characters']] if before_store else []
before_spells = ([len(c['spells']) for c in before_store['characters']]
                 if before_store else [])
before_links = set((before_store or {}).get('descriptions', {}).keys())
files = shell('run-as', PACKAGE, 'ls', 'files').stdout.decode('utf-8', 'replace')
print('FILES', esc(files))
check('backup file present', 'characters.backup.json' in files)
upgrade = adb('install', '-r', APK, timeout=300)
upgrade_out = (upgrade.stdout + upgrade.stderr).decode('ascii', 'ignore')
check('reinstall succeeds', 'Success' in upgrade_out)
start_app()
time.sleep(10)
after_store = read_store()
after_names = [c['name'] for c in after_store['characters']] if after_store else []
after_spells = ([len(c['spells']) for c in after_store['characters']]
                if after_store else [])
after_links = set((after_store or {}).get('descriptions', {}).keys())
check('characters survive upgrade', after_names == before_names and bool(before_names))
check('spells survive upgrade', after_spells == before_spells)
check('descriptions survive upgrade', before_links.issubset(after_links))

logcat = shell('logcat', '-d', '-s', 'AndroidRuntime:E', timeout=60).stdout.decode('utf-8', 'replace')
if logcat.strip():
    print('LOGCAT', esc(logcat[-1500:]))
check('no crash in logcat', 'FATAL EXCEPTION' not in logcat)

print('FAILURES', len(failures))
if failures:
    print('FAILED_LABELS', [esc(f) for f in failures])
raise SystemExit(1 if failures else 0)
