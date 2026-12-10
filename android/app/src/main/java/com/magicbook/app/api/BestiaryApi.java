package com.magicbook.app.api;

import java.io.IOException;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import org.json.JSONArray;
import org.json.JSONObject;

/** Каталог существ dnd.su. Данные хранятся только в памяти процесса. */
public final class BestiaryApi {
    public static final String CONNECTION_ERROR_TEXT = DndApi.CONNECTION_ERROR_TEXT;
    private static final String PAGE_URL = "https://dnd.su/bestiary/";
    private static final String LIST_URL =
            "https://dnd.su/piece/bestiary/index-list/?content=multiverse";
    private static final Pattern SIZE_PATTERN = Pattern.compile(
            "name=\"size\"[^>]*data-list=\"([^\"]+)\"", Pattern.DOTALL);
    private static final Pattern TYPE_PATTERN = Pattern.compile(
            "name=\"type\"[^>]*data-list=\"([^\"]+)\"", Pattern.DOTALL);
    private static final Pattern DANGER_PATTERN = Pattern.compile(
            "name=\"danger\"[^>]*data-list=\"([^\"]+)\"", Pattern.DOTALL);
    private static final Pattern FILTER_PATTERN = Pattern.compile(
            "window\\.filterItems\\s*=\\s*(\\{.*?\\});?\\s*</script>", Pattern.DOTALL);
    private static final Pattern ID_PATTERN = Pattern.compile("data-id='(\\d+)'");
    private static final Pattern LETTER_PATTERN = Pattern.compile("data-letter='([^']*)'");
    private static final Pattern TITLE_PATTERN = Pattern.compile(
            "<div class='list-item-title'>(.*?)</div>", Pattern.DOTALL);
    private static final Pattern LINK_PATTERN = Pattern.compile("href='([^']+)'");
    private static final Pattern CR_PATTERN = Pattern.compile(
            "list-mark__danger'>\\[<span>([^<]*)</span>\\]");

    private static Snapshot cache;

    public static final class Creature {
        public final String id;
        public final String name;
        public final String link;
        public final String cr;
        public final String letter;
        public final List<String> sizes;
        public final List<String> types;
        public final String sizeText;
        public final String typeText;

        Creature(String id, String name, String link, String cr, String letter,
                 List<String> sizes, List<String> types) {
            this.id = id;
            this.name = name;
            this.link = link;
            this.cr = cr;
            this.letter = letter;
            this.sizes = Collections.unmodifiableList(new ArrayList<>(sizes));
            this.types = Collections.unmodifiableList(new ArrayList<>(types));
            StringBuilder joined = new StringBuilder();
            for (String size : sizes) {
                if (joined.length() > 0) {
                    joined.append(", ");
                }
                joined.append(size);
            }
            this.sizeText = joined.toString();
            StringBuilder kinds = new StringBuilder();
            for (String type : types) {
                if (kinds.length() > 0) {
                    kinds.append(", ");
                }
                kinds.append(type);
            }
            this.typeText = kinds.toString();
        }
    }

    public static final class Snapshot {
        public final List<Creature> creatures;
        public final List<String> sizeOrder;
        public final List<String> typeOrder;
        public final List<String> letters;
        public final List<String> crValues;
        public final Map<String, String> sizeByCode;
        public final Map<String, String> typeByCode;
        public final Map<String, String> crByCode;

        Snapshot(List<Creature> creatures, List<String> sizeOrder,
                 List<String> typeOrder, List<String> letters,
                 List<String> crValues, Map<String, String> sizeByCode,
                 Map<String, String> typeByCode, Map<String, String> crByCode) {
            this.creatures = Collections.unmodifiableList(new ArrayList<>(creatures));
            this.sizeOrder = Collections.unmodifiableList(new ArrayList<>(sizeOrder));
            this.typeOrder = Collections.unmodifiableList(new ArrayList<>(typeOrder));
            this.letters = Collections.unmodifiableList(new ArrayList<>(letters));
            this.crValues = Collections.unmodifiableList(new ArrayList<>(crValues));
            this.sizeByCode = Collections.unmodifiableMap(
                    new LinkedHashMap<>(sizeByCode));
            this.typeByCode = Collections.unmodifiableMap(
                    new LinkedHashMap<>(typeByCode));
            this.crByCode = Collections.unmodifiableMap(
                    new LinkedHashMap<>(crByCode));
        }
    }

    public static final class FilteredLinks {
        public final Set<String> links;
        public final Set<String> names;

        FilteredLinks(Set<String> links, Set<String> names) {
            this.links = Collections.unmodifiableSet(new LinkedHashSet<>(links));
            this.names = Collections.unmodifiableSet(new LinkedHashSet<>(names));
        }
    }

    private BestiaryApi() {
    }

    /** Единая точка доступа к каталогу для всех разделов приложения. */
    public static synchronized Snapshot get(boolean force) throws IOException {
        if (!force && cache != null) {
            return cache;
        }
        Snapshot loaded = fetch();
        cache = loaded;
        return loaded;
    }

    public static synchronized Snapshot cached() {
        return cache;
    }

