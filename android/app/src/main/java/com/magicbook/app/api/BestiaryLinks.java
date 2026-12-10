package com.magicbook.app.api;

import java.io.UnsupportedEncodingException;
import java.net.URLDecoder;
import java.net.URLEncoder;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/** Разбор ссылок dnd.su, ведущих в Бестиарий. */
public final class BestiaryLinks {
    public static final class Target {
        public String creature = "";
        public String url = "";
        public final Map<String, List<String>> filters = new LinkedHashMap<>();
        public final Map<String, List<String>> unsupported = new LinkedHashMap<>();

        public boolean hasExtra() {
            return !unsupported.isEmpty();
        }
    }

    private BestiaryLinks() {
    }

    public static boolean isFilterHref(String href) {
        String value = href == null ? "" : href.trim();
        String path = pathOf(value);
        String host = hostOf(value);
        if (!("".equals(host) || "dnd.su".equals(host) || "www.dnd.su".equals(host))) {
            return false;
        }
        if (!("/bestiary/".equals(path) || "/bestiary".equals(path))) {
            return false;
        }
        return value.contains("?");
    }

    public static String creaturePath(String href) {
        String value = href == null ? "" : href.trim();
        String host = hostOf(value);
        if (!("".equals(host) || "dnd.su".equals(host) || "www.dnd.su".equals(host)
                || "5e14.dnd.su".equals(host))) {
            return "";
        }
        String path = pathOf(value);
        if (!path.matches("(?i)^/(homebrew/)?bestiary/\\d+-[^/]+/?$")) {
            return "";
        }
        if (!path.endsWith("/")) {
            path += "/";
        }
        return path;
    }

    public static Target parse(String href, BestiaryApi.Snapshot data) {
        Target target = new Target();
        target.url = href == null ? "" : href.trim();
        String creature = creaturePath(target.url);
        if (!creature.isEmpty()) {
            target.creature = creature;
            return target;
        }
        if (!isFilterHref(target.url)) {
            return target;
        }
        Map<String, List<String>> query = parseQuery(queryOf(target.url));
        List<String> letters = new ArrayList<>();
        List<String> crValues = new ArrayList<>();
        List<String> sizes = new ArrayList<>();
        List<String> types = new ArrayList<>();
        for (String code : values(query, "danger")) {
            String value = data.crByCode.get(code);
            if (value == null || value.isEmpty()) {
                add(target.unsupported, "danger", code);
            } else if (!crValues.contains(value)) {
                crValues.add(value);
            }
        }
        for (String code : values(query, "type")) {
            String value = data.typeByCode.get(code);
            if (value == null || value.isEmpty()) {
                add(target.unsupported, "type", code);
            } else if (!types.contains(value)) {
                types.add(value);
            }
        }
        for (String code : values(query, "size")) {
            String value = data.sizeByCode.get(code);
            if (value == null || value.isEmpty()) {
                add(target.unsupported, "size", code);
            } else if (!sizes.contains(value)) {
                sizes.add(value);
            }
        }
        for (String value : values(query, "letter")) {
            String letter = value.toLowerCase(Locale.ROOT);
            if (!letters.contains(letter)) {
                letters.add(letter);
            }
        }
        if (!letters.isEmpty()) {
            target.filters.put("letter", letters);
        }
        if (!crValues.isEmpty()) {
            target.filters.put("cr", crValues);
        }
        if (!sizes.isEmpty()) {
            target.filters.put("size", sizes);
        }
        if (!types.isEmpty()) {
            target.filters.put("type", types);
        }
        for (Map.Entry<String, List<String>> entry : query.entrySet()) {
            String name = entry.getKey();
            if ("letter".equals(name) || "danger".equals(name)
                    || "type".equals(name) || "size".equals(name)) {
                continue;
            }
            List<String> values = splitValues(entry.getValue());
            if (!values.isEmpty()) {
                target.unsupported.put(name, values);
            }
        }
        return target;
    }

