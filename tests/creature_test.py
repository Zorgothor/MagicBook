"""Проверяет призыв существ: разбор, хранение и окно с характеристиками."""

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
sys.dont_write_bytecode = True

TEMP = tempfile.mkdtemp(prefix='mbcreature_')
os.environ['APPDATA'] = TEMP

import characters
import theme
from characters import CharacterManager
from description import (
    blocks_from_creature_html,
    blocks_from_html,
    blocks_to_text,
    creature_links,
    creature_path,
    spell_path,
    sanitize_blocks,
    stored_value,
)
from spells import Spell

failures = []


def check(label, condition):
    print(('PASS ' if condition else 'FAIL ') + label)
    if not condition:
        failures.append(label)


def esc(value):
    return str(value).encode('unicode_escape').decode()


WEB = (
    '<span data-copy="Мэйн [Manes]">Мэйн [Manes]</span>'
)
CREATURE_PAGE = (
    '<ul class="params card__article-body">'
    "<li class='size-type-alignment'>Маленькое Исчадие (демон), хаотично-злое"
    "<sup><span tooltip-for='size.small' class='no-decor'>?</span></sup></li>"
    "<li class=''><strong>Класс Доспеха</strong> 9</li>"
    "<li class='abilities'>"
    "<div class='stat'><div>Сил</div><div>10 (+0)</div></div>"
    "<div class='stat'><div>Лов</div><div>9 (-1)</div></div>"
    "<div class='stat'><div>Тел</div><div>13 (+1)</div></div>"
    "<div class='stat'><div>Инт</div><div>3 (-4)</div></div>"
    "<div class='stat'><div>Мдр</div><div>8 (-1)</div></div>"
    "<div class='stat'><div>Хар</div><div>4 (-3)</div></div>"
    "</li>"
    "<li class='subsection desc'><h3 class='subsection-title'>Действия</h3>"
    "<div><p><strong>Когти.</strong> Рукопашная атака: +2 к попаданию.</p></div></li>"
    "</ul>"
)

# ---------- Ссылки на существ ----------

check('relative creature link', creature_path('/bestiary/70-manes/')
      == '/bestiary/70-manes/')
check('absolute creature link',
      creature_path('https://dnd.su/bestiary/66-dretch/') == '/bestiary/66-dretch/')
check('homebrew creature link',
      creature_path('https://5e14.dnd.su/homebrew/bestiary/8401-reaper_spirit/')
      == '/homebrew/bestiary/8401-reaper_spirit/')
check('filter link ignored',
      creature_path('/bestiary/?search=&kind=демон') == '')
check('foreign host ignored',
      creature_path('https://example.com/bestiary/70-manes/') == '')
check('spell link ignored', creature_path('/spells/205-fireball/') == '')
check('relative spell link', spell_path('/spells/353-darkness/')
      == '/spells/353-darkness/')
check('absolute spell link', spell_path('https://dnd.su/spells/353-darkness/')
      == '/spells/353-darkness/')

SPELL_HTML = (
    '<div itemprop="description"><p>Вы призываете '
    '<a href="/bestiary/70-manes/">мэйнов [manes]</a> и '
    '<a href="https://dnd.su/bestiary/66-dretch/">дретчей [dretch]</a>. '
    'Ещё <a href="/bestiary/?search=демон">фильтр демонов</a> и '
    '<a href="/spells/353-darkness/">тьма [darkness]</a>.</p></div>'
)
spell_blocks = blocks_from_html(SPELL_HTML)
links = creature_links(spell_blocks)
check('spell keeps creature runs',
      list(links.keys()) == ['/bestiary/70-manes/', '/bestiary/66-dretch/'])
check('spell creature text', esc(links.get('/bestiary/70-manes/'))
      == esc('мэйнов [manes]'))
check('filter link has no creature', 'демон' in blocks_to_text(spell_blocks))
spell_runs = [run for block in spell_blocks for run in block.get('runs') or []
              if run.get('spell')]
check('spell link preserved', any(
    run.get('spell') == '/spells/353-darkness/' for run in spell_runs))

stored = stored_value(spell_blocks)
roundtrip = sanitize_blocks(stored.get('blocks'))
check('stored creature preserved',
      list(creature_links(roundtrip).keys())
      == ['/bestiary/70-manes/', '/bestiary/66-dretch/'])
check('stored spell preserved', any(
    run.get('spell') == '/spells/353-darkness/'
    for block in roundtrip for run in block.get('runs') or []))

# ---------- Страница существа ----------