    public static Snapshot fetch() throws IOException {
        String page = DndApi.download(PAGE_URL, 25);
        String fragment = DndApi.download(LIST_URL, 25);
        Map<String, String> sizeByCode = new LinkedHashMap<>();
        List<String> sizeOrder = new ArrayList<>();
        parseOptions(page, SIZE_PATTERN, sizeByCode, sizeOrder);
        Map<String, String> typeByCode = new LinkedHashMap<>();
        List<String> typeOrder = new ArrayList<>();
        parseOptions(page, TYPE_PATTERN, typeByCode, typeOrder);
        Map<String, String> crByCode = parseDanger(page);
        JSONObject filterItems = parseFilters(fragment);
        List<Creature> creatures = parseCreatures(
                fragment, sizeByCode, typeByCode, filterItems);
        if (creatures.isEmpty()) {
            throw new IOException("Список существ не найден");
        }
        Collections.sort(creatures, new Comparator<Creature>() {
            @Override
            public int compare(Creature first, Creature second) {
                int result = normalizeName(first.name).compareTo(normalizeName(second.name));
                return result != 0 ? result : first.name.compareTo(second.name);
            }
        });

        List<String> letters = new ArrayList<>();
        List<String> crValues = new ArrayList<>();
        for (Creature creature : creatures) {
            if (!creature.letter.isEmpty() && !letters.contains(creature.letter)) {
                letters.add(creature.letter);
            }
            if (!creature.cr.isEmpty() && !crValues.contains(creature.cr)) {
                crValues.add(creature.cr);
            }
        }
        Collections.sort(letters);
        Collections.sort(crValues, new Comparator<String>() {
            @Override
            public int compare(String first, String second) {
                int result = Double.compare(crValue(first), crValue(second));
                return result != 0 ? result : first.compareTo(second);
            }
        });
        return new Snapshot(creatures, sizeOrder, typeOrder, letters,
                crValues, sizeByCode, typeByCode, crByCode);
    }

    /** Ссылки и имена существ с отфильтрованной страницы dnd.su. */
    public static FilteredLinks fetchFilteredLinks(String url) throws IOException {
        String page = DndApi.download(url, 25);
        Set<String> links = new LinkedHashSet<>();
        Set<String> names = new LinkedHashSet<>();
        Pattern card = Pattern.compile(
                "data-cardlink=['\"](/bestiary/[^'\"]+)['\"]", Pattern.DOTALL);
        Matcher matcher = card.matcher(page);
        Pattern title = Pattern.compile(
                "itemprop=\"name\"[^>]*>(.*?)</h2>", Pattern.DOTALL);
        while (matcher.find()) {
            String path = DndApi.decodeEntities(matcher.group(1)).trim();
            if (path.isEmpty()) {
                continue;
            }
            path = path.split("\\?", 2)[0];
            if (!path.endsWith("/")) {
                path += "/";
            }
            links.add(path);
            int end = Math.min(page.length(), matcher.start() + 2500);
            Matcher titleMatcher = title.matcher(page.substring(matcher.start(), end));
            if (titleMatcher.find()) {
                String name = DndApi.htmlToText(titleMatcher.group(1));
                name = name.split("\\[", 2)[0].trim();
                if (!name.isEmpty()) {
                    names.add(normalizeName(name));
                }
            }
        }
        if (links.isEmpty()) {
            Matcher fallback = Pattern.compile(
                    "href=['\"](/bestiary/\\d+-[^'\"]+)['\"]",
                    Pattern.DOTALL).matcher(page);
            while (fallback.find()) {
                String path = DndApi.decodeEntities(fallback.group(1)).trim();
                path = path.split("\\?", 2)[0];
                if (!path.endsWith("/")) {
                    path += "/";
                }
                links.add(path);
            }
        }
        return new FilteredLinks(links, names);
    }

    /** Характеристики существа; результат не сохраняется на устройстве. */
    public static DndApi.Creature fetchDetails(String path) throws IOException {
        return DndApi.fetchCreature(path, new String[]{"https://dnd.su"});
    }

    public static double crValue(String cr) {
        String value = cr == null ? "" : cr.trim();
        if (value.isEmpty()) {
            return 998.0d;
        }
        if ("?".equals(value) || "—".equals(value) || "-".equals(value)) {
            return 999.0d;
        }
        try {
            int slash = value.indexOf('/');
            if (slash > 0) {
                return Double.parseDouble(value.substring(0, slash))
                        / Double.parseDouble(value.substring(slash + 1));
            }
            return Double.parseDouble(value);
        } catch (Exception e) {
            return 997.0d;
        }
    }

