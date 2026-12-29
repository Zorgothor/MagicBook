package com.magicbook.app;

import java.util.Locale;

/** Поиск по словам названия без привязки к его началу. */
public final class SearchUtils {
    private SearchUtils() {
    }

    /** Ключ русской алфавитной сортировки (ё стоит рядом с е). */
    public static String normalizeName(String value) {
        String lower = value == null ? ""
                : value.toLowerCase(Locale.ROOT).replace('ё', 'е');
        int start = 0;
        while (start < lower.length()) {
            char symbol = lower.charAt(start);
            boolean allowed = (symbol >= '0' && symbol <= '9')
                    || (symbol >= 'a' && symbol <= 'z')
                    || (symbol >= 'а' && symbol <= 'я');
            if (allowed) {
                break;
            }
            start++;
        }
        return lower.substring(start);
    }

    /** Ранг совпадения названия с запросом (0 — точное, 3 — прочее). */
    public static int searchRank(String name, String query) {
        String wanted = normalizeName(query);
        if (wanted.isEmpty()) {
            return 0;
        }
        String value = normalizeName(name);
        if (value.equals(wanted)) {
            return 0;
        }
        if (value.startsWith(wanted)) {
            return 1;
        }
        if (value.contains(wanted)) {
            return 2;
        }
        return 3;
    }

    public static boolean matchesName(String name, String query) {
        String text = name == null ? ""
                : name.toLowerCase(Locale.ROOT).replace('ё', 'е');
        String wanted = query == null ? ""
                : query.trim().toLowerCase(Locale.ROOT).replace('ё', 'е');
        if (wanted.isEmpty()) {
            return true;
        }
        for (String token : wanted.split("\\s+")) {
            if (!token.isEmpty() && !text.contains(token)) {
                return false;
            }
        }
        return true;
    }
}
