MagicBook — автотесты
=====================

Папка tests не входит в комплект приложения и не учитывается в лимите
файлов проекта: приложение работает и без неё. Скрипты написаны на чистом
Python, устанавливать ничего не нужно (нужен Python 3.10+ с tkinter).

Все тесты ПК-версии сразу:
  python tests\run_all.py

Отдельные тесты ПК-версии:
  python tests\creature_test.py    призванные существа: разбор, хранение, окно
  python tests\storage_test.py     сохранение, резервные копии, миграция данных
  python tests\ui_search_test.py   поиск заклинаний и защита от дублей
  python tests\refresh_test.py     автообновление описаний при старте
  python tests\wheel_test.py       прокрутка описания колесом мыши
  python tests\ui_smoke.py         дымовой прогон интерфейса (нужна сеть)
  python tests\sections_test.py    разделы приложения и переключение между ними
  python tests\scenes_test.py      боевые сцены и нумерация одинаковых существ
  python tests\bestiary_test.py    бестиарий dnd.su: список, фильтры, карточка (нужна сеть)
  python tests\common_layer_test.py  общий слой common/: расположение и переиспользование сервисов
  python tests\domain_units_test.py  модульные тесты доменной логики (офлайн)
  python tests\cross_section_test.py связка разделов: существо из Бестиария в боевую сцену
  python tests\magic_items_test.py  магические предметы: API, поиск, фильтры, карточка (офлайн)
  python tests\character_items_test.py  магические предметы персонажа: экземпляры, нумерация, заряды, UI
  python tests\item_charges_test.py  заряды предметов: парсер описаний, хранение, ручные переопределения
  python tests\magic_items_live_test.py  магические предметы: живой каталог dnd.su (нужна сеть)

Собранное приложение:
  python tests\exe_smoke.py        запускает MagicBook.exe и снимает скриншот

Android:
  python tests\run_core_test.py    JVM-тесты core-классов (нужны javac и java)
  python tests\test_android.py     сквозной тест на эмуляторе (adb + запущенный AVD)
  python tests\android_magic_items_test.py  UI-тест магических предметов и зарядов на эмуляторе
  python tests\make_seed.py        заново скачать данные для сквозного теста

Что где лежит:
  tests\data\weather_blocks.json          описание «Власти над погодой»
  tests\core_test\src\...\TestCore.java   JVM-тесты core-классов
  tests\core_test\lib\json-20240303.jar   библиотека org.json для тестов

Пути по умолчанию берутся от папки проекта; их можно переопределить
переменными окружения:
  MAGICBOOK_EXE      путь к MagicBook.exe
  MAGICBOOK_APK      путь к MagicBook.apk
  MAGICBOOK_ADB      путь к adb
  MAGICBOOK_ANDROID  папка Android-проекта с исходниками
  MAGICBOOK_SEED     файл characters.json для сквозного теста
  MAGICBOOK_SHOTS    папка для скриншотов тестов

Временные файлы и скриншоты тесты пишут во временную папку системы,
проектную папку они не изменяют.
