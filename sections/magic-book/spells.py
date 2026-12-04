"""Модуль работы со списком заклинаний и фильтрами."""

ALL_FILTER = "Все"
CURSE_FILTER = "Заговоры"


class Spell:
    def __init__(self, spell_id, name, level, is_curse=False, link=""):
        self.spell_id = spell_id
        self.name = name
        self.level = level
        self.is_curse = is_curse
        self.link = link

    @property
    def section(self):
        if self.is_curse:
            return CURSE_FILTER
        return f"{self.level} уровень"

    @property
    def display_text(self):
        if self.is_curse:
            return f"{self.name} · заговор"
        return f"{self.name} · {self.level} уровень"


def level_sections():
    """Разделы-фильтры для заклинаний всех уровней (1..9)."""
    return [f"{i} уровень" for i in range(1, 10)]


def all_sections():
    """Все разделы: сначала заговоры, затем заклинания по уровням возрастания."""
    return [CURSE_FILTER] + level_sections()


def get_section_sort_key(section):
    if section == CURSE_FILTER:
        return (0, 0)
    return (1, int(str(section).split()[0]))


def sorted_sections(sections):
    """Сортирует разделы по возрастанию (заговоры, затем уровни 1..9)."""
    return sorted(set(sections), key=get_section_sort_key)


def search_spells(spells, query):
    """Поиск по всем словам названия, а не только по его началу.

    Регистр не учитывается, порядок слов в запросе не важен:
    "шар" найдёт "Огненный шар", а "красный дракон" — "Древний
    Красный Дракон".
    """
    tokens = [
        token.replace("ё", "е")
        for token in str(query or "").casefold().split()
    ]
    if not tokens:
        return []

    found = []
    for spell in spells:
        name = str(getattr(spell, "name", "") or "").casefold().replace("ё", "е")
        if all(token in name for token in tokens):
            found.append(spell)
    return sorted(found, key=lambda s: str(s.name).casefold())


def filter_spells(spells, selected):
    """Фильтрует список заклинаний по выбранным разделам.

    selected - множество выбранных разделов (например, {"1 уровень", "Заговоры"}).
    Если множество пусто, возвращаются все заклинания (параметр "Все").
    """
    if not selected:
        return list(spells)
    return [s for s in spells if s.section in selected]
