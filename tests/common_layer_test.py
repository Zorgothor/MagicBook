"""Проверяет общий слой (common/) после рефакторинга: расположение,
самодостаточность и единый источник истины для общих сервисов."""

import os
import subprocess
import sys
import tempfile
import time
import tkinter as tk
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
COMMON = os.path.join(PROJECT, 'common')
for folder in (COMMON,
               os.path.join(PROJECT, 'sections', 'magic-book'),
               os.path.join(PROJECT, 'sections', 'bestiary'),
               os.path.join(PROJECT, 'sections', 'dm-tools')):
    if folder not in sys.path:
        sys.path.insert(0, folder)
sys.dont_write_bytecode = True
os.environ.setdefault('APPDATA', tempfile.mkdtemp(prefix='mbcommon_'))

import bestiary_api
import bestiary_links
import characters
import creature_names
import creature_window
import description
import description_view
import dnd_api
import links
import net
import scene_model

failures = []


def check(label, condition):
    print(('PASS ' if condition else 'FAIL ') + label)
    if not condition:
        failures.append(label)


# ---------- Файлы перемещены в общий слой ----------

for name in ('net.py', 'creature_names.py', 'description.py',
             'description_view.py', 'creature_window.py'):
    check('common has ' + name,
          os.path.exists(os.path.join(COMMON, name)))
for old in (('sections', 'magic-book', 'description.py'),
            ('sections', 'magic-book', 'description_view.py'),
            ('sections', 'bestiary', 'creature_window.py')):
    check('removed old ' + '/'.join(old),
          not os.path.exists(os.path.join(PROJECT, *old)))

check('description resolved from common',
      os.path.dirname(os.path.abspath(description.__file__)) == COMMON)
check('description_view resolved from common',
      os.path.dirname(os.path.abspath(description_view.__file__)) == COMMON)
check('creature_window resolved from common',
      os.path.dirname(os.path.abspath(creature_window.__file__)) == COMMON)
check('net resolved from common',
      os.path.dirname(os.path.abspath(net.__file__)) == COMMON)

# ---------- Общий слой не зависит от разделов ----------

CHECK_LAYERING = (
    "import sys, importlib\n"
    "sys.dont_write_bytecode = True\n"
    "sys.path.insert(0, sys.argv[1])\n"
    "mod = importlib.import_module(sys.argv[2])\n"
    "print(mod.__file__)\n"
)
ISOLATED_CWD = tempfile.mkdtemp(prefix='mbcommon_iso_')
for module in ('net', 'creature_names', 'links', 'description',
               'description_view', 'creature_window', 'theme', 'updates',
               'version'):
    run = subprocess.run(
        [sys.executable, '-c', CHECK_LAYERING, COMMON, module],
        cwd=ISOLATED_CWD, capture_output=True, text=True,
    )
    check('common/%s imports without sections' % module,
          run.returncode == 0)
    if run.returncode != 0:
        print('IMPORT_ERR', module, run.stderr[-500:])

# ---------- Единый источник истины (dedup) ----------

check('dnd_api uses net.download',
      dnd_api._download is net.download)
check('bestiary_api uses net.download',
      bestiary_api._download is net.download)
check('dnd_api reuses net connection text',
      dnd_api.CONNECTION_ERROR_TEXT is net.CONNECTION_ERROR_TEXT)
check('bestiary_api reuses net connection text',
      bestiary_api.CONNECTION_ERROR_TEXT is net.CONNECTION_ERROR_TEXT)
check('dnd_api reuses net user agent',
      dnd_api.USER_AGENT is net.USER_AGENT)
check('bestiary_api reuses net user agent',
      bestiary_api.USER_AGENT is net.USER_AGENT)
check('bestiary_links reuses links filter check',
      bestiary_links.is_bestiary_filter_href is links.is_bestiary_filter_href)
check('scene_model reuses creature_names',
      scene_model._base_creature_name is creature_names.base_creature_name)
check('characters reuses creature_names',
      characters._scene_creature_base_name is creature_names.base_creature_name)

# bestiary_api.fetch_creature_details делегирует единому dnd_api.fetch_creature
calls = {}


def fake_fetch_creature(path, timeout=20, sites=None):
    calls['path'] = path
    calls['timeout'] = timeout
    calls['sites'] = sites
    return True, {'name': 'Тест', 'link': path, 'blocks': []}


