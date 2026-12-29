# Архитектура MagicBook

## Корень проекта

- `main.py` — точка входа Windows-версии: окно, шапка, переключение разделов.
- `common/` — общие модули, не зависящие от конкретного раздела.
- `sections/` — разделы приложения.
- `assets/` — общие ресурсы: шрифты.
- `android/` — исходники Android-версии.
- `tools/` — скрипты сборки.
- `tests/` — автотесты Windows и Android.
- `MagicBook.exe`, `MagicBook.apk` — готовые сборки.

## Windows

```text
common/                  # общий слой: инфраструктура и переиспользуемые виджеты
  design/
    tokens.py            цвета, шрифты, DPI, иконки
    widgets.py           рамки книги, кнопки, карточки, поля
    dialogs.py           подтверждения, ввод, настройки
    motion.py            короткие переходы
  theme.py               единая точка импорта дизайна
  icons.py               векторные иконки (PNG)
  links.py               проверки ссылок dnd.su
  net.py                 общий HTTP-клиент к dnd.su (download, USER_AGENT, ошибка)
  dnd_parsing.py         общий разбор HTML dnd.su (опции фильтров, filterItems, статья)
  text_search.py         общий поиск и сортировка по названиям
  item_charges.py        определение зарядов магических предметов по описанию
  multi_filter.py        общий выпадающий фильтр с множественным выбором
  description.py         разбор описаний в блоки + интерактивные броски костей
  description_view.py    отображение блоков описания (общий виджет)
  description_window.py  окно описания заклинания по ссылке
  creature_window.py     единая карточка существа (общий виджет)
  creature_names.py      нормализация имён существ боевых сцен
  updates.py             проверка GitHub и окно обновления
  version.py

sections/magic-book/     # Книга заклинаний
  ui.py                  общая оболочка книги и работа с описаниями
  shelf.py               полка героев
  character_screen.py    экран персонажа, фильтры, список заклинаний
  character_items.py     магические предметы в листе персонажа
  spell_search.py        общий поиск и добавление заклинаний
  characters.py          хранение персонажей, заклинаний, предметов и сцен
  spells.py              модель и фильтрация заклинаний
  dnd_api.py             клиент dnd.su: заклинания и существа (переиспользуется)
  ui_constants.py        тексты состояний

sections/bestiary/       # Бестиарий
  bestiary_section.py    экран Бестиария
  filters.py             реэкспорт общего MultiFilter
  bestiary_api.py        каталог существ dnd.su
  bestiary_links.py      разбор ссылок dnd.su

sections/magic-items/    # Магические предметы
  magic_items_section.py каталог предметов, поиск и фильтры
  magic_items_api.py     загрузка каталога/описаний, кэш, get_item(id)
  magic_item_window.py   карточка предмета (полное описание)

sections/dm-tools/       # Инструменты Мастера
  dm_tools_section.py    оболочка раздела
  scene_model.py         модель сцены и инициативы
  scene_screen.py        список сцен и экран сцены
  initiative.py          панель инициативы
  scene_dialogs.py       диалоги сцен
  health.py              здоровье существ
```

### Переиспользование сервисов (Single Source of Truth)

- `common/net.py` — единственная точка сетевых запросов к dnd.su. Её используют
  `dnd_api.py` (заклинания), `bestiary_api.py` (бестиарий) и
  `magic_items_api.py` (магические предметы).
- `common/dnd_parsing.py` — общий разбор HTML dnd.su (опции фильтров,
  `filterItems`, тело статьи, имя); используется клиентами всех трёх каталогов.
- `common/description.py` — единственный парсер описаний и бросков костей;
  используется заклинаниями, бестиарием, магическими предметами и боевыми сценами.
- `common/description_view.py` и `common/creature_window.py` — единые виджеты
  отображения описания и карточки существа для всех разделов.
- `common/multi_filter.py` — общий выпадающий фильтр с чекбоксами (Бестиарий и
  Магические предметы).
- `common/text_search.py` — общий поиск по названиям (Бестиарий, Магические
  предметы).
- `dnd_api.fetch_creature()` — единственный источник загрузки статблоков;
  `bestiary_api.fetch_creature_details()` делегирует ему.
