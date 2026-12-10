import glob
import os
import shutil
import subprocess
import sys
import zipfile

try:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_ROOT = os.path.join(PROJECT, 'android')
# aapt2 из Android SDK не умеет работать с путями, содержащими кириллицу.
# Собираем из ASCII-копии в temp, но источником остаётся PROJECT/android.
ROOT = r'C:/Users/glebu/AppData/Local/Temp/opencode/MagicBookAndroid_buildsrc'
if os.path.isdir(ROOT):
    shutil.rmtree(ROOT, ignore_errors=True)
shutil.copytree(os.path.join(SRC_ROOT, 'app'), os.path.join(ROOT, 'app'))
APP = os.path.join(ROOT, 'app', 'src', 'main')
BT = r'C:/Users/glebu/AppData/Local/Temp/opencode/bt34/android-14'
SDK = r'C:/Users/glebu/AppData/Local/Temp/opencode/android-sdk'
ANDROID_JAR = os.path.join(SDK, 'platforms', 'android-34', 'android.jar')
JAVA_HOME = r'C:/Program Files/Eclipse Adoptium/jdk-21.0.13.9-hotspot'
KEYSTORE = os.path.expanduser('~/.android/debug.keystore')
OUT = r'C:/Users/glebu/AppData/Local/Temp/opencode/android_build'
PROJECT_APK = r'C:/Users/glebu/OneDrive/Документы/MagicBook/MagicBook.apk'

env = dict(os.environ)
env['JAVA_HOME'] = JAVA_HOME

shutil.rmtree(OUT, ignore_errors=True)
os.makedirs(OUT, exist_ok=True)
os.makedirs(os.path.join(OUT, 'classes'), exist_ok=True)
os.makedirs(os.path.join(OUT, 'gen'), exist_ok=True)
os.makedirs(os.path.join(OUT, 'dex'), exist_ok=True)


def run(cmd, label):
    result = subprocess.run(cmd, capture_output=True, text=True,
                            encoding='utf-8', errors='replace', env=env,
                            shell=isinstance(cmd, str))
    print('==', label, 'RC', result.returncode)
    if result.stdout.strip():
        print(result.stdout[-2500:])
    if result.returncode != 0:
        print(result.stderr[-4000:])
        raise SystemExit(1)
    return result


compiled = os.path.join(OUT, 'compiled.zip')
run([os.path.join(BT, 'aapt2.exe'), 'compile', '--dir',
     os.path.join(APP, 'res'), '-o', compiled], 'aapt2 compile')

base_apk = os.path.join(OUT, 'base.apk')
run([os.path.join(BT, 'aapt2.exe'), 'link', '-o', base_apk,
     '-I', ANDROID_JAR,
     '--manifest', os.path.join(APP, 'AndroidManifest.xml'),
     '-A', os.path.join(APP, 'assets'),
     '--java', os.path.join(OUT, 'gen'),
     '--min-sdk-version', '24', '--target-sdk-version', '34',
     '--version-code', '19', '--version-name', '3.4.4',
     compiled], 'aapt2 link')

sources = []
for dp, dn, fn in os.walk(os.path.join(APP, 'java')):
    for f in fn:
        if f.endswith('.java'):
            sources.append(os.path.join(dp, f))
for dp, dn, fn in os.walk(os.path.join(OUT, 'gen')):
    for f in fn:
        if f.endswith('.java'):
            sources.append(os.path.join(dp, f))
print('SOURCES', len(sources))

classes = os.path.join(OUT, 'classes')
run([os.path.join(JAVA_HOME, 'bin', 'javac.exe'), '-encoding', 'UTF-8',
     '-g:none', '--release', '8', '-classpath', ANDROID_JAR, '-d', classes] + sources,
    'javac')

classes_jar = os.path.join(OUT, 'classes.jar')
run([os.path.join(JAVA_HOME, 'bin', 'jar.exe'), 'cf', classes_jar,
     '-C', classes, '.'], 'jar')

R8_JAR = r'C:/Users/glebu/AppData/Local/Temp/opencode/r8-9.5.34.jar'

run([os.path.join(JAVA_HOME, 'bin', 'java.exe'), '-cp', R8_JAR,
     'com.android.tools.r8.D8', '--release', '--min-api', '24',
     '--lib', ANDROID_JAR,
     '--output', os.path.join(OUT, 'dex'), classes_jar], 'd8')

dex = os.path.join(OUT, 'dex', 'classes.dex')
print('DEX', os.path.getsize(dex))

unsigned = os.path.join(OUT, 'unsigned.apk')
shutil.copyfile(base_apk, unsigned)
with zipfile.ZipFile(unsigned, 'a', zipfile.ZIP_DEFLATED) as z:
    z.write(dex, 'classes.dex')

aligned = os.path.join(OUT, 'aligned.apk')
run([os.path.join(BT, 'zipalign.exe'), '-f', '4', unsigned, aligned],
    'zipalign')

signed = os.path.join(OUT, 'MagicBook.apk')
run([os.path.join(BT, 'apksigner.bat'), 'sign',
     '--ks', KEYSTORE, '--ks-pass', 'pass:android',
     '--key-pass', 'pass:android', '--ks-key-alias', 'androiddebugkey',
     '--out', signed, aligned], 'apksigner sign')

run([os.path.join(BT, 'apksigner.bat'), 'verify', '--print-certs', signed],
    'apksigner verify')

print('SIGNED', os.path.getsize(signed))
shutil.copyfile(signed, PROJECT_APK)
print('PROJECT_APK', os.path.getsize(PROJECT_APK))
