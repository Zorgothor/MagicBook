package com.magicbook.app;

import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** Варианты редкости для предметов с «Редкость варьируется». */
public final class ItemRarity {
    public static final String VARIES = "Редкость варьируется";

    private static final String[] ORDER = {
            "Обычный", "Необычный", "Редкий", "Очень редкий",
            "Легендарный", "Артефакт"
    };

    private static final String[] FORMS = {
            "очень\\s+редк(?:ий|ая|ое|ие|ого|ому|им|ом|ую|ой|их|ими)",
            "необычн(?:ый|ая|ое|ые|ого|ому|ым|ом|ую|ой|ых|ыми)",
            "обычн(?:ый|ая|ое|ые|ого|ому|ым|ом|ую|ой|ых|ыми)",
            "редк(?:ий|ая|ое|ие|ого|ому|им|ом|ую|ой|их|ими)",
            "легендарн(?:ый|ая|ое|ые|ого|ому|ым|ом|ую|ой|ых|ыми)",
            "артефакт(?:ный|ная|ное|ные|ного|ному|ным|ном|ную|ной|ных|ными)?"
    };

    private static final Pattern RARITY_TOKEN = Pattern.compile(
            "(?<![а-я])(?:" + join("|", FORMS) + ")(?![а-я])");
    private static final Pattern FULL_RARITY = Pattern.compile(
            "^\\s*(?:" + join("|", FORMS) + ")\\s*[.,;]?\\s*$");
    private static final Pattern PARENTHESES = Pattern.compile(
            "\\(([^()]{1,160})\\)");

    private ItemRarity() {
    }

    private static String join(String separator, String[] values) {
        StringBuilder out = new StringBuilder();
        for (String value : values) {
            if (out.length() > 0) {
                out.append(separator);
            }
            out.append(value);
        }
        return out.toString();
    }

    private static String normalize(String value) {
        if (value == null) {
            return "";
        }
        String text = value
                .replace('\u00a0', ' ')
                .replace('\u2007', ' ')
                .replace('\u2009', ' ')
                .replace('\u202f', ' ')
                .replace("\u00ad", "")
                .replace("\u200b", "")
                .replace("\ufeff", "")
                .replace('ё', 'е')
                .replace('Ё', 'Е');
        return text.toLowerCase(Locale.ROOT)
                .replaceAll("\\s+", " ").trim();
    }

    /** Проверяет, что предмет может иметь несколько редкостей. */
    public static boolean isVarying(List<String> rarities,
                                    List<DescriptionBlock> blocks) {
        if (blocks != null && !blocks.isEmpty()) {
            return descriptionVaries(blocks);
        }
        if (rarities != null) {
            for (String rarity : rarities) {
                String value = normalize(rarity);
                if (value.contains("редкость варьируется")
                        || value.contains("качество варьируется")) {
                    return true;
                }
            }
        }
        return false;
    }

    private static boolean descriptionVaries(List<DescriptionBlock> blocks) {
        if (blocks == null) {
            return false;
        }
        for (DescriptionBlock block : blocks) {
            if (block == null) {
                continue;
            }
            if (DescriptionBlock.HEAD.equals(block.type)) {
                String text = normalize(DescriptionBlock.runsText(block.runs));
                if (text.contains("редкость варьируется")
                        || text.contains("качество варьируется")) {
                    return true;
                }
            }
        }
        return false;
    }

    /** Возвращает доступные редкости из описания предмета. */
    public static List<String> variants(List<DescriptionBlock> blocks) {
        Set<String> found = new LinkedHashSet<>();
        if (blocks == null || !descriptionVaries(blocks)) {
            return new ArrayList<>();
        }
        for (DescriptionBlock block : blocks) {
            if (block == null) {
                continue;
            }
            if (DescriptionBlock.HEAD.equals(block.type)) {
                addTokens(found, DescriptionBlock.runsText(block.runs));
            } else if (DescriptionBlock.TABLE.equals(block.type)) {
                if (block.rows != null) {
                    for (List<String> row : block.rows) {
                        if (row == null) {
                            continue;
                        }
                        for (String cell : row) {
                            addExact(found, cell);
                        }
                    }
                }
            } else if (DescriptionBlock.PARAGRAPH.equals(block.type)) {
                addParenthesized(found, DescriptionBlock.runsText(block.runs));
            } else if (DescriptionBlock.HEADING.equals(block.type)) {
                addParenthesized(found, block.text);
            } else if (DescriptionBlock.LIST.equals(block.type)
                    && block.items != null) {
                for (List<Run> item : block.items) {
                    addParenthesized(found,
                            DescriptionBlock.runsText(item));
                }
            }
        }
        List<String> result = new ArrayList<>(found);
        Collections.sort(result, new Comparator<String>() {
            @Override
            public int compare(String first, String second) {
                int left = orderIndex(first);
                int right = orderIndex(second);
                if (left != right) {
                    return left - right;
                }
                return first.compareTo(second);
            }
        });
        return result;
    }

    private static int orderIndex(String value) {
        for (int index = 0; index < ORDER.length; index++) {
            if (ORDER[index].equals(value)) {
                return index;
            }
        }
        return ORDER.length;
    }

    private static void addParenthesized(Set<String> target, String text) {
        if (text == null || text.isEmpty()) {
            return;
        }
        Matcher matcher = PARENTHESES.matcher(text);
        while (matcher.find()) {
            addExact(target, matcher.group(1));
        }
    }

    private static void addTokens(Set<String> target, String text) {
        if (text == null || text.isEmpty()) {
            return;
        }
        Matcher matcher = RARITY_TOKEN.matcher(normalize(text));
        while (matcher.find()) {
            String canonical = canonical(matcher.group());
            if (!canonical.isEmpty()) {
                target.add(canonical);
            }
        }
    }

    private static void addExact(Set<String> target, String text) {
        String value = normalize(text);
        if (value.isEmpty() || !FULL_RARITY.matcher(value).matches()) {
            return;
        }
        String canonical = canonical(value);
        if (!canonical.isEmpty()) {
            target.add(canonical);
        }
    }

    private static String canonical(String value) {
        if (value.startsWith("очень")) {
            return "Очень редкий";
        }
        if (value.startsWith("необыч")) {
            return "Необычный";
        }
        if (value.startsWith("обычн")) {
            return "Обычный";
        }
        if (value.startsWith("легендар")) {
            return "Легендарный";
        }
        if (value.startsWith("редк")) {
            return "Редкий";
        }
        if (value.startsWith("артефакт")) {
            return "Артефакт";
        }
        return "";
    }
}
