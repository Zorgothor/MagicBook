package com.magicbook.app.api;

import com.magicbook.app.DescriptionBlock;
import com.magicbook.app.SearchUtils;

import java.io.IOException;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import org.json.JSONArray;
import org.json.JSONObject;

/** Каталог магических предметов dnd.su. Данные кэшируются в памяти. */
public final class MagicItemsApi {
    public static final String CONNECTION_ERROR_TEXT = DndApi.CONNECTION_ERROR_TEXT;
    private static final String PAGE_URL = "https://dnd.su/items/";
    private static final String LIST_URL =
            "https://dnd.su/piece/items/index-list/";
    private static final String ITEM_BLOCK =
            "<div class='col list-item__spell for_filter'";
    private static final Pattern TYPE_PATTERN = Pattern.compile(
            "name=\"type\"[^>]*data-list=\"([^\"]+)\"", Pattern.DOTALL);
    private static final Pattern QUALITY_PATTERN = Pattern.compile(
            "name=\"quality\"[^>]*data-list=\"([^\"]+)\"", Pattern.DOTALL);
    private static final Pattern ATTUNEMENT_PATTERN = Pattern.compile(
            "name=\"attunement\"[^>]*data-list=\"([^\"]+)\"", Pattern.DOTALL);
    private static final Pattern FILTER_PATTERN = Pattern.compile(
            "window\\.filterItems\\s*=\\s*(\\{.*?\\})\\s*;", Pattern.DOTALL);
    private static final Pattern ID_PATTERN =
            Pattern.compile("data-id='(\\d+)'");
    private static final Pattern LETTER_PATTERN =
            Pattern.compile("data-letter='([^']*)'");
    private static final Pattern TITLE_PATTERN = Pattern.compile(
            "<div class='list-item-title'>(.*?)</div>", Pattern.DOTALL);
    private static final Pattern LINK_PATTERN =
            Pattern.compile("href='([^']+)'");
    private static final Pattern ITEM_ID_LINK =
            Pattern.compile("/items/(\\d+)(?:[-/?#]|$)");
    private static final Pattern ITEM_ID_RAW =
            Pattern.compile("^(\\d+)(?:[-/?#]|$)");

    private static Snapshot cache;
    private static final Map<String, Details> detailsCache =
            new LinkedHashMap<>();

    public static final class Item {
        public final String id;
        public final String name;
        public final String link;
        public final String letter;
        public final List<String> types;
        public final List<String> rarities;
        public final List<String> attunements;
        public final String typeText;
        public final String rarityText;
        public final String attunementText;
        public final boolean requiresAttunement;

        Item(String id, String name, String link, String letter,
             List<String> types, List<String> rarities,
             List<String> attunements) {
            this.id = id;
            this.name = name;
            this.link = link;
            this.letter = letter;
            this.types = Collections.unmodifiableList(new ArrayList<>(types));
            this.rarities = Collections.unmodifiableList(
                    new ArrayList<>(rarities));
            this.attunements = Collections.unmodifiableList(
                    new ArrayList<>(attunements));
            this.typeText = join(types);
            this.rarityText = join(rarities);
            this.attunementText = join(attunements);
            boolean required = false;
            for (String value : attunements) {
                if (value != null && value.toLowerCase(Locale.ROOT)
                        .startsWith("требуется")) {
                    required = true;
                }
            }
            this.requiresAttunement = required;
        }

        private static String join(List<String> values) {
            StringBuilder out = new StringBuilder();
            for (String value : values) {
                if (out.length() > 0) {
                    out.append(", ");
                }
                out.append(value);
            }
            return out.toString();
        }
    }

    public static final class Snapshot {
        public final List<Item> items;
        public final List<String> typeOrder;
        public final List<String> rarityOrder;
        public final List<String> attunementOrder;
        public final List<String> letters;
        public final Map<String, String> typeByCode;
        public final Map<String, String> rarityByCode;
        public final Map<String, String> attunementByCode;

