import ctypes
import json
import os
import shutil
import subprocess
import tempfile
import time
from ctypes import wintypes

from PIL import Image

TEMP = tempfile.mkdtemp(prefix='mbexe_')
os.makedirs(os.path.join(TEMP, 'MagicBook'), exist_ok=True)

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
exe = os.environ.get('MAGICBOOK_EXE', os.path.join(PROJECT, 'MagicBook.exe'))
if not os.path.exists(exe):
    print('EXE_NOT_FOUND', exe)
    raise SystemExit(1)

blocks = [
    {'type': 'head', 'runs': [{'text': '8 уровень, преобразование'}]},
    {'type': 'param', 'label': [{'text': 'Время накладывания:', 'bold': True}],
     'value': [{'text': '10 минут'}]},
    {'type': 'p', 'runs': [{'text': 'Длинный абзац для проверки переноса строк в собранном приложении. ' * 4}]},
    {'type': 'h', 'text': 'Осадки'},
    {'type': 'table', 'header': True,
     'rows': [['Сила', 'Состояние'], ['1', 'Чистое небо'], ['2', 'Дождь']]},
]
doc = {
    'version': 2,
    'characters': [
        {'name': 'Сборка', 'spells': [
            {'name': 'Власть над погодой', 'level': 8, 'ritual': False,
             'link': '/spells/22-control-weather/', 'is_curse': False}
        ]},
    ],
    'descriptions': {'/spells/22-control-weather/': {'blocks': blocks}},
}
with open(os.path.join(TEMP, 'MagicBook', 'characters.json'), 'w', encoding='utf-8') as fh:
    json.dump(doc, fh, ensure_ascii=False)

env = dict(os.environ)
env['APPDATA'] = TEMP
proc = subprocess.Popen([exe], env=env)
time.sleep(8)

user32 = ctypes.windll.user32
found = []


def enum(hwnd, lparam):
    length = user32.GetWindowTextLengthW(hwnd)
    if length:
        buf = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, buf, length + 1)
        title = buf.value
        if 'MagicBook' in title:
            rect = wintypes.RECT()
            user32.GetWindowRect(hwnd, ctypes.byref(rect))
            found.append((hwnd, title, rect.left, rect.top, rect.right, rect.bottom))
    return True


CB = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
user32.EnumWindows(CB(enum), 0)
print('WINDOWS', len(found), [(u'MagicBook' in t, t.encode('unicode_escape').decode()) for _, t, *_ in found])
print('ALIVE', proc.poll() is None)

app_windows = [item for item in found if 'Книга заклинаний' in item[1]]
if app_windows:
    found = app_windows

if found:
    hwnd, title, left, top, right, bottom = found[0]
    class BIH(ctypes.Structure):
        _fields_ = [('biSize', wintypes.DWORD), ('biWidth', wintypes.LONG),
                    ('biHeight', wintypes.LONG), ('biPlanes', wintypes.WORD),
                    ('biBitCount', wintypes.WORD), ('biCompression', wintypes.DWORD),
                    ('biSizeImage', wintypes.DWORD), ('biXPelsPerMeter', wintypes.LONG),
                    ('biYPelsPerMeter', wintypes.LONG), ('biClrUsed', wintypes.DWORD),
                    ('biClrImportant', wintypes.DWORD)]
    width = right - left
    height = bottom - top
    hdc = user32.GetWindowDC(hwnd)
    gdi32 = ctypes.windll.gdi32
    memdc = gdi32.CreateCompatibleDC(hdc)
    bmp = gdi32.CreateCompatibleBitmap(hdc, width, height)
    gdi32.SelectObject(memdc, bmp)
    user32.PrintWindow(hwnd, memdc, 2)
    bmi = BIH()
    bmi.biSize = ctypes.sizeof(BIH)
    bmi.biWidth = width
    bmi.biHeight = -height
    bmi.biPlanes = 1
    bmi.biBitCount = 32
    buf = ctypes.create_string_buffer(width * height * 4)
    gdi32.GetDIBits(memdc, bmp, 0, height, buf, ctypes.byref(bmi), 0)
    img = Image.frombuffer('RGBA', (width, height), buf, 'raw', 'BGRA', 0, 1).convert('RGB')
    shots = os.environ.get('MAGICBOOK_SHOTS',
                           os.path.join(tempfile.gettempdir(), 'magicbook_shots'))
    os.makedirs(shots, exist_ok=True)
    out = os.path.join(shots, 'exe_main.png')
    img.save(out)
    print('SAVED', out, img.size)
    gdi32.DeleteObject(bmp)
    gdi32.DeleteDC(memdc)
    user32.ReleaseDC(hwnd, hdc)

proc.terminate()
try:
    proc.wait(timeout=10)
except Exception:
    proc.kill()
print('STOPPED')
