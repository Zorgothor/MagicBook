"""Проверяет поиск по словам названия в Книге заклинаний."""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
sys.path.insert(0, PROJECT)
sys.path.insert(0, os.path.join(PROJECT, 'sections', 'magic-book'))
sys.dont_write_bytecode = True

from spells import Spell, search_spells

failures = []


def check(label, condition):
    print(('PASS ' if condition else 'FAIL ') + label)
    if not condition:
        failures.append(label)


spells = [
    Spell(1, 'Огненный шар', 3),
    Spell(2, 'Древний Красный Дракон', 8),
    Spell(3, 'Огненный меч', 2),
]


def names(query):
    return [spell.name for spell in search_spells(spells, query)]


check('search finds last word', names('шар') == ['Огненный шар'])
check('search finds first word', names('огненный') == [
    'Огненный меч', 'Огненный шар'])
check('search finds full name', names('Огненный шар') == ['Огненный шар'])
check('search finds middle word', names('красный') == [
    'Древний Красный Дракон'])
check('search finds multiple words any order', names('дракон красный')
      == ['Древний Красный Дракон'])
check('search requires all words', names('огненный дракон') == [])
check('search is case insensitive', names('ОГНЕННЫЙ ШАР') == ['Огненный шар'])

print('FAILURES', len(failures))
sys.exit(1 if failures else 0)
