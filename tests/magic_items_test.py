"""Проверяет раздел «Магические предметы» (API, парсинг, поиск/фильтры, карточка)."""

import html as html_module
import json
import os
import sys
import tempfile
import time
import tkinter as tk

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
for folder in (PROJECT,
               os.path.join(PROJECT, 'common'),
               os.path.join(PROJECT, 'sections', 'magic-book'),
               os.path.join(PROJECT, 'sections', 'bestiary'),
               os.path.join(PROJECT, 'sections', 'magic-items'),
               os.path.join(PROJECT, 'sections', 'dm-tools')):
    if folder not in sys.path:
        sys.path.insert(0, folder)
sys.dont_write_bytecode = True
os.environ['APPDATA'] = tempfile.mkdtemp(prefix='mbitems_')

import description
import magic_items_api as api
import magic_items_section as magic_items_section_module
import theme
from description_view import DescriptionView

failures = []


def check(label, condition):
    print(('PASS ' if condition else 'FAIL ') + label)
    if not condition:
        failures.append(label)


def pump(root, cycles=8, delay=0.03):
    for _ in range(cycles):
        root.update()
        time.sleep(delay)


def walk(widget):
    for child in widget.winfo_children():
        yield child
        yield from walk(child)


def labels(widget):
    result = []
    for child in walk(widget):
        if isinstance(child, tk.Label):
            try:
                result.append(str(child.cget('text')))
            except Exception:
                pass
    return result


def buttons(widget):
    result = []
    for child in walk(widget):
        if isinstance(child, tk.Button):
            try:
                result.append((str(child.cget('text')), child))
            except Exception:
                pass
    return result


# ---------- Офлайн-фикстуры dnd.su ----------

def option_json(items):
    groups = [{"title": "", "list": [
        {"title": title, "value": value} for value, title in items
    ]}]
    return html_module.escape(json.dumps(groups, ensure_ascii=False),
                              quote=True)


TYPE_OPTIONS = [
    ("1", "Чудесный предмет"),
    ("3", "Кольцо"),
    ("7", "Посох"),
]
QUALITY_OPTIONS = [
    ("1", "Необычный"),
    ("2", "Редкий"),
    ("4", "Легендарный"),
]
ATTUNEMENT_OPTIONS = [
    ("2", "Требуется настройка"),
    ("1", "Не требуется настройка"),
]

PAGE_HTML = (
    '<input name="type" data-list="%s" />'
    '<input name="quality" data-list="%s" />'
    '<input name="attunement" data-list="%s" />'
) % (option_json(TYPE_OPTIONS), option_json(QUALITY_OPTIONS),
     option_json(ATTUNEMENT_OPTIONS))

ITEM_ROWS = [
    ("10", "Кольцо защиты", "/items/10-ring-of-protection/", "к",
     {"type": ["3"], "quality": ["2"], "attunement": ["2"],
      "source": ["101"]}),
    ("11", "Сумка хранения", "/items/11-bag-of-holding/", "с",
     {"type": ["1"], "quality": ["1"], "attunement": ["1"],
      "source": ["101"]}),
    ("12", "Тёмный посох", "/items/12-dark-staff/", "т",
     {"type": ["7"], "quality": ["4"], "attunement": ["2"],
      "source": ["101"]}),
]


def build_fragment():
    chunks = []
    for item_id, name, link, letter, _codes in ITEM_ROWS:
        chunks.append(
            "<div class='col list-item__spell for_filter' "
            "data-search='%s' data-id='%s' data-letter='%s'>"
            "<a href='%s' class='list-item-wrapper'>"
            "<div class='list-item-title'>%s</div>"
            "</a></div>" % (name, item_id, letter, link, name)
        )
    filters = {item_id: codes
               for item_id, _name, _link, _letter, codes in ITEM_ROWS}
    return ("<div class='grid'>" + "".join(chunks)
            + "<script>window.filterItems = "
            + json.dumps(filters, ensure_ascii=False)
            + ";</script><script>console.log('piece');</script></div>")


LIST_HTML = build_fragment()

