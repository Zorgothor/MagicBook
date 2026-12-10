"""Проверяет горизонтальные свайпы панели инициативы на Android."""

import json
import os
import re
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
ADB = r'C:/Users/glebu/AppData/Local/Temp/opencode/android-sdk/platform-tools/adb.exe'
APK = r'C:/Users/glebu/OneDrive/Документы/MagicBook/MagicBook.apk'
OUT = r'C:/Users/glebu/AppData/Local/Temp/opencode'
XML = os.path.join(OUT, 'swipe_ui.xml')
PACKAGE = 'com.magicbook.app'
failures = []


def check(label, condition):
    print(('PASS ' if condition else 'FAIL ') + label)
    if not condition:
        failures.append(label)


def adb(*args, timeout=180, binary=False):
    result = subprocess.run([ADB, '-s', 'emulator-5554'] + list(args),
                            capture_output=True, timeout=timeout)
    return result.stdout if binary else result


def shell(*args, timeout=180):
    return adb('shell', *args, timeout=timeout)


def dump():
    shell('uiautomator', 'dump', '/sdcard/ui.xml', timeout=60)
    adb('pull', '/sdcard/ui.xml', XML, timeout=60)
    try:
        tree = ET.parse(XML)
    except Exception as exc:
        print('DUMP_ERROR', exc)
        return []
    nodes = []
    for node in tree.iter('node'):
        text = node.attrib.get('text', '').strip()
        match = re.match(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]',
                         node.attrib.get('bounds', ''))
        if not match:
            continue
        x1, y1, x2, y2 = map(int, match.groups())
        nodes.append({
            'text': text,
            'class': node.attrib.get('class', ''),
            'x': (x1 + x2) // 2, 'y': (y1 + y2) // 2,
            'x1': x1, 'y1': y1, 'x2': x2, 'y2': y2,
        })
    return nodes


def tap_text(text, exact=True):
    for node in dump():
        if (node['text'] == text) if exact else (text in node['text']):
            shell('input', 'tap', str(node['x']), str(node['y']))
            time.sleep(1)
            return True
    return False


def wait_text(text, exact=True, timeout=40):
    started = time.time()
    while time.time() - started < timeout:
        if tap_text(text, exact=exact):
            return True
        time.sleep(2)
    print('TEXT_NOT_FOUND', text)
    return False


def shot(name):
    data = adb('exec-out', 'screencap', '-p', binary=True)
    with open(os.path.join(OUT, name + '.png'), 'wb') as handle:
        handle.write(data)
    print('SHOT', name, len(data))


def participant_positions(prefix):
    items = [node for node in dump()
             if node['text'].startswith(prefix) and node['text']]
    items.sort(key=lambda node: node['x'])
    return [(node['text'], node['x'], node['y']) for node in items]


def visible_positions(prefix):
    return [(text, x) for text, x, _ in participant_positions(prefix)]


scenes = []
for scene_name, count in [('Много', 10), ('Мало', 3)]:
    creatures = []
    for index in range(count):
        name = 'Боец %02d' % (index + 1)
        creatures.append({
            'id': '%s-%d' % (scene_name, index),
            'type': 'player', 'link': '', 'name': name,
            'hp': 10 + index, 'max_hp': 10 + index, 'dead': False,
            'initiative': 50 - index,
        })
    scenes.append({'id': 'scene-' + ('many' if count == 10 else 'few'),
                   'name': scene_name, 'creatures': creatures})

seed = {'version': 2, 'characters': [], 'descriptions': {}, 'creatures': {},
        'scenes': scenes}
seed_path = os.path.join(OUT, 'swipe_seed.json')
with open(seed_path, 'w', encoding='utf-8') as handle:
    json.dump(seed, handle, ensure_ascii=False, indent=2)

install = adb('install', '-r', APK, timeout=300)
print((install.stdout + install.stderr).decode('utf-8', 'replace').strip())
shell('am', 'force-stop', PACKAGE)
adb('push', seed_path, '/data/local/tmp/characters.json')
shell('run-as', PACKAGE, 'cp', '/data/local/tmp/characters.json',
      'files/characters.json')
shell('am', 'start', '-n', PACKAGE + '/.MainActivity')
time.sleep(7)

wait_text('Инструменты Мастера')
time.sleep(1)
wait_text('Боевые сцены')
time.sleep(1)


def open_scene(name):
    wait_text(name, exact=False)
    time.sleep(2)
    wait_text('Показать порядок инициативы')
    time.sleep(2)


open_scene('Много')
shot('80_many_before_swipe')
before = visible_positions('Боец')
print('BEFORE', before)
check('many blocks visible', len(before) >= 4)
if before:
    y = participant_positions('Боец')[0][2]
    shell('input', 'swipe', '950', str(y), '150', str(y), '450')
    time.sleep(2)
    shot('81_many_after_swipe')
    after = visible_positions('Боец')
    print('AFTER', after)
    check('horizontal swipe moves initiative blocks', after != before)

# Доводим до конца и проверяем, что дальше не прокручивается пустота.
for _ in range(8):
    positions = participant_positions('Боец')
    if not positions:
        break
    y = positions[0][2]
    shell('input', 'swipe', '950', str(y), '150', str(y), '350')
    time.sleep(2)
shot('82_many_end')
end_positions = visible_positions('Боец')
print('END', end_positions)
check('last block visible at scroll end',
      any(text == 'Боец 10' for text, _ in end_positions))
if end_positions:
    y = participant_positions('Боец')[0][2]
    shell('input', 'swipe', '950', str(y), '150', str(y), '350')
    time.sleep(2)
    extra = visible_positions('Боец')
    check('no empty scroll after last block', extra == end_positions)

# Малая сцена: содержимое помещается, свайп ничего не двигает.
tap_text('К сценам')
time.sleep(2)
open_scene('Мало')
shot('83_few_before_swipe')
before_few = visible_positions('Боец')
print('FEW_BEFORE', before_few)
if before_few:
    y = participant_positions('Боец')[0][2]
    shell('input', 'swipe', '950', str(y), '150', str(y), '450')
    time.sleep(2)
    shot('84_few_after_swipe')
    after_few = visible_positions('Боец')
    print('FEW_AFTER', after_few)
    check('small panel does not scroll into empty space',
          after_few == before_few)

print('FAILURES', len(failures))
if failures:
    print('FAILED_LABELS', failures)
sys.exit(1 if failures else 0)