original_fetch = dnd_api.fetch_creature
try:
    dnd_api.fetch_creature = fake_fetch_creature
    ok, data = bestiary_api.fetch_creature_details('/bestiary/1-test/', timeout=9)
finally:
    dnd_api.fetch_creature = original_fetch
check('creature details delegate to dnd_api',
      ok and data and data.get('link') == '/bestiary/1-test/'
      and calls.get('path') == '/bestiary/1-test/'
      and calls.get('timeout') == 9
      and calls.get('sites') == ('https://dnd.su',))

# ---------- net.download ----------

captured = {}


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def read(self):
        return self.payload

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def fake_urlopen(request, timeout=None):
    captured['url'] = request.full_url
    captured['headers'] = {key.lower(): value
                           for key, value in request.header_items()}
    captured['timeout'] = timeout
    return FakeResponse(b'ok \xff')


original_urlopen = urllib.request.urlopen
try:
    urllib.request.urlopen = fake_urlopen
    text = net.download('https://dnd.su/test', 7)
finally:
    urllib.request.urlopen = original_urlopen
check('net.download sends user agent',
      captured.get('headers', {}).get('user-agent') == net.USER_AGENT)
check('net.download passes timeout and url',
      captured.get('timeout') == 7
      and captured.get('url') == 'https://dnd.su/test')
check('net.download decodes utf-8 ignoring bad bytes', text == 'ok ')

# ---------- creature_names.base_creature_name ----------

for raw, expected in (
        ('Гарпия №2', 'Гарпия'),
        ('Гарпия № 12', 'Гарпия'),
        ('  Гарпия №3  ', 'Гарпия'),
        ('Гарпия', 'Гарпия'),
        ('№3', '№3'),
        ('', ''),
        (None, ''),
):
    check('base_creature_name(%r) -> %r' % (raw, expected),
          creature_names.base_creature_name(raw) == expected)

# ---------- Окно существа переиспользует сервисы (ленивые импорты) ----------


def walk(widget):
    for child in widget.winfo_children():
        yield child
        yield from walk(child)


root = tk.Tk()
root.withdraw()

default_fetches = []


def fake_creature_details(path, timeout=20):
    default_fetches.append(path)
    return False, None


original_details = bestiary_api.fetch_creature_details
try:
    bestiary_api.fetch_creature_details = fake_creature_details
    default_window = creature_window.CreatureWindow(
        root, '/bestiary/1-test/', name='Тест')
    for _ in range(30):
        root.update()
        time.sleep(0.03)
    check('creature window default fetch uses bestiary_api',
          default_fetches == ['/bestiary/1-test/'])
    default_window.close()
finally:
    bestiary_api.fetch_creature_details = original_details

spell_fetches = []


def fake_spell_description(link, timeout=20):
    spell_fetches.append(link)
    return True, [{'type': 'p', 'runs': [{'text': 'Тьма окутывает всё.'}]}]


original_spell = dnd_api.fetch_spell_description
try:
    dnd_api.fetch_spell_description = fake_spell_description
    link_window = creature_window.CreatureWindow(
        root, '/bestiary/1-test/', name='Тест',
        blocks=[{'type': 'p',
                 'runs': [{'text': 'Существо',
                           'spell': '/spells/353-darkness/'}]}],
        fetch=lambda path: (False, None),
    )
    link_window._open_spell('/spells/353-darkness/', 'Тьма')
    for _ in range(50):
        root.update()
        time.sleep(0.03)
    tops = [w for w in walk(root) if isinstance(w, tk.Toplevel)]
    spell_top = next((w for w in tops if w.title() == 'Тьма'), None)
    check('creature spell link opens window', spell_top is not None)
    if spell_top is not None:
        views = [w for w in walk(spell_top)
                 if isinstance(w, description_view.DescriptionView)]
        check('creature spell link uses shared fetch',
              spell_fetches == ['/spells/353-darkness/']
              and any('Тьма окутывает' in view.get_plain_text()
                      for view in views))
        spell_top.destroy()
    link_window.close()
finally:
    dnd_api.fetch_spell_description = original_spell

root.destroy()

print('FAILURES', len(failures))
sys.exit(1 if failures else 0)
