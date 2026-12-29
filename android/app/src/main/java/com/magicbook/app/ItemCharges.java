package com.magicbook.app;

import java.util.ArrayList;
import java.util.List;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** Определение зарядов магического предмета по описанию (зеркало Python). */
public final class ItemCharges {
    public static final int MAX_CHARGES = 99;

    private static final String CHARGE =
            "заряд(?:ов|ами|ах|ам|ом|ы|у|е|а)?";
    private static final String CHARGE_B =
            "(?<![а-яёa-z])" + CHARGE + "(?![а-яёa-z])";
    private static final String NUMBER = "(\\d{1,3})";
    private static final String QUALIFIERS =
            "(?:\\s+(?:в\\s+себе|собой|свои|свой|своих|собственные|"
            + "собственных|внутренние|внутренних|магические|магических|"
            + "особые|особых|запас|запасом|несколько|много|мало)){0,3}";
    private static final String MODIFIERS =
            "(?:\\s*(?:до|около|всего|ровно|целых|не\\s+более|максимум|"
            + "максимально|на|из))?";
    private static final String ADJECTIVE = "(?:\\s+[а-яёa-z-]+)?";
    private static final String VERBS =
            "(?:имеет|имеются|имеется|содержит|содержатся|содержится|"
            + "вмещает|хранит|обладает|располагает|насчитывает|включает|"
            + "нес[её]т|носит|предоставляет)";
    private static final String SUBJECT_WORDS =
            "(?!(?:есть|имеется|имеются|находится|находятся|содержится|"
            + "содержатся|хранится|хранятся|имеет|содержит|обладает|"
            + "располагает|вмещает)(?![а-яёa-z]))[а-яёa-z-]+";
    private static final String SUBJECT =
            SUBJECT_WORDS + "(?:\\s+" + SUBJECT_WORDS + "){0,2}";
    private static final String PRESENCE_VERB =
            "(?:есть|имеется|имеются|находится|находятся|содержится|"
            + "содержатся|хранится|хранятся)";

    private static final int FLAGS = Pattern.CASE_INSENSITIVE
            | Pattern.UNICODE_CASE;

    private static final class Rule {
        final boolean explicit;
        final Pattern pattern;

        Rule(boolean explicit, String expression) {
            this.explicit = explicit;
            this.pattern = Pattern.compile(expression, FLAGS);
        }
    }

    public static final class Result {
        public final boolean detected;
        public final int max;

        Result(boolean detected, int max) {
            this.detected = detected;
            this.max = max;
        }
    }

    private static final Rule[] NUMBER_RULES = new Rule[]{
            new Rule(false,
                    "(?<![а-яёa-z])" + VERBS + "(?![а-яёa-z])" + QUALIFIERS
                    + MODIFIERS + "\\s+" + NUMBER + ADJECTIVE + "\\s+"
                    + CHARGE_B),
            new Rule(false,
                    "(?<![а-яёa-z])у\\s+" + SUBJECT + "\\s+(?:"
                    + PRESENCE_VERB + "\\s+)?" + MODIFIERS + "\\s*"
                    + NUMBER + ADJECTIVE + "\\s+" + CHARGE_B),
            new Rule(false,
                    "(?<![а-яёa-z])(?:в|внутри)\\s+" + SUBJECT + "\\s+(?:"
                    + PRESENCE_VERB + "\\s+)?" + MODIFIERS + "\\s*"
                    + NUMBER + ADJECTIVE + "\\s+" + CHARGE_B),
            new Rule(false,
                    "(?<![а-яёa-z])(?:с|со)\\s+" + MODIFIERS + "\\s*"
                    + NUMBER + ADJECTIVE + "\\s+" + CHARGE_B),
            new Rule(true,
                    "(?:максимальное\\s+количество|максимальное\\s+число|"
                    + "максимум|количество|число|емкость|ёмкость|запас)\\s+"
                    + "(?:зарядов\\s*)?[:\\-—–|=]\\s*" + NUMBER + "(?:\\s*"
                    + CHARGE_B + ")?"),
            new Rule(true,
                    "(?:максимальное\\s+количество|максимальное\\s+число|"
                    + "максимум|количество|число)\\s+зарядов\\s+" + NUMBER
                    + "(?![0-9])"),
            new Rule(true,
                    "(?:^|[:;,(])\\s*(?:зарядов|заряды|заряд)\\s*[:\\-—–|=]"
                    + "\\s*" + NUMBER + "(?![0-9])"),
            new Rule(true,
                    "(?<![а-яёa-z])(?:зарядов|заряды|заряд)\\s+(?:у|в|на)"
                    + "\\s+[^.,;!?:]{0,25}?\\s*[:\\-—–|=]\\s*" + NUMBER
                    + "(?![0-9])"),
            new Rule(true,
                    "(?:запас(?:ом)?\\s+(?:из\\s+)?|рассчитан[аоы]?\\s+на"
                    + "\\s+|емкост[ьи]\\s+в\\s+|вмещает\\s+)" + NUMBER
                    + ADJECTIVE + "\\s+" + CHARGE_B),
            new Rule(false,
                    "(?:^|[:;,(])\\s*(?:до\\s+|всего\\s+|максимум\\s+)?"
                    + NUMBER + ADJECTIVE + "\\s+" + CHARGE_B),
    };