    public static String filteredPageUrl(String href) {
        String query = queryOf(href == null ? "" : href.trim());
        if (query.isEmpty()) {
            return "https://dnd.su/bestiary/";
        }
        Map<String, List<String>> parsed = parseQuery(query);
        StringBuilder out = new StringBuilder("https://dnd.su/bestiary/?");
        boolean first = true;
        for (Map.Entry<String, List<String>> entry : parsed.entrySet()) {
            for (String value : entry.getValue()) {
                if (!first) {
                    out.append('&');
                }
                first = false;
                try {
                    out.append(URLEncoder.encode(entry.getKey(), "UTF-8"))
                            .append('=')
                            .append(URLEncoder.encode(value, "UTF-8"));
                } catch (UnsupportedEncodingException e) {
                    out.append(entry.getKey()).append('=').append(value);
                }
            }
        }
        return out.toString();
    }

    public static String describeUnsupported(Map<String, List<String>> unsupported) {
        StringBuilder out = new StringBuilder();
        for (Map.Entry<String, List<String>> entry : unsupported.entrySet()) {
            if (out.length() > 0) {
                out.append(", ");
            }
            out.append(entry.getKey()).append('=');
            for (int i = 0; i < entry.getValue().size(); i++) {
                if (i > 0) {
                    out.append('|');
                }
                out.append(entry.getValue().get(i));
            }
        }
        return out.toString();
    }

    private static void add(Map<String, List<String>> map, String name, String value) {
        List<String> list = map.get(name);
        if (list == null) {
            list = new ArrayList<>();
            map.put(name, list);
        }
        if (!list.contains(value)) {
            list.add(value);
        }
    }

    private static List<String> values(Map<String, List<String>> query, String name) {
        return splitValues(query.get(name));
    }

    private static List<String> splitValues(List<String> raw) {
        List<String> result = new ArrayList<>();
        if (raw == null) {
            return result;
        }
        for (String item : raw) {
            for (String part : String.valueOf(item).split("\\|")) {
                String value = part.trim();
                if (!value.isEmpty() && !result.contains(value)) {
                    result.add(value);
                }
            }
        }
        return result;
    }

    private static Map<String, List<String>> parseQuery(String query) {
        Map<String, List<String>> result = new LinkedHashMap<>();
        if (query == null || query.isEmpty()) {
            return result;
        }
        for (String pair : query.split("&")) {
            int eq = pair.indexOf('=');
            String name;
            String value;
            try {
                name = URLDecoder.decode(eq >= 0 ? pair.substring(0, eq) : pair, "UTF-8");
                value = URLDecoder.decode(eq >= 0 ? pair.substring(eq + 1) : "", "UTF-8");
            } catch (Exception e) {
                name = eq >= 0 ? pair.substring(0, eq) : pair;
                value = eq >= 0 ? pair.substring(eq + 1) : "";
            }
            if (name.isEmpty()) {
                continue;
            }
            List<String> list = result.get(name);
            if (list == null) {
                list = new ArrayList<>();
                result.put(name, list);
            }
            list.add(value);
        }
        return result;
    }

    private static String pathOf(String href) {
        String value = href;
        int scheme = value.indexOf("://");
        if (scheme >= 0) {
            int slash = value.indexOf('/', scheme + 3);
            value = slash >= 0 ? value.substring(slash) : "/";
        }
        int question = value.indexOf('?');
        if (question >= 0) {
            value = value.substring(0, question);
        }
        int hash = value.indexOf('#');
        if (hash >= 0) {
            value = value.substring(0, hash);
        }
        return value.isEmpty() ? "/" : value;
    }

    private static String hostOf(String href) {
        String value = href;
        int scheme = value.indexOf("://");
        if (scheme < 0) {
            return "";
        }
        String rest = value.substring(scheme + 3);
        int slash = rest.indexOf('/');
        String host = slash >= 0 ? rest.substring(0, slash) : rest;
        int colon = host.indexOf(':');
        if (colon >= 0) {
            host = host.substring(0, colon);
        }
        return host.toLowerCase(Locale.ROOT);
    }

    private static String queryOf(String href) {
        int question = href.indexOf('?');
        if (question < 0) {
            return "";
        }
        String query = href.substring(question + 1);
        int hash = query.indexOf('#');
        if (hash >= 0) {
            query = query.substring(0, hash);
        }
        return query;
    }
}