creature_blocks = blocks_from_creature_html(CREATURE_PAGE)
creature_text = blocks_to_text(creature_blocks)
check('creature size line', 'Маленькое Исчадие' in creature_text)
check('creature tooltip dropped', '?' not in creature_text.split('\n')[0])
check('creature armor line', 'Класс Доспеха 9' in creature_text)
check('creature ability table', 'Сил | Лов | Тел | Инт | Мдр | Хар' in creature_text
      and '10 (+0) | 9 (-1) | 13 (+1) | 3 (-4) | 8 (-1) | 4 (-3)' in creature_text)
check('creature section heading', '\nДействия' in creature_text)
check('creature attack paragraph', 'Когти.' in creature_text)

VARIANT_PAGE = (
    "<ul class='params card__article-body'>"
    "<li class='size-type-alignment'>Большое Исчадие (демон), хаотично-злое</li>"
    "<li class='subsection desc'><div class='additionalInfo'>"
    "<h3 class='smallSectionTitle'>ВАРИАНТ: ПРИЗЫВ ДЕМОНА</h3>"
    "<p>У некоторых демонов может быть действие, позволяющее им "
    "призывать других демонов.</p>"
    "<p>Призыв демона (1/день). Барлгура получает 30% шанс призыва.</p>"
    "<span>Призванный демон появляется в свободном пространстве в пределах "
    "60 футов от призывателя</span>"
    "<span style='font-size: 15px;'> и действует как его союзник, пока "
    "призыватель не отпустит.</span>"
    "</div></li></ul>"
)
variant_blocks = blocks_from_creature_html(VARIANT_PAGE)
variant_text = blocks_to_text(variant_blocks).replace('\n', ' ')
check('variant heading kept', 'ВАРИАНТ: ПРИЗЫВ ДЕМОНА' in variant_text)
check('variant tail span kept', 'призыватель не отпустит.' in variant_text)
check('variant tail paragraph complete',
      'Призванный демон появляется в свободном пространстве в пределах '
      '60 футов от призывателя и действует как его союзник, пока '
      'призыватель не отпустит.' in variant_text)

SHY_PAGE = (
    "<ul class='params card__article-body'>"
    "<li class='size-type-alignment'>Средний Гуманоид</li>"
    "<li class='subsection desc'><h3 class='subsection-title'>Описание</h3><div>"
    "<p>Большинство культистов воздуха ненавидят жре&shy;цов.</p>"
    "</div></li></ul>"
)
shy_text = blocks_to_text(blocks_from_creature_html(SHY_PAGE))
check('soft hyphen joined',
      'жрецов' in shy_text and '\u00ad' not in shy_text)

# ---------- Хранилище ----------

manager = CharacterManager()
manager.create_character('Книжник')
spell = Spell(2202, 'Призыв низших демонов', 3, False,
              link='/spells/2202-summon-lesser-demons/')
manager.add_spell('Книжник', spell)
manager.set_description(spell, spell_blocks)
manager.set_creature('/bestiary/70-manes/', 'Мэйн [Manes]', creature_blocks)
manager.save()

check('creature saved', manager.has_creature('/bestiary/70-manes/'))
check('creature name', manager.get_creature('/bestiary/70-manes/')['name']
      == 'Мэйн [Manes]')
check('invalid creature path ignored',
      manager.set_creature('/spells/1-x/', 'Нет', creature_blocks) is None
      and len(manager.creatures) == 1)

reloaded = CharacterManager()
check('creature loaded', reloaded.has_creature('/bestiary/70-manes/'))
check('creature blocks loaded',
      'Класс Доспеха 9' in blocks_to_text(
          reloaded.get_creature('/bestiary/70-manes/')['blocks']))

surviving_spell = reloaded.get_spells('Книжник')[0]
reloaded.delete_spell('Книжник', surviving_spell)
reloaded.save()
check('creature pruned with last owner', not reloaded.has_creature('/bestiary/70-manes/'))

# ---------- Окно на ПК ----------

import ui

ui.check_internet = lambda timeout=5.0: False
ui.fetch_spells = lambda timeout=20: (False, [])

manager = CharacterManager()
manager.create_character('Книжник')
manager.add_spell('Книжник', spell)
manager.set_description(spell, spell_blocks)
manager.set_creature('/bestiary/70-manes/', 'Мэйн [Manes]', creature_blocks)
manager.save()

root = tk.Tk()
root.geometry('1100x760')
app = ui.MagicBookApp(root)
for _ in range(5):
    root.update()
    time.sleep(0.03)