    private static final Pattern[] PRESENCE_PATTERNS = new Pattern[]{
            Pattern.compile(
                    "(?<![а-яёa-z])" + VERBS + "(?![а-яёa-z])"
                    + QUALIFIERS + "\\s+" + CHARGE_B, FLAGS),
            Pattern.compile(
                    "(?<![а-яёa-z])у\\s+" + SUBJECT + "\\s+(?:"
                    + PRESENCE_VERB + "\\s+)?" + QUALIFIERS + "\\s*"
                    + CHARGE_B, FLAGS),
            Pattern.compile(
                    "(?<![а-яёa-z])(?:в|внутри)\\s+" + SUBJECT + "\\s+(?:"
                    + PRESENCE_VERB + "\\s+)?" + QUALIFIERS + "\\s*"
                    + CHARGE_B, FLAGS),
            Pattern.compile(
                    "(?<![а-яёa-z])(?:с|со)\\s+" + QUALIFIERS + "\\s*"
                    + CHARGE_B, FLAGS),
            Pattern.compile(
                    CHARGE_B + "\\s+(?:не\\s+)?(?:восстанавливаются|"
                    + "расходуются|тратятся|используются|"
                    + "можно\\s+восстановить)(?![а-яёa-z])", FLAGS),
    };

    private static final Pattern[] NEGATIVE_PATTERNS = new Pattern[]{
            Pattern.compile(
                    "(?<![а-яёa-z])(?:нет|без|лиш[её]н[а-яё]*)"
                    + "(?:\\s+[^.,;!?:]{0,35})?\\s*" + CHARGE_B, FLAGS),
            Pattern.compile(
                    "(?<![а-яёa-z])не\\s+(?:имеет|имеют|имеется|имеются|"
                    + "содержит|содержат|содержится|содержатся|обладает|"
                    + "обладают|располагает|располагают|вмещает|вмещают|"
                    + "хранит|хранят|требует|требуют|требуется|требуются|"
                    + "использует|используют|расходует|расходуют|"
                    + "восстанавливает|восстанавливают|нес[её]т|несут|"
                    + "носит|носят|заряжается|заряжаются)"
                    + "(?:\\s+[^.,;!?:]{0,35})?\\s*" + CHARGE_B, FLAGS),
            Pattern.compile(
                    CHARGE_B + "(?:\\s+[^.,;!?:]{0,25})?\\s+не\\s+"
                    + "(?:требуются|требуется|нужны|нужен)", FLAGS),
    };

    private static final Pattern SENTENCE_SPLIT =
            Pattern.compile("[.!?;]+|\\n+");

    private ItemCharges() {
    }

    public static Result parseText(String text) {
        String value = text == null ? "" : text;
        if (value.trim().isEmpty()) {
            return new Result(false, 0);
        }
        boolean detected = false;
        int generalMax = 0;
        int explicitMax = 0;
        String[] sentences = SENTENCE_SPLIT.split(value);
        for (String rawSentence : sentences) {
            String sentence = rawSentence == null ? "" : rawSentence.trim();
            if (sentence.isEmpty()) {
                continue;
            }
            boolean negative = false;
            for (Pattern pattern : NEGATIVE_PATTERNS) {
                if (pattern.matcher(sentence).find()) {
                    negative = true;
                    break;
                }
            }
            if (negative) {
                continue;
            }
            for (Rule rule : NUMBER_RULES) {
                Matcher matcher = rule.pattern.matcher(sentence);
                while (matcher.find()) {
                    int number = safeInt(matcher.group(1), 0);
                    if (number <= 0 || number > MAX_CHARGES) {
                        continue;
                    }
                    detected = true;
                    if (rule.explicit) {
                        if (explicitMax == 0) {
                            explicitMax = number;
                        }
                    } else if (generalMax == 0) {
                        generalMax = number;
                    }
                }
            }
            for (Pattern pattern : PRESENCE_PATTERNS) {
                if (pattern.matcher(sentence).find()) {
                    detected = true;
                    break;
                }
            }
        }
        int maximum = explicitMax > 0 ? explicitMax : generalMax;
        if (!detected && maximum > 0) {
            detected = true;
        }
        return new Result(detected, maximum);
    }

