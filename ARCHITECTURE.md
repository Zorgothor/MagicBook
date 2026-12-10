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
common/
  design/
    tokens.py      цвета, шрифты, DPI, иконки
    widgets.py     рамки книги, кнопки, карточки, поля
    dialogs.py     подтверждения, ввод, настройки
  theme.py         единая точка импорта дизайна
  updates.py       проверка GitHub и окно обновления
  version.py

sections/magic-book/
  ui.py            общая оболочка книги и работа с описаниями
  shelf.py         полка героев
  character_screen.py  экран персонажа, фильтры, список заклинаний
  spell_search.py  общий поиск и добавление заклинаний
  characters.py    хранение персонажей, заклинаний и сцен
  description.py   разбор описаний и броски костей
  description_view.py  отображение описаний
  spells.py        модель и фильтрация заклинаний
  dnd_api.py       загрузка с dnd.su

sections/bestiary/
  bestiary_section.py  экран Бестиария
  filters.py           выпадающие фильтры
  creature_window.py   карточка существа
  bestiary_api.py      загрузка Бестиария
  bestiary_links.py    разбор ссылок dnd.su

sections/dm-tools/
  dm_tools_section.py  оболочка раздела
  scene_model.py       модель сцены и инициативы
  scene_screen.py      список сцен и экран сцены
  initiative.py        панель инициативы
  scene_dialogs.py     диалоги сцен
  health.py            здоровье существ
```

## Android

```text
android/app/src/main/java/com/magicbook/app/
  MainActivity.java         точка входа, навигация и общая оболочка
  BookScreen.java           полка героев и лист персонажа
  SearchScreen.java         поиск и добавление заклинаний
  SceneIntegration.java     сцены: выбор, HP и загрузка существ
  SettingsScreen.java       настройки и проверка обновлений
  DescriptionController.java  описания, существа и каталог
  DescriptionBlock.java     модель описания
  DescriptionParser.java    HTML-разбор описаний
  Dice.java                 разбор и броски костей
  Run.java                  фрагмент текста описания
  ui/                       Ui, иконки, кнопки, шторки, адаптеры
  data/                     Store, Spell
  api/                      DndApi, BestiaryApi, BestiaryLinks, UpdateService
  screens/                  BestiaryScreen, DmToolsScreen
```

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