        Snapshot(List<Item> items, List<String> typeOrder,
                 List<String> rarityOrder, List<String> attunementOrder,
                 List<String> letters, Map<String, String> typeByCode,
                 Map<String, String> rarityByCode,
                 Map<String, String> attunementByCode) {
            this.items = Collections.unmodifiableList(new ArrayList<>(items));
            this.typeOrder = Collections.unmodifiableList(
                    new ArrayList<>(typeOrder));
            this.rarityOrder = Collections.unmodifiableList(
                    new ArrayList<>(rarityOrder));
            this.attunementOrder = Collections.unmodifiableList(
                    new ArrayList<>(attunementOrder));
            this.letters = Collections.unmodifiableList(
                    new ArrayList<>(letters));
            this.typeByCode = Collections.unmodifiableMap(
                    new LinkedHashMap<>(typeByCode));
            this.rarityByCode = Collections.unmodifiableMap(
                    new LinkedHashMap<>(rarityByCode));
            this.attunementByCode = Collections.unmodifiableMap(
                    new LinkedHashMap<>(attunementByCode));
        }
    }

    public static final class Details {
        public final String id;
        public final String name;
        public final String link;
        public final List<DescriptionBlock> blocks;

        Details(String id, String name, String link,
                List<DescriptionBlock> blocks) {
            this.id = id == null ? "" : id;
            this.name = name == null ? "" : name;
            this.link = link == null ? "" : link;
            this.blocks = blocks == null ? new ArrayList<>()
                    : new ArrayList<>(blocks);
        }
    }

    private MagicItemsApi() {
    }