    public static Result parse(List<DescriptionBlock> blocks) {
        return parseText(blocksText(blocks));
    }

    private static String blocksText(List<DescriptionBlock> blocks) {
        List<String> lines = new ArrayList<>();
        if (blocks == null) {
            return "";
        }
        for (DescriptionBlock block : blocks) {
            if (block == null) {
                continue;
            }
            String type = block.type == null ? "" : block.type;
            if (DescriptionBlock.HEAD.equals(type)
                    || DescriptionBlock.PARAGRAPH.equals(type)) {
                lines.add(DescriptionBlock.runsText(block.runs));
            } else if (DescriptionBlock.PARAM.equals(type)) {
                String label = DescriptionBlock.runsText(block.label);
                String value = DescriptionBlock.runsText(block.value);
                lines.add((label + " " + value).trim());
            } else if (DescriptionBlock.HEADING.equals(type)) {
                lines.add(block.text == null ? "" : block.text);
            } else if (DescriptionBlock.LIST.equals(type)) {
                if (block.items != null) {
                    for (List<Run> item : block.items) {
                        lines.add(DescriptionBlock.runsText(item));
                    }
                }
            } else if (DescriptionBlock.TABLE.equals(type)) {
                if (block.rows != null) {
                    for (List<String> row : block.rows) {
                        StringBuilder line = new StringBuilder();
                        if (row != null) {
                            for (String cell : row) {
                                if (line.length() > 0) {
                                    line.append(" | ");
                                }
                                line.append(cell == null ? "" : cell);
                            }
                        }
                        lines.add(line.toString());
                    }
                }
            }
        }
        StringBuilder result = new StringBuilder();
        for (String line : lines) {
            if (line == null || line.isEmpty()) {
                continue;
            }
            if (result.length() > 0) {
                result.append('\n');
            }
            result.append(line);
        }
        return result.toString();
    }

    private static int safeInt(String value, int fallback) {
        try {
            return Integer.parseInt(value);
        } catch (Exception e) {
            return fallback;
        }
    }

    public static int normalizeMax(int value) {
        if (value <= 0) {
            return 0;
        }
        return Math.min(value, MAX_CHARGES);
    }

    public static int chargesLimit(int maximum) {
        int known = normalizeMax(maximum);
        return known > 0 ? Math.min(known, MAX_CHARGES) : MAX_CHARGES;
    }

    /** Максимум из поля ввода: 0/пусто — неизвестен, -1 — ошибка. */
    public static int parseMaxValue(String value) {
        String text = value == null ? "" : value.trim();
        if (text.isEmpty()) {
            return 0;
        }
        if (!text.matches("\\d+")) {
            return -1;
        }
        try {
            int number = Integer.parseInt(text);
            if (number == 0) {
                return 0;
            }
            return number >= 1 && number <= MAX_CHARGES ? number : -1;
        } catch (NumberFormatException exception) {
            return -1;
        }
    }

    /** Текущее значение из поля ввода (0–99/максимум) или -1. */
    public static int parseCurrentValue(String value, int maximum) {
        String text = value == null ? "" : value.trim();
        if (text.isEmpty() || !text.matches("\\d+")) {
            return -1;
        }
        try {
            int number = Integer.parseInt(text);
            return number >= 0 && number <= chargesLimit(maximum)
                    ? number : -1;
        } catch (NumberFormatException exception) {
            return -1;
        }
    }

    public static int clamp(int value, int maximum) {
        return Math.max(0, Math.min(value, chargesLimit(maximum)));
    }

    public static String display(int current, int maximum) {
        int value = clamp(current, maximum);
        if (normalizeMax(maximum) > 0) {
            return value + "/" + chargesLimit(maximum);
        }
        return String.valueOf(value);
    }
}