RING_BODY = (
    "<ul class=\"params card__article-body\">"
    "<li class='size-type-alignment'>Кольцо, редкое (требуется настройка)</li>"
    "<li class='price'><strong>Рекомендованная стоимость:</strong> "
    "501-5 000 зм</li>"
    "<li class=\"subsection desc\"><div itemprop=\"description\">"
    "<p>Вы получаете <strong>+1</strong> к КД.</p>"
    "<h4>Свойства</h4>"
    "<ul><li>Первый пункт</li><li>Второй пункт</li></ul>"
    "<table><tr class=\"table_header\"><td>Сила</td><td>Эффект</td></tr>"
    "<tr><td>1</td><td>Свет</td></tr></table>"
    "<p>См. <a href=\"/items/11-bag-of-holding/\">Сумка хранения</a> "
    "и <a href=\"/bestiary/70-manes/\">Мэйн</a>.</p>"
    "</div></li></ul>"
)

BAG_BODY = (
    "<ul class=\"params card__article-body\">"
    "<li class='size-type-alignment'>Чудесный предмет, необычный</li>"
    "<li class=\"subsection desc\"><div itemprop=\"description\">"
    "<p>Сумка внутри больше, чем снаружи.</p>"
    "</div></li></ul>"
)


def item_page(name, body):
    return (
        "<html><head><title>%s / Магические предметы D&D 5</title></head>"
        "<body><span data-copy=\"%s\">%s</span>"
        "<div class=\"card__body new-article\" itemprop=\"articleBody\">"
        "%s</div><div class=\"card__footer\"></div></body></html>"
    ) % (name, name, name, body)


RING_PAGE = item_page("Кольцо защиты [Ring of protection]", RING_BODY)
BAG_PAGE = item_page("Сумка хранения [Bag of holding]", BAG_BODY)

download_calls = []


def fake_download(url, timeout):
    download_calls.append(url)
    if url == api.ITEMS_PAGE_URL:
        return PAGE_HTML
    if url == api.ITEMS_LIST_URL:
        return LIST_HTML
    if "/items/10-" in url or url.endswith("/items/10/"):
        return RING_PAGE
    if "/items/11-" in url:
        return BAG_PAGE
    raise OSError("offline: " + url)