app._open_character('Книжник')
for _ in range(6):
    root.update()
    time.sleep(0.03)
stored_spell = app.manager.get_spells('Книжник')[0]
app._select_saved_spell(stored_spell)
for _ in range(6):
    root.update()
    time.sleep(0.03)


def walk(widget):
    for child in widget.winfo_children():
        yield child
        yield from walk(child)


def find_texts(widget):
    from description_view import WrappedText
    return [w for w in walk(widget) if isinstance(w, WrappedText)]


texts = find_texts(app.description_view)
tagged = [t for t in texts if 'creature:/bestiary/70-manes/' in t.tag_names()]
check('creature name underlined', bool(tagged))
if tagged:
    widget = tagged[0]
    check('creature tag accented',
          str(widget.tag_cget('creature:/bestiary/70-manes/', 'foreground'))
          == theme.ACCENT)
    check('creature tag underlined',
          str(widget.tag_cget('creature:/bestiary/70-manes/', 'underline')) == '1')
    ranges = widget.tag_ranges('creature:/bestiary/70-manes/')
    check('creature tag covers text', bool(ranges)
          and 'мэйнов' in widget.get(ranges[0], ranges[1]).lower())
    if ranges:
        bbox = widget.bbox(ranges[0])
        if bbox:
            x, y = bbox[0] + 2, bbox[1] + 2
            widget.event_generate('<Motion>', x=x, y=y)
            root.update()
            widget.event_generate('<ButtonPress-1>', x=x, y=y)
            widget.event_generate('<ButtonRelease-1>', x=x, y=y)
            for _ in range(6):
                root.update()
                time.sleep(0.03)
        else:
            check('creature tag has bbox', False)

tops = [w for w in root.winfo_children() if isinstance(w, tk.Toplevel)]
check('creature window opened', len(tops) == 1)
if tops:
    top = tops[0]
    check('creature window title', str(top.title()) == 'Мэйн [Manes]')
    window_text = '\n'.join(blocks_to_text([b]) for b in []) if False else ''
    from description_view import DescriptionView
    views = [w for w in walk(top) if isinstance(w, DescriptionView)]
    content = views[0].get_plain_text() if views else ''
    check('creature window has stats', 'Класс Доспеха 9' in content)
    check('creature window has actions', 'Действия' in content
          and 'Когти.' in content)
    close = None
    for child in walk(top):
        if isinstance(child, tk.Button):
            try:
                if str(child.cget('text')).strip() == '✕':
                    close = child
                    break
            except Exception:
                pass
    check('creature window close button', close is not None)
    if close is not None:
        close.invoke()
        for _ in range(4):
            root.update()
            time.sleep(0.03)
        alive = [w for w in root.winfo_children() if isinstance(w, tk.Toplevel)]
        check('creature window closed', not alive)

# ---------- Дозагрузка отсутствующего существа ----------

FETCHED = {'name': 'Дретч [Dretch]', 'link': '/bestiary/66-dretch/',
           'blocks': creature_blocks}
ui.fetch_creature = lambda path, timeout=20: (True, dict(FETCHED))
app._open_creature('/bestiary/66-dretch/')
for _ in range(30):
    root.update()
    time.sleep(0.03)
tops = [w for w in root.winfo_children() if isinstance(w, tk.Toplevel)]
check('missing creature window opened', len(tops) == 1)
if tops:
    top = tops[0]
    check('missing creature fetched', app.manager.has_creature('/bestiary/66-dretch/'))
    check('missing creature title', str(top.title()) == 'Дретч [Dretch]')
    app._close_creature('/bestiary/66-dretch/')
    for _ in range(3):
        root.update()
        time.sleep(0.03)
check('missing creature closed', not [w for w in root.winfo_children()
                                      if isinstance(w, tk.Toplevel)])

# ---------- Автодогрузка при старте ----------

app.manager.creatures.clear()
ui.fetch_spell_description = lambda link, timeout=20: (True, spell_blocks)
ui.fetch_creature = lambda path, timeout=20: (
    True, {'name': 'Мэйн [Manes]', 'link': path, 'blocks': creature_blocks}
)
app.online = True
app._refresh_started = False
app._refresh_saved_descriptions()
for _ in range(40):
    root.update()
    time.sleep(0.05)
check('startup refresh loads creature',
      app.manager.has_creature('/bestiary/70-manes/'))
check('startup creature saved to disk',
      CharacterManager().has_creature('/bestiary/70-manes/'))

root.destroy()
print('TEMP', TEMP)
print('FAILURES', len(failures))
sys.exit(1 if failures else 0)