- `common/links.py` — единственная реализация `is_bestiary_filter_href`;
  `bestiary_links.py` переиспользует её.
- `common/creature_names.py` — единственная нормализация имени существа
  (снятие «№ N»); используется хранилищем и моделью сцены.
- Магические предметы: устойчивый id dnd.su (числовой) + `get_item(id)` /
  `get_item_details(id)` с кэшем и `AppShell.open_magic_item(id)` для открытия
  карточки из других разделов.
- Экземпляры предметов у персонажей (`CharacterItem`: собственный id, item_id,
  character_id, number, а также charges_enabled/charges_manual/charges_current/
  charges_max/charges_max_manual) хранятся в записи персонажа в
  `characters.json`; описания
  предметов и результат парсера зарядов — в общем кэше верхнего уровня
  `magic_items` (не в экземпляре). Кнопки «+» и «Выдать персонажу» вызывают
  единый обработчик выдачи; персональный список и общий каталог обновляются
  без перезапуска.
- `common/item_charges.py` — общий парсер зарядов по блокам описания предмета;
  в Android его зеркалирует `ItemCharges.java`. Парсер только помогает
  определить наличие/максимум, а ручное включение и отключение счётчика
  (`charges_manual`) хранится у конкретного экземпляра и не перетирается
  повторным разбором описания.

## Android

```text
android/app/src/main/java/com/magicbook/app/
  MainActivity.java         точка входа, навигация и общая оболочка
  BookScreen.java           полка героев и лист персонажа
  SearchScreen.java         поиск и добавление заклинаний
  SceneIntegration.java     сцены: выбор, HP и загрузка существ
  SettingsScreen.java       настройки и проверка обновлений
  DescriptionController.java  описания, существа и каталог
  DescriptionBlock.java     модель описания и блоки
  DescriptionParser.java    HTML-разбор описаний
  Dice.java                 разбор и броски костей
  Run.java                  фрагмент текста описания
  ItemCharges.java          определение зарядов магических предметов
  SearchUtils.java          поиск по названию
  TextCallback.java         колбэк загрузки описания
  data/                     Store (хранилище, версия 2), Spell
  api/                      DndApi, BestiaryApi, BestiaryLinks, MagicItemsApi, UpdateService
  ui/                       Ui, иконки, кнопки, шторки, адаптеры, Motion, FilterButton
  screens/                  BestiaryScreen, MagicItemsScreen, DmToolsScreen
```

Замечание: исходники Android получены декомпиляцией `MagicBook.apk`, поэтому
классы `MainActivity$$ExternalSyntheticLambda*.java` являются восстановленными
лямбдами (на них ссылаются `BookScreen`/`SearchScreen`/`DescriptionController`/
`SpellSheet`), а не мусором — их нельзя удалять. Перепаковка исходников в
feature-пакеты (magic-book/bestiary/dm-tools) отложена из-за связности
декомпилированного кода и отсутствия прогона сборки на этом этапе.

## Анимации

Общие параметры и переходы:

- Android: `android/.../ui/Motion.java` — 130–190 мс, только `alpha` и
  `translationY`; при отключённых системных анимациях переходы мгновенные.
- Окна `BookDialog` и настройки используют `res/anim/book_dialog_*.xml`.
- Windows: `common/design/motion.py` — короткий сдвиг страниц, плавное
  появление/закрытие отдельных окон и раскрытие панелей фильтров.
  Учитывается системная настройка Windows; принудительно отключить можно
  переменной `MAGICBOOK_ANIMATIONS=0`.

Анимации запускаются только при реальной смене экрана, сцены или панели,
а не при обновлении отдельных значений (HP, инициатива, фильтры списка).

## Сборка

Windows:

```text
python tools/build_exe.py
```

Android:

```text
python tools/build_android.py
```

Для Android нужны внешние Android SDK, JDK и debug-keystore. Они не входят в проект.
Так как Android SDK не работает с кириллическими путями, `build_android.py`
делает ASCII-копию исходников во временной папке и собирает из неё.
Источником истины остаётся `android/` в проекте.
