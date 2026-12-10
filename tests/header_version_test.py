"""Проверяет подпись версии под заголовком MagicBook."""

import os
import sys
import tempfile
import time
import tkinter as tk
import tkinter.font as tkfont

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
sys.path.insert(0, PROJECT)
sys.path.insert(0, os.path.join(PROJECT, 'common'))
sys.path.insert(0, os.path.join(PROJECT, 'sections', 'magic-book'))
sys.path.insert(0, os.path.join(PROJECT, 'sections', 'bestiary'))
sys.path.insert(0, os.path.join(PROJECT, 'sections', 'dm-tools'))
sys.dont_write_bytecode = True
os.environ['APPDATA'] = tempfile.mkdtemp(prefix='mbversion_')

import main as shell_main
import theme
import version

failures = []


def check(label, condition):
    print(('PASS ' if condition else 'FAIL ') + label)
    if not condition:
        failures.append(label)


def walk(widget):
    for child in widget.winfo_children():
        yield child
        yield from walk(child)


root = tk.Tk()
root.geometry('1120x760')
app = shell_main.AppShell(root)
for _ in range(10):
    root.update()
    time.sleep(0.03)

labels = []
for child in walk(root):
    if isinstance(child, tk.Label):
        labels.append((str(child.cget('text')), child))

title = next((item for item in labels if item[0] == 'MagicBook'), None)
version_label = next(
    (item for item in labels
     if item[0] == 'версия {}'.format(version.VERSION)), None)

check('MagicBook title present', title is not None)
check('version label present', version_label is not None)
version_size = None
if version_label is not None:
    version_size = tkfont.Font(
        font=version_label[1].cget('font')).actual('size')
title_size = None
if title is not None:
    title_size = tkfont.Font(font=title[1].cget('font')).actual('size')
check('version label uses small font',
      version_size is not None and title_size is not None
      and version_size < title_size and version_size <= 10)

if title is not None:
    root_center = root.winfo_rootx() + root.winfo_width() / 2
    title_center = (title[1].winfo_rootx()
                    + title[1].winfo_width() / 2)
    check('MagicBook title stays centered',
          abs(root_center - title_center) < 12)
    if version_label is not None:
        version_center = (version_label[1].winfo_rootx()
                          + version_label[1].winfo_width() / 2)
        check('version label centered under title',
              abs(root_center - version_center) < 12)

settings_button = next(
    (child for child in walk(root)
     if isinstance(child, tk.Button)
     and str(child.cget('text')) == '⚙'), None)
check('settings button exists', settings_button is not None)
if settings_button is not None:
    settings_button.invoke()
    for _ in range(8):
        root.update()
        time.sleep(0.03)
    settings_window = next(
        (child for child in root.winfo_children()
         if isinstance(child, tk.Toplevel)
         and child.title() == 'Настройки'), None)
    check('settings dialog opens', settings_window is not None)
    if settings_window is not None:
        texts = [str(child.cget('text')) for child in walk(settings_window)
                 if isinstance(child, tk.Label)]
        check('settings shows version',
              any('Версия {}'.format(version.VERSION) in text
                  for text in texts))
        settings_window.destroy()

root.destroy()
print('FAILURES', len(failures))
sys.exit(1 if failures else 0)