    /** Единая точка доступа к каталогу предметов. */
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
        Map<String, String> typeByCode = new LinkedHashMap<>();
        List<String> typeOrder = new ArrayList<>();
        parseOptions(page, TYPE_PATTERN, typeByCode, typeOrder);
        Map<String, String> rarityByCode = new LinkedHashMap<>();
        List<String> rarityOrder = new ArrayList<>();
        parseOptions(page, QUALITY_PATTERN, rarityByCode, rarityOrder);
        Map<String, String> attunementByCode = new LinkedHashMap<>();
        List<String> attunementOrder = new ArrayList<>();
        parseOptions(page, ATTUNEMENT_PATTERN, attunementByCode,
                attunementOrder);
        JSONObject filterItems = parseFilters(fragment);
        List<Item> items = parseItems(fragment, typeByCode, rarityByCode,
                attunementByCode, filterItems);
        if (items.isEmpty()) {
            throw new IOException("Список предметов не найден");
        }
        Collections.sort(items, new Comparator<Item>() {
            @Override
            public int compare(Item first, Item second) {
                int byName = SearchUtils.normalizeName(first.name)
                        .compareTo(SearchUtils.normalizeName(second.name));
                if (byName != 0) {
                    return byName;
                }
                return first.name.toLowerCase(Locale.ROOT)
                        .compareTo(second.name.toLowerCase(Locale.ROOT));
            }
        });
        List<String> letters = new ArrayList<>();
        for (Item item : items) {
            if (!item.letter.isEmpty() && !letters.contains(item.letter)) {
                letters.add(item.letter);
            }
        }
        Collections.sort(letters);
        return new Snapshot(items, typeOrder, rarityOrder, attunementOrder,
                letters, typeByCode, rarityByCode, attunementByCode);
    }

    /** Устойчивый числовой id предмета из id, ссылки или пути dnd.su. */
    public static String normalizeItemId(String value) {
        return DescriptionBlock.itemId(value);
    }

    /** Возвращает предмет по устойчивому id или ссылке. */
    public static synchronized Item getItem(String identifier) {
        if (cache == null) {
            try {
                get(false);
            } catch (Exception e) {
                // Каталог недоступен: ниже попробуем кэш/ссылку.
            }
        }
        return findItem(cache, identifier);
    }

    public static Item findItem(Snapshot data, String identifier) {
        if (data == null || identifier == null) {
            return null;
        }
        String id = normalizeItemId(identifier);
        if (!id.isEmpty()) {
            for (Item item : data.items) {
                if (id.equals(item.id)) {
                    return item;
                }
            }
        }
        String path = DescriptionBlock.itemPath(identifier);
        String raw = identifier.trim();
        for (Item item : data.items) {
            if (item.link.equals(path) || item.link.equals(raw)) {
                return item;
            }
        }
        return null;
    }

    /** Кэшированное подробное описание без сетевых запросов. */
    public static synchronized Details cachedDetails(String identifier) {
        String key = normalizeItemId(identifier);
        if (key.isEmpty()) {
            return null;
        }
        return detailsCache.get(key);
    }

    /** Подробное описание предмета из кэша или с dnd.su. */
    public static synchronized Details getDetails(String identifier)
            throws IOException {
        String key = normalizeItemId(identifier);
        if (!key.isEmpty()) {
            Details cached = detailsCache.get(key);
            if (cached != null) {
                return cached;
            }
        }
        Details loaded = fetchDetails(identifier);
        if (loaded != null && !loaded.id.isEmpty()) {
            detailsCache.put(loaded.id, loaded);
        }
        return loaded;
    }

    public static Details fetchDetails(String identifier) throws IOException {
        String id = normalizeItemId(identifier);
        Item item = getItem(identifier);
        String link = "";
        if (item != null) {
            link = item.link;
        } else {
            String path = DescriptionBlock.itemPath(identifier);
            if (!path.isEmpty()) {
                link = path;
            } else if (!id.isEmpty()) {
                link = "/items/" + id + "/";
            }
        }
        if (link.isEmpty()) {
            return null;
        }
        String page = DndApi.download(DndApi.absoluteUrl(link), 25);
        String body = DndApi.articleBody(page);
        if (body == null) {
            return null;
        }
        List<DescriptionBlock> blocks = DescriptionBlock.fromHtml(body);
        if (blocks == null || blocks.isEmpty()) {
            return null;
        }
        String name = DndApi.pageName(page);
        if (name.isEmpty()) {
            name = item != null ? item.name : link;
        }
        String resolvedId = id.isEmpty()
                ? (item != null ? item.id : "") : id;
        return new Details(resolvedId, name, link, blocks);
    }

    private static void parseOptions(String page, Pattern pattern,
                                     Map<String, String> byCode,
                                     List<String> order) {
        Matcher matcher = pattern.matcher(page);
        if (!matcher.find()) {
            return;
        }
        try {
            JSONArray groups = new JSONArray(
                    DndApi.decodeEntities(matcher.group(1)));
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

    private static List<String> titles(JSONArray codes,
                                       Map<String, String> byCode) {
        List<String> result = new ArrayList<>();
        if (codes == null) {
            return result;
        }
        for (int i = 0; i < codes.length(); i++) {
            String code = codes.optString(i, "").trim();
            if (code.isEmpty()) {
                continue;
            }
            String title = byCode.get(code);
            if (title == null || title.isEmpty()) {
                title = code;
            }
            if (!title.isEmpty() && !result.contains(title)) {
                result.add(title);
            }
        }
        return result;
    }

    private static List<Item> parseItems(String fragment,
                                         Map<String, String> typeByCode,
                                         Map<String, String> rarityByCode,
                                         Map<String, String> attunementByCode,
                                         JSONObject filterItems) {
        List<Item> items = new ArrayList<>();
        String[] chunks = fragment.split(Pattern.quote(ITEM_BLOCK));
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
            if (!id.find() || !letter.find() || !title.find()
                    || !link.find()) {
                continue;
            }
            String name = DndApi.htmlToText(title.group(1))
                    .replace('\n', ' ').replaceAll("\\s+", " ").trim();
            if (name.isEmpty()) {
                continue;
            }
            String itemId = id.group(1);
            JSONObject info = filterItems.optJSONObject(itemId);
            List<String> types = new ArrayList<>();
            List<String> rarities = new ArrayList<>();
            List<String> attunements = new ArrayList<>();
            if (info != null) {
                types = titles(info.optJSONArray("type"), typeByCode);
                rarities = titles(info.optJSONArray("quality"),
                        rarityByCode);
                attunements = titles(info.optJSONArray("attunement"),
                        attunementByCode);
            }
            String rawLink = DndApi.decodeEntities(link.group(1)).trim();
            String normalized = DescriptionBlock.itemPath(rawLink);
            String itemLink = normalized.isEmpty() ? rawLink : normalized;
            items.add(new Item(
                    itemId,
                    name,
                    itemLink,
                    letter.group(1).trim().toLowerCase(Locale.ROOT),
                    types,
                    rarities,
                    attunements));
        }
        return items;
    }
}
