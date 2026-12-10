package com.magicbook.app;

import java.util.Locale;

/** Поиск по словам названия без привязки к его началу. */
public final class SearchUtils {
    private SearchUtils() {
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
