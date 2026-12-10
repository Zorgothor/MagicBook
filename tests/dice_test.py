"""Проверяет распознавание и броски костей в описаниях."""

import os
import sys
import tempfile
import time
import tkinter as tk

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
sys.path.insert(0, PROJECT)
sys.path.insert(0, os.path.join(PROJECT, 'common'))
sys.path.insert(0, os.path.join(PROJECT, 'sections', 'magic-book'))
sys.path.insert(0, os.path.join(PROJECT, 'sections', 'bestiary'))
sys.path.insert(0, os.path.join(PROJECT, 'sections', 'dm-tools'))
sys.dont_write_bytecode = True
os.environ['APPDATA'] = tempfile.mkdtemp(prefix='mbdice_')

from description import (parse_dice, roll_dice, roll_dice_details,
                         split_dice_runs)
import description_view
from description_view import WrappedText

failures = []


def check(label, condition):
    print(('PASS ' if condition else 'FAIL ') + label)
    if not condition:
        failures.append(label)


class FakeRandom:
    def __init__(self, values):
        self.values = iter(values)

    def randint(self, low, high):
        return next(self.values)


for token, count, sides in [
        ('1к6', 1, 6), ('1к20', 1, 20), ('6к6', 6, 6),
        ('12к6', 12, 6), ('к6', 1, 6), ('к12', 1, 12), ('к20', 1, 20)]:
    dice = parse_dice(token)
    check('parse ' + token,
          dice is not None and dice['count'] == count
          and dice['sides'] == sides)

check('parse ignores ordinary number', parse_dice('2024') is None)
check('parse ignores number without die', parse_dice('12') is None)
check('dice with bonus parsed',
      parse_dice('2к6 + 3')['bonus'] == 3)
check('dice with negative bonus parsed',
      parse_dice('1к8 - 2')['bonus'] == -2)

runs = split_dice_runs([
    {'text': 'Урон 1к6, затем 12к6. Обычные числа 14 и 2024; ещё к20.'},
])
dice_runs = [run for run in runs if run.get('dice')]
text_parts = [run.get('text') for run in runs]
check('all dice notations found', [run['text'] for run in dice_runs]
      == ['1к6', '12к6', 'к20'])
check('ordinary numbers are not dice',
      '14' in ''.join(text_parts) and '2024' in ''.join(text_parts)
      and all(run.get('dice') is None for run in runs
              if run.get('text') in ('14', '2024')))
check('dice outside linked runs',
      not any(run.get('dice') for run in split_dice_runs([
          {'text': '1к6', 'creature': '/bestiary/70-manes/'}]
      )))

check('multi-die sum',
      roll_dice({'count': 2, 'sides': 6, 'bonus': 3,
                 'multiplier': 1}, FakeRandom([3, 5])) == 11)
check('multiplier applies after dice',
      roll_dice({'count': 2, 'sides': 6, 'bonus': 0,
                 'multiplier': 2}, FakeRandom([1, 2])) == 6)
check('single die uniform range',
      all(1 <= roll_dice({'count': 1, 'sides': 20, 'bonus': 0,
                          'multiplier': 1}) <= 20 for _ in range(100)))
crit = roll_dice_details({'count': 1, 'sides': 20, 'bonus': 5,
                          'multiplier': 1}, FakeRandom([20]))
check('natural 20 is critical',
      crit['total'] == 25 and crit['critical'] is True)
not_crit = roll_dice_details({'count': 1, 'sides': 20, 'bonus': 5,
                              'multiplier': 1}, FakeRandom([19]))
check('natural 19 is not critical',
      not_crit['total'] == 24 and not_crit['critical'] is False)
many = roll_dice_details({'count': 2, 'sides': 20, 'bonus': 0,
                          'multiplier': 1}, FakeRandom([1, 20]))
check('any natural 20 marks critical',
      many['total'] == 21 and many['critical'] is True)
other = roll_dice_details({'count': 1, 'sides': 6, 'bonus': 0,
                           'multiplier': 1}, FakeRandom([6]))
check('non-d20 roll is not critical', other['critical'] is False)

root = tk.Tk()
root.withdraw()
widget = WrappedText(root, [
    {'text': 'Урон '},
    {'text': '1к6'},
    {'text': ' и всё.'},
])
widget.pack()
for _ in range(8):
    root.update()
    time.sleep(0.02)
check('dice tag has underline',
      widget.tag_cget('dice:0', 'underline') in (True, '1', 1))
first = widget.plain_text()
widget._roll_dice(0)
for _ in range(5):
    root.update()
after_first = widget.plain_text()
check('roll appends result', after_first.startswith('Урон 1к6 (='))
second = after_first
widget._roll_dice(0)
for _ in range(5):
    root.update()
after_second = widget.plain_text()
check('repeat replaces previous result',
      after_second.count('(') == 1
      and after_second.startswith('Урон 1к6 (='))

# Критический d20 показывается в тех же скобках.
crit_widget = WrappedText(root, [{'text': 'Проверка к20'}])
crit_widget.pack()
for _ in range(8):
    root.update()
    time.sleep(0.02)
real_details = description_view.roll_dice_details
description_view.roll_dice_details = lambda info: {
    'total': 25, 'critical': True}
crit_widget._roll_dice(0)
for _ in range(5):
    root.update()
check('critical result rendered',
      crit_widget.plain_text() == 'Проверка к20 (=25 крит!)')
normal_widget = WrappedText(root, [{'text': 'Проверка к20'}])
description_view.roll_dice_details = lambda info: {
    'total': 19, 'critical': False}
normal_widget._roll_dice(0)
for _ in range(5):
    root.update()
check('normal d20 result has no crit mark',
      normal_widget.plain_text() == 'Проверка к20 (=19)')
description_view.roll_dice_details = real_details
crit_widget.destroy()
normal_widget.destroy()
root.destroy()

print('FAILURES', len(failures))
sys.exit(1 if failures else 0)
