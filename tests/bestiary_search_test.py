"""Проверяет поиск по словам названия в Бестиарии."""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
sys.path.insert(0, PROJECT)
sys.path.insert(0, os.path.join(PROJECT, 'common'))
sys.path.insert(0, os.path.join(PROJECT, 'sections', 'bestiary'))
sys.dont_write_bytecode = True

from bestiary_api import matches_name

failures = []


def check(label, condition):
    print(('PASS ' if condition else 'FAIL ') + label)
    if not condition:
        failures.append(label)


check('bestiary finds last word',
      matches_name('Древний Красный Дракон', 'дракон'))
check('bestiary finds first word',
      matches_name('Древний Красный Дракон', 'древний'))
check('bestiary finds middle word',
      matches_name('Древний Красный Дракон', 'красный'))
check('bestiary finds several words any order',
      matches_name('Древний Красный Дракон', 'дракон красный'))
check('bestiary requires all words',
      not matches_name('Древний Красный Дракон', 'красный гоблин'))
check('bestiary ignores case',
      matches_name('Древний Красный Дракон', 'ДРАКОН'))
check('bestiary ignores yo',
      matches_name('Тёмный эльф', 'темный'))
check('bestiary empty query matches',
      matches_name('Древний Красный Дракон', '   '))

print('FAILURES', len(failures))
sys.exit(1 if failures else 0)