original_download = api._download
api._download = fake_download
try:
    # ---------- Каталог: разбор и кэш ----------
    ok, catalog = api.fetch_catalog()
    check('catalog fetched offline', ok and catalog is not None)
    check('catalog items count', len(catalog.items) == 3)
    check('catalog type order',
          catalog.type_order == ('Чудесный предмет', 'Кольцо', 'Посох'))
    check('catalog rarity order',
          catalog.rarity_order == ('Необычный', 'Редкий', 'Легендарный'))
    check('catalog attunement order',
          catalog.attunement_order == ('Требуется настройка',
                                       'Не требуется настройка'))
    check('catalog sorted alphabetically',
          [item.name for item in catalog.items]
          == ['Кольцо защиты', 'Сумка хранения', 'Тёмный посох'])
    ring = catalog.items[0]
    check('item parsed fields',
          ring.id == '10' and ring.link == '/items/10-ring-of-protection/'
          and ring.letter == 'к' and ring.types == ('Кольцо',)
          and ring.rarities == ('Редкий',)
          and ring.attunements == ('Требуется настройка',)
          and ring.requires_attunement)
    check('item without attunement',
          catalog.items[1].requires_attunement is False
          and catalog.items[1].attunements == ('Не требуется настройка',))

    api._cache = None
    api._by_id = {}
    api._details_cache.clear()
    download_calls.clear()
    ok1, loaded1 = api.get_catalog()
    ok2, loaded2 = api.get_catalog()
    check('catalog cached in memory',
          ok1 and ok2 and loaded1 is loaded2 and len(download_calls) == 2)

    def broken_download(url, timeout):
        raise OSError("offline")

    api._download = broken_download
    ok3, fallback = api.get_catalog(force=True)
    check('catalog keeps last good snapshot on error',
          ok3 is False and fallback is loaded1)
    api._cache = None
    api._by_id = {}
    ok4, none_data = api.get_catalog(force=True)
    check('catalog reports error without cache',
          ok4 is False and none_data is None)
    api._download = fake_download
    api._remember_catalog(loaded1)

    # ---------- Устойчивый id и получение предмета ----------
    for raw, expected in (
            ('10', '10'),
            ('/items/10-ring-of-protection/', '10'),
            ('https://dnd.su/items/10-ring-of-protection/', '10'),
            ('10-ring-of-protection', '10'),
            ('', ''),
            ('нет id', ''),
    ):
        check('normalize_item_id(%r)' % raw,
              api.normalize_item_id(raw) == expected)
    check('get_item by id', api.get_item('10') == ring)
    check('get_item by link',
          api.get_item('/items/10-ring-of-protection/') == ring)
    check('get_item by full url',
          api.get_item('https://dnd.su/items/10-ring-of-protection/') == ring)
    check('get_item unknown returns none', api.get_item('99999') is None)

    # ---------- Описание предмета и кэш ----------
    download_calls.clear()
    ok, details = api.get_item_details('10')
    check('item details fetched', ok and details is not None)
    check('item details name and blocks',
          details['name'].startswith('Кольцо защиты')
          and details['id'] == '10' and details['blocks'])
    text = description.blocks_to_text(details['blocks'])
    check('details keep type, rarity, attunement',
          'Кольцо, редкое (требуется настройка)' in text)
    check('details keep price param',
          'Рекомендованная стоимость:' in text and '501-5 000' in text)
    check('details keep heading, list and table',
          'Свойства' in text and 'Первый пункт' in text
          and 'Сила | Эффект' in text and '1 | Свет' in text)
    item_runs = []
    creature_runs = []
    for block in details['blocks']:
        runs = list(block.get('runs') or [])
        runs += list(block.get('label') or []) + list(block.get('value') or [])
        for run in runs:
            if run.get('item'):
                item_runs.append(run)
            if run.get('creature'):
                creature_runs.append(run)
    check('details parse item link',
          any(run['item'] == '/items/11-bag-of-holding/'
              for run in item_runs))
    check('details parse creature link',
          any(run['creature'] == '/bestiary/70-manes/'
              for run in creature_runs))
    download_count = len(download_calls)
    ok_again, details_again = api.get_item_details('10')
    check('item details reused from cache',
          ok_again and details_again is details
          and len(download_calls) == download_count)
    check('cached item details readable',
          api.get_cached_item_details('10') is details)

    ok_bad, bad_details = api.get_item_details('99999')
    check('unknown item details fail gracefully',
          ok_bad is False and bad_details is None)

    # ---------- Ссылки на предметы в общем парсере ----------
    check('item_path relative',
          description.item_path('/items/10-ring-of-protection/')
          == '/items/10-ring-of-protection/')
    check('item_path absolute',
          description.item_path(
              'https://dnd.su/items/10-ring-of-protection/')
          == '/items/10-ring-of-protection/')
    check('item_path foreign host rejected',
          description.item_path('https://example.com/items/10-x/') == '')
    check('item_path with query rejected',
          description.item_path('/items/10-x/?a=1') == '')
    check('item_path adds slash',
          description.item_path('/items/10-ring-of-protection')
          == '/items/10-ring-of-protection/')

    parsed_blocks = description.blocks_from_html(
        '<div itemprop="description"><p><a href="/items/11-bag-of-holding/">'
        'Сумка</a></p></div>')
    parsed_runs = parsed_blocks[0]['runs']
    check('html parser marks item run',
          parsed_runs[0].get('item') == '/items/11-bag-of-holding/')
    sanitized = description.sanitize_blocks(parsed_blocks)
    check('sanitize keeps item run',
          sanitized[0]['runs'][0].get('item') == '/items/11-bag-of-holding/')
    check('dice split keeps item run intact',
          not any(run.get('dice') for run in description.split_dice_runs(
              [{'text': '1к6', 'item': '/items/11-bag-of-holding/'}])))

    # ---------- Отрисовка ссылки на предмет в DescriptionView ----------
    ui_root = tk.Tk()
    ui_root.withdraw()
    theme.configure_root(ui_root)
    clicked = []
    view = DescriptionView(ui_root)
    view.set_item_handler(lambda path, name="": clicked.append((path, name)))
    view.pack(fill="both", expand=True)
    view.set_blocks("Кольцо", parsed_blocks)
    pump(ui_root)
    wrapped = [w for w in walk(view) if hasattr(w, '_item_tags')]
    tagged = [w for w in wrapped
              if 'item:/items/11-bag-of-holding/' in w.tag_names()]
    check('DescriptionView builds item link tag', bool(tagged))
    if tagged:
        widget = tagged[0]
        check('item tag underlined and accented',
              str(widget.tag_cget('item:/items/11-bag-of-holding/',
                                  'underline')) == '1'
              and str(widget.tag_cget('item:/items/11-bag-of-holding/',
                                      'foreground')) == theme.ACCENT)
        widget._click_item('/items/11-bag-of-holding/', 'Сумка')
        check('item link click calls handler',
              clicked == [('/items/11-bag-of-holding/', 'Сумка')])
    view.destroy()
    ui_root.destroy()

    # ---------- UI раздела: каталог, поиск, фильтры ----------
    item_by_id = {item.id: item for item in loaded1.items}

    def fake_get_item(identifier):
        item_id = api.normalize_item_id(identifier)
        if item_id in item_by_id:
            return item_by_id[item_id]
        return None

    details_by_id = {
        '10': details,
        '11': {'id': '11', 'name': 'Сумка хранения [Bag of holding]',
               'link': '/items/11-bag-of-holding/',
               'blocks': description.blocks_from_html(BAG_BODY)},
    }

    def fake_get_cached_details(identifier):
        item_id = api.normalize_item_id(identifier)
        return details_by_id.get(item_id)

    def fake_get_details(identifier, timeout=20):
        item_id = api.normalize_item_id(identifier)
        value = details_by_id.get(item_id)
        if value is None:
            return False, None
        return True, value

    api.get_catalog = lambda force=False: (True, loaded1)
    api.get_item = fake_get_item
    api.get_cached_item_details = fake_get_cached_details
    api.get_item_details = fake_get_details

    root = tk.Tk()
    root.geometry('1120x760')
    section_cover = magic_items_section_module.build(root)
    section_cover.pack(fill="both", expand=True)
    section = section_cover.magic_items_section
    pump(root)
    check('section title rendered',
          'Магические предметы' in labels(section.cover))
    check('catalog tree has all rows', len(section.tree.get_children()) == 3)
    check('count label shows total',
          section.count_var.get() == 'Предметов: 3')
    row_values = [section.tree.item(row, 'values')
                  for row in section.tree.get_children()]
    check('catalog rows show type, rarity, attunement',
          any(values[0] == 'Кольцо защиты' and values[1] == 'Кольцо'
              and values[2] == 'Редкий' and values[3] == 'Требуется'
              for values in row_values)
          and any(values[0] == 'Сумка хранения' and values[3] == '—'
                  for values in row_values))
    check('three filters created',
          set(section.filters.keys()) == {'type', 'rarity', 'attunement'})

    # Поиск с кириллицей и ё.
    section.search_var.set('сумка')
    pump(root, 2)
    check('search by name works',
          [item.name for item in section.filtered] == ['Сумка хранения'])
    check('search updates count',
          section.count_var.get() == 'Предметов: 1')
    section.search_var.set('темный')
    pump(root, 2)
    check('search handles yo letter',
          [item.name for item in section.filtered] == ['Тёмный посох'])
    section.search_var.set('')

    # Фильтры по одному и вместе с поиском.
    section.filters['type'].set_selected({'Кольцо'})
    section._apply_filters()
    check('filter by type',
          [item.name for item in section.filtered] == ['Кольцо защиты'])
    section.filters['type'].set_selected({'Кольцо', 'Посох'})
    section._apply_filters()
    check('filter supports multiple values',
          set(item.name for item in section.filtered)
          == {'Кольцо защиты', 'Тёмный посох'})
    section.filters['rarity'].set_selected({'Легендарный'})
    section._apply_filters()
    check('filters combine',
          [item.name for item in section.filtered] == ['Тёмный посох'])
    section.filters['attunement'].set_selected({'Не требуется настройка'})
    section._apply_filters()
    check('combined filters can yield nothing',
          section.filtered == []
          and section.message.cget('text') == 'Ничего не найдено')

    # Сброс фильтров.
    reset = next(button for text, button in buttons(section.cover)
                 if text == 'Сбросить')
    reset.invoke()
    pump(root, 2)
    check('reset clears filters and search',
          len(section.filtered) == 3
          and all(not value.selected
                  for value in section.filters.values())
          and section.search_var.get() == '')

    # Поиск + фильтр одновременно.
    section.filters['attunement'].set_selected({'Требуется настройка'})
    section._apply_filters()
    section.search_var.set('посох')
    pump(root, 2)
    check('search combines with filter',
          [item.name for item in section.filtered] == ['Тёмный посох'])

    # Сворачивание/разворачивание сохраняет выбранные значения.
    filters_frame = section.filters['type'].button.master.master
    toggle = next(button for text, button in buttons(section.cover)
                  if text == 'Свернуть')
    toggle.invoke()
    pump(root, 2)
    check('filters panel collapses and keeps values',
          section.filters_collapsed
          and not filters_frame.winfo_manager()
          and section.filters['attunement'].selected
          == {'Требуется настройка'})
    toggle = next(button for text, button in buttons(section.cover)
                  if text == 'Показать')
    toggle.invoke()
    pump(root, 2)
    check('filters panel expands and keeps values',
          not section.filters_collapsed
          and bool(filters_frame.winfo_manager())
          and section.filters['attunement'].selected
          == {'Требуется настройка'})
    section.search_var.set('')
    section.filters['attunement'].clear(notify=False)
    section._apply_filters()

    # Открытие карточки предмета по строке каталога.
    ring_row = next(row for row, item in section._row_map.items()
                    if item.id == '10')
    section._open_row(ring_row)
    pump(root, 12)
    tops = [w for w in walk(root) if isinstance(w, tk.Toplevel)]
    item_window = next(
        (w for w in tops if 'Кольцо защиты' in str(w.title())), None)
    check('clicking item opens full card', item_window is not None)
    if item_window is not None:
        texts = labels(item_window)
        check('card shows type, rarity and attunement',
              any('Кольцо' in text and 'Редкий' in text
                  and 'Требуется настройка' in text for text in texts))
        view_text = item_window.view.get_plain_text()
        check('card shows full formatted description',
              'Кольцо, редкое (требуется настройка)' in view_text
              and '+1' in view_text and 'Свойства' in view_text
              and 'Первый пункт' in view_text
              and 'Сила | Эффект' in view_text)
        # Клик по ссылке на другой предмет открывает его карточку.
        item_window._open_item_link('/items/11-bag-of-holding/', 'Сумка')
        pump(root, 12)
        tops = [w for w in walk(root) if isinstance(w, tk.Toplevel)]
        bag_window = next(
            (w for w in tops if 'Сумка хранения' in str(w.title())), None)
        check('item link opens linked item by id', bag_window is not None)
        if bag_window is not None:
            bag_window.close()
        item_window.close()
    pump(root, 3)
    section_cover.destroy()
    root.destroy()

    # ---------- Состояния загрузки и ошибки ----------
    api.get_catalog = lambda force=False: (False, None)
    root2 = tk.Tk()
    root2.geometry('1120x760')
    error_cover = magic_items_section_module.build(root2)
    error_section = error_cover.magic_items_section
    error_cover.pack(fill="both", expand=True)
    pump(root2, 8)
    check('error state shown',
          error_section.status_var.get() == api.CONNECTION_ERROR_TEXT
          and 'Не удалось загрузить' in error_section.message.cget('text'))
    error_cover.destroy()
    root2.destroy()

    api.get_catalog = lambda force=False: (False, loaded1)
    root3 = tk.Tk()
    root3.geometry('1120x760')
    cached_cover = magic_items_section_module.build(root3)
    cached_section = cached_cover.magic_items_section
    cached_cover.pack(fill="both", expand=True)
    pump(root3, 8)
    check('cached catalog still shown on refresh error',
          len(cached_section.filtered) == 3
          and cached_section.status_var.get() == api.CONNECTION_ERROR_TEXT)
    cached_cover.destroy()
    root3.destroy()

    # ---------- Оболочка приложения: вкладка и открытие по id ----------
    import bestiary_section
    import ui
    bestiary_section.bestiary_api.get_bestiary = lambda force=False: (False, None)
    ui.check_internet = lambda timeout=5.0: False
    ui.fetch_spells = lambda timeout=20: (False, [])
    api.get_catalog = lambda force=False: (True, loaded1)
    import main as shell_main
    root4 = tk.Tk()
    root4.geometry('1120x760')
    app = shell_main.AppShell(root4)
    pump(root4)
    check('magic items tab present in shell',
          'Магические предметы' in labels(root4))
    app.show('magic-items')
    pump(root4, 8)
    check('magic items section opens',
          app.current == 'magic-items'
          and app._magic_items_controller() is not None)
    app.open_magic_item('10')
    pump(root4, 12)
    tops = [w for w in walk(root4) if isinstance(w, tk.Toplevel)]
    shell_window = next(
        (w for w in tops if 'Кольцо защиты' in str(w.title())), None)
    check('shell opens item card by stable id', shell_window is not None)
    if shell_window is not None:
        shell_window.close()
    root4.destroy()
finally:
    api._download = original_download

print('FAILURES', len(failures))
sys.exit(1 if failures else 0)
