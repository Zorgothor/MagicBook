"""Проверяет разбор версий и релизов GitHub для обновлений."""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
sys.path.insert(0, PROJECT)
sys.path.insert(0, os.path.join(PROJECT, 'common'))
sys.path.insert(0, os.path.join(PROJECT, 'sections', 'magic-book'))
sys.dont_write_bytecode = True

import updates

failures = []


def check(label, condition):
    print(('PASS ' if condition else 'FAIL ') + label)
    if not condition:
        failures.append(label)


check('semver numeric comparison', updates.is_newer('1.9.0', 'v1.10.0'))
check('same version is not newer', not updates.is_newer('3.4.0', 'v3.4.0'))
check('older version is not newer', not updates.is_newer('3.4.1', 'v3.4.0'))
check('short version parsed', updates.parse_version('3.4') == (3, 4, 0))
check('invalid version rejected', updates.parse_version('v3.beta') is None)
check('release notes stay short before marker',
      updates.release_notes('Коротко\n<!-- app-summary-end -->\nДлинно')
      == 'Коротко')
check('release notes fallback without marker',
      updates.release_notes('  Текст  ') == 'Текст')

payload = {
    'tag_name': 'v3.4.1',
    'name': 'MagicBook 3.4.1',
    'body': 'Исправлена проверка обновлений.',
    'html_url': 'https://github.com/Zorgothor/MagicBook/releases/tag/v3.4.1',
    'draft': False,
    'prerelease': False,
    'assets': [
        {'name': 'MagicBook.apk',
         'browser_download_url': 'https://example.com/MagicBook.apk'},
        {'name': 'MagicBook-Setup.exe',
         'browser_download_url': 'https://example.com/MagicBook-Setup.exe'},
    ],
}
release = updates.parse_release(payload)
check('release parsed', release is not None
      and release.version == (3, 4, 1)
      and release.body.startswith('Исправлена'))
check('windows asset selected',
      updates.pick_asset(release, 'windows').url.endswith('MagicBook-Setup.exe'))
check('android asset selected',
      updates.pick_asset(release, 'android').url.endswith('MagicBook.apk'))
check('draft release ignored', updates.parse_release(
    dict(payload, draft=True)) is None)
check('prerelease ignored', updates.parse_release(
    dict(payload, prerelease=True)) is None)
check('invalid release tag ignored', updates.parse_release(
    dict(payload, tag_name='latest')) is None)
check('missing platform asset detected', updates.pick_asset(
    updates.parse_release(dict(payload, assets=[])), 'windows') is None)

print('FAILURES', len(failures))
sys.exit(1 if failures else 0)
