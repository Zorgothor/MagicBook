import os
import shutil
import subprocess

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMP = r'C:/Users/glebu/AppData/Local/Temp/opencode/mbbuild'

shutil.rmtree(TEMP, ignore_errors=True)
os.makedirs(TEMP, exist_ok=True)

cmd = [
    'python', '-m', 'PyInstaller', '--onefile', '--windowed',
    '--name', 'MagicBook', '--noconfirm',
    '--distpath', os.path.join(TEMP, 'dist'),
    '--workpath', os.path.join(TEMP, 'build'),
    '--specpath', TEMP,
    '--paths', os.path.join(PROJECT, 'common'),
    '--paths', os.path.join(PROJECT, 'sections', 'magic-book'),
    '--paths', os.path.join(PROJECT, 'sections', 'bestiary'),
    '--paths', os.path.join(PROJECT, 'sections', 'magic-items'),
    '--paths', os.path.join(PROJECT, 'sections', 'dm-tools'),
    '--add-data', os.path.join(PROJECT, 'assets') + os.pathsep + 'assets',
    '--hidden-import', 'PIL._tkinter_finder',
    os.path.join(PROJECT, 'main.py'),
]
result = subprocess.run(cmd, capture_output=True, text=True,
                        encoding='utf-8', errors='replace')
print('BUILD_RC', result.returncode)
if result.returncode != 0:
    print(result.stdout[-3000:])
    print(result.stderr[-4000:])
    raise SystemExit(1)

exe = os.path.join(TEMP, 'dist', 'MagicBook.exe')
print('EXE_TEMP', os.path.getsize(exe))
subprocess.run(['taskkill', '/IM', 'MagicBook.exe', '/F'], capture_output=True)
shutil.copyfile(exe, os.path.join(PROJECT, 'MagicBook.exe'))
print('EXE', os.path.getsize(os.path.join(PROJECT, 'MagicBook.exe')))