    public static String normalizeName(String value) {
        String lower = value == null ? "" : value.toLowerCase(Locale.ROOT).replace('ё', 'е');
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

    private static void parseOptions(String page, Pattern pattern,
                                      Map<String, String> byCode,
                                      List<String> order) {
        Matcher matcher = pattern.matcher(page);
        if (!matcher.find()) {
            return;
        }
        try {
            JSONArray groups = new JSONArray(DndApi.decodeEntities(matcher.group(1)));
            for (int i = 0; i < groups.length(); i++) {
                JSONObject group = groups.optJSONObject(i);
                if (group == null) {
                    continue;
                }
                JSONArray list = group.optJSONArray("list");
                if (list == null) {
                    continue;
                }
                for (int j = 0; j < list.length(); j++) {
                    JSONObject item = list.optJSONObject(j);
                    if (item == null) {
                        continue;
                    }
                    String code = item.optString("value", "").trim();
                    String title = item.optString("title", "").trim();
                    if (code.isEmpty() || title.isEmpty()) {
                        continue;
                    }
                    byCode.put(code, title);
                    if (!order.contains(title)) {
                        order.add(title);
                    }
                }
            }
        } catch (Exception e) {
            byCode.clear();
            order.clear();
        }
    }

    private static Map<String, String> parseDanger(String page) {
        Map<String, String> byCode = new LinkedHashMap<>();
        Matcher matcher = DANGER_PATTERN.matcher(page);
        if (!matcher.find()) {
            return byCode;
        }
        try {
            JSONArray groups = new JSONArray(DndApi.decodeEntities(matcher.group(1)));
            for (int i = 0; i < groups.length(); i++) {
                JSONObject group = groups.optJSONObject(i);
                if (group == null) {
                    continue;
                }
                JSONArray list = group.optJSONArray("list");
                if (list == null) {
                    continue;
                }
                for (int j = 0; j < list.length(); j++) {
                    JSONObject item = list.optJSONObject(j);
                    if (item == null) {
                        continue;
                    }
                    String code = item.optString("value", "").trim();
                    String title = item.optString("title", "").trim();
                    if (code.isEmpty() || title.isEmpty()) {
                        continue;
                    }
                    String value = title.split("\\s*[-–]\\s*", 2)[0].trim();
                    if (!value.isEmpty()) {
                        byCode.put(code, value);
                    }
                }
            }
        } catch (Exception e) {
            byCode.clear();
        }
        return byCode;
    }

    private static JSONObject parseFilters(String fragment) {
        Matcher matcher = FILTER_PATTERN.matcher(fragment);
        if (!matcher.find()) {
            return new JSONObject();
        }
        try {
            return new JSONObject(matcher.group(1));
        } catch (Exception e) {
            return new JSONObject();
        }
    }

    private static List<Creature> parseCreatures(String fragment,
                                                 Map<String, String> sizeByCode,
                                                 Map<String, String> typeByCode,
                                                 JSONObject filterItems) {
        List<Creature> creatures = new ArrayList<>();
        String[] chunks = fragment.split("<div class='col list-item__beast");
        for (int i = 1; i < chunks.length; i++) {
            String chunk = chunks[i];
            int end = chunk.indexOf('>');
            if (end < 0) {
                continue;
            }
            String head = chunk.substring(0, end);
            String body = chunk.substring(end + 1);
            Matcher id = ID_PATTERN.matcher(head);
            Matcher letter = LETTER_PATTERN.matcher(head);
            Matcher title = TITLE_PATTERN.matcher(body);
            Matcher link = LINK_PATTERN.matcher(body);
            Matcher cr = CR_PATTERN.matcher(body);
            if (!id.find() || !letter.find() || !title.find() || !link.find()
                    || !cr.find()) {
                continue;
            }
            String name = DndApi.htmlToText(title.group(1))
                    .replace('\n', ' ').replaceAll("\\s+", " ").trim();
            if (name.isEmpty()) {
                continue;
            }
            String creatureId = id.group(1);
            List<String> sizes = new ArrayList<>();
            List<String> types = new ArrayList<>();
            JSONObject info = filterItems.optJSONObject(creatureId);
            if (info != null) {
                JSONArray codes = info.optJSONArray("size");
                if (codes != null) {
                    for (int j = 0; j < codes.length(); j++) {
                        String code = codes.optString(j, "").trim();
                        String sizeTitle = sizeByCode.get(code);
                        if (sizeTitle == null || sizeTitle.isEmpty()) {
                            sizeTitle = code;
                        }
                        if (!sizeTitle.isEmpty() && !sizes.contains(sizeTitle)) {
                            sizes.add(sizeTitle);
                        }
                    }
                }
                JSONArray typeCodes = info.optJSONArray("type");
                if (typeCodes != null) {
                    for (int j = 0; j < typeCodes.length(); j++) {
                        String code = typeCodes.optString(j, "").trim();
                        String typeTitle = typeByCode.get(code);
                        if (typeTitle == null || typeTitle.isEmpty()) {
                            typeTitle = code;
                        }
                        if (!typeTitle.isEmpty() && !types.contains(typeTitle)) {
                            types.add(typeTitle);
                        }
                    }
                }
            }
            creatures.add(new Creature(
                    creatureId,
                    name,
                    DndApi.decodeEntities(link.group(1)).trim(),
                    cr.group(1).trim(),
                    letter.group(1).trim().toLowerCase(Locale.ROOT),
                    sizes,
                    types));
        }
        return creatures;
    }
}
