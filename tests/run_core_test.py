"""Компилирует и запускает JVM-тесты core-классов Android-версии.

Исходники приложения берутся из папки Android-проекта: переменная
окружения MAGICBOOK_ANDROID или путь по умолчанию (сборочная папка).
Компиляция идёт во временной папке, проектная папка не засоряется.
"""

import os
import shutil
import subprocess
import tempfile
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
CORE = os.path.join(HERE, 'core_test')
TEST_SRC = os.path.join(CORE, 'src', 'com', 'magicbook', 'app')
JAR = os.path.join(CORE, 'lib', 'json-20240303.jar')
JAR_URL = 'https://repo1.maven.org/maven2/org/json/json/20240303/json-20240303.jar'

ANDROID = os.environ.get('MAGICBOOK_ANDROID') or os.path.abspath(
    os.path.join(HERE, '..', 'android'))
APP_SRC = os.path.join(ANDROID, 'app', 'src', 'main', 'java', 'com',
                       'magicbook', 'app')

BUILD = os.path.join(tempfile.gettempdir(), 'magicbook_core_test')
SRC = os.path.join(BUILD, 'src', 'com', 'magicbook', 'app')
CLASSES = os.path.join(BUILD, 'classes')

APP_FILES = ['data/Spell.java', 'data/Store.java', 'api/DndApi.java',
             'DescriptionBlock.java', 'Run.java', 'Dice.java',
             'DescriptionParser.java', 'api/BestiaryApi.java',
             'api/BestiaryLinks.java', 'api/MagicItemsApi.java',
             'api/UpdateService.java', 'ItemCharges.java',
             'ItemRarity.java', 'SearchUtils.java']


def jar_path():
    """Локальная копия org.json, при её отсутствии — скачивание."""
    if os.path.exists(JAR) and os.path.getsize(JAR) > 10000:
        return JAR
    os.makedirs(BUILD, exist_ok=True)
    cached = os.path.join(BUILD, 'json-20240303.jar')
    if not os.path.exists(cached) or os.path.getsize(cached) < 10000:
        print('DOWNLOAD', JAR_URL)
        request = urllib.request.Request(
            JAR_URL, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(request, timeout=60) as response, \
                open(cached, 'wb') as handle:
            shutil.copyfileobj(response, handle)
        print('JAR_SIZE', os.path.getsize(cached))
    return cached


for name in APP_FILES:
    if not os.path.exists(os.path.join(APP_SRC, name)):
        print('ANDROID_SRC_NOT_FOUND', APP_SRC)
        print('Укажите папку Android-проекта в переменной MAGICBOOK_ANDROID')
        raise SystemExit(1)

if os.path.isdir(BUILD):
    shutil.rmtree(BUILD)
os.makedirs(SRC)
os.makedirs(CLASSES)

for name in APP_FILES:
    shutil.copy(os.path.join(APP_SRC, name),
                os.path.join(SRC, os.path.basename(name)))
shutil.copy(os.path.join(TEST_SRC, 'TestCore.java'),
            os.path.join(SRC, 'TestCore.java'))

jar = jar_path()
sources = [os.path.join(SRC, name)
           for name in sorted(os.listdir(SRC)) if name.endswith('.java')]
compile_result = subprocess.run(
    ['javac', '-encoding', 'UTF-8', '-source', '17', '-target', '17',
     '-cp', jar, '-d', CLASSES] + sources,
    capture_output=True, text=True,
)
print('COMPILE_RC', compile_result.returncode)
if compile_result.stdout.strip():
    print('COMPILE_OUT', compile_result.stdout.encode('ascii', 'ignore').decode())
if compile_result.stderr.strip():
    print('COMPILE_ERR',
          compile_result.stderr.encode('ascii', 'ignore').decode()[:3000])
if compile_result.returncode != 0:
    raise SystemExit(1)

run = subprocess.run(
    ['java', '-cp', CLASSES + os.pathsep + jar, 'com.magicbook.app.TestCore'],
    capture_output=True, text=True,
)
print('RUN_RC', run.returncode)
print(run.stdout)
print('STDERR', run.stderr.encode('ascii', 'ignore').decode()[:2000])
raise SystemExit(run.returncode)
