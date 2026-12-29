"""Запускает набор автотестов ПК-версии по очереди."""

import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TESTS = ['sections_test.py', 'scenes_test.py', 'updates_test.py',
         'search_test.py', 'bestiary_search_test.py', 'initiative_test.py',
         'initiative_panel_test.py', 'header_version_test.py',
         'dice_test.py', 'offline_creature_test.py',
         'common_layer_test.py', 'domain_units_test.py',
         'cross_section_test.py', 'magic_items_test.py',
         'character_items_test.py', 'item_charges_test.py',
         'magic_items_live_test.py',
         'bestiary_test.py',
         'creature_test.py', 'storage_test.py', 'ui_search_test.py',
         'refresh_test.py', 'wheel_test.py', 'ui_smoke.py']

failed = []
for name in TESTS:
    print('=' * 60, flush=True)
    print('RUN', name, flush=True)
    result = subprocess.run([sys.executable, os.path.join(HERE, name)])
    if result.returncode != 0:
        failed.append(name)

print('=' * 60)
print('PASSED', len(TESTS) - len(failed), 'OF', len(TESTS))
if failed:
    print('FAILED', ', '.join(failed))
raise SystemExit(1 if failed else 0)
