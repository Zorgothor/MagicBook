package com.magicbook.app;

import com.magicbook.app.data.Store;
import com.magicbook.app.api.DndApi;

import java.security.SecureRandom;
import java.util.ArrayList;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

/* loaded from: classes2.dex */
public final class DescriptionBlock {
    public static final String HEAD = "head";
    public static final String HEADING = "h";
    public static final String LIST = "list";
    public static final String PARAGRAPH = "p";
    public static final String PARAM = "param";
    public static final String TABLE = "table";
    public boolean header;
    public List<List<Run>> items;
    public List<Run> label;
    public List<List<String>> rows;
    public List<Run> runs;
    public String text;
    public String type;
    public List<Run> value;
    private static final Pattern PARAM_LINE = Pattern.compile("^([^:]{2,48}):\\s*(.+)$");
    private static final Pattern HEAD_LINE = Pattern.compile("^(Заговор|\\d+\\s*уровень).*");
    private static final Pattern CREATURE_PATH = Pattern.compile("(?i)^/(homebrew/)?bestiary/[0-9][^/?#]*/?$");
    private static final Pattern SPELL_PATH = Pattern.compile("(?i)^/(homebrew/)?spells/[0-9][^/?#]*/?$");
    private static final Pattern ITEM_PATH = Pattern.compile("(?i)^/(homebrew/)?items/[0-9][^/?#]*/?$");
    private static final Pattern ABSOLUTE_URL = Pattern.compile("(?i)^(https?:)?//([^/]+)(/.*)$");


    public static DescriptionBlock head(List<Run> runs) {
        DescriptionBlock block = new DescriptionBlock();
        block.type = HEAD;
        block.runs = runs;
        return block;
    }

    public static DescriptionBlock param(List<Run> label, List<Run> value) {
        DescriptionBlock block = new DescriptionBlock();
        block.type = PARAM;
        block.label = label;
        block.value = value;
        return block;
    }

    public static DescriptionBlock paragraph(List<Run> runs) {
        DescriptionBlock block = new DescriptionBlock();
        block.type = PARAGRAPH;
        block.runs = runs;
        return block;
    }

    public static DescriptionBlock heading(String text) {
        DescriptionBlock block = new DescriptionBlock();
        block.type = HEADING;
        block.text = text;
        return block;
    }

    public static DescriptionBlock list(List<List<Run>> items) {
        DescriptionBlock block = new DescriptionBlock();
        block.type = LIST;
        block.items = items;
        return block;
    }

    public static DescriptionBlock table(boolean header, List<List<String>> rows) {
        DescriptionBlock block = new DescriptionBlock();
        block.type = TABLE;
        block.header = header;
        block.rows = rows;
        return block;
    }

    public static List<DescriptionBlock> plainBlocks(String message) {
        List<DescriptionBlock> blocks = new ArrayList<>();
        String value = message == null ? "" : message.trim();
        if (!value.isEmpty()) {
            List<Run> runs = new ArrayList<>();
            runs.add(new Run(value));
            blocks.add(paragraph(runs));
        }
        return blocks;
    }

    public static String runsText(List<Run> runs) {
        StringBuilder out = new StringBuilder();
        if (runs != null) {
            for (Run run : runs) {
                if (run != null && run.text != null) {
                    out.append(run.text);
                }
            }
        }
        return out.toString();
    }

    static boolean isBestiaryFilterHref(String href) {
        String value = href == null ? "" : href.trim();
        if (value.startsWith("/bestiary/?")) {
            return true;
        }
        return value.matches("(?i)^https?://(www\\.)?dnd\\.su/bestiary/\\?.*");
    }

    public static String creaturePath(String href) {

        String host;
        String group;
        String value = href == null ? "" : href.trim();
        if (value.isEmpty()) {
            return "";
        }
        Matcher absolute = ABSOLUTE_URL.matcher(value);
        if (absolute.matches()) {
            if (absolute.group(2) == null) {
                host = "";
            } else {
                host = absolute.group(2).toLowerCase(Locale.ROOT);
            }
            if (!host.equals("dnd.su") && !host.endsWith(".dnd.su")) {
                return "";
            }
            if (absolute.group(3) == null) {
                group = "";
            } else {
                group = absolute.group(3);
            }
            value = group;
        }
        int hash = value.indexOf(35);
        if (hash >= 0) {
            value = value.substring(0, hash);
        }
        if (value.indexOf(63) < 0 && CREATURE_PATH.matcher(value).matches()) {
            return value.endsWith("/") ? value : value + "/";
        }
        return "";
    }

    public static String spellPath(String href) {
        return normalizePath(href, SPELL_PATH);
    }

    public static String itemPath(String href) {
        return normalizePath(href, ITEM_PATH);
    }

    public static String itemId(String value) {
        String text = value == null ? "" : value.trim();
        if (text.isEmpty()) {
            return "";
        }
        String path = itemPath(text);
        Matcher link = Pattern.compile("/items/(\\d+)(?:[-/?#]|$)")
                .matcher(path.isEmpty() ? text : path);
        if (link.find()) {
            return link.group(1);
        }
        Matcher raw = Pattern.compile("^(\\d+)(?:[-/?#]|$)").matcher(text);
        return raw.find() ? raw.group(1) : "";
    }

    private static String normalizePath(String href, Pattern pattern) {
        String host;
        String group;
        String value = href == null ? "" : href.trim();
        if (value.isEmpty()) {
            return "";
        }
        Matcher absolute = ABSOLUTE_URL.matcher(value);
        if (absolute.matches()) {
            if (absolute.group(2) == null) {
                host = "";
            } else {
                host = absolute.group(2).toLowerCase(Locale.ROOT);
            }
            if (!host.equals("dnd.su") && !host.endsWith(".dnd.su")) {
                return "";
            }
            if (absolute.group(3) == null) {
                group = "";
            } else {
                group = absolute.group(3);
            }
            value = group;
        }
        int hash = value.indexOf(35);
        if (hash >= 0) {
            value = value.substring(0, hash);
        }
        if (value.indexOf(63) < 0 && pattern.matcher(value).matches()) {
            return value.endsWith("/") ? value : value + "/";
        }
        return "";
    }

    public static LinkedHashMap<String, String> collectCreatures(List<DescriptionBlock> blocks) {
        LinkedHashMap<String, String> result = new LinkedHashMap<>();
        if (blocks == null) {
            return result;
        }
        for (DescriptionBlock block : blocks) {
            if (block != null) {
                List<Run> runs = new ArrayList<>();
                if (HEAD.equals(block.type) || PARAGRAPH.equals(block.type)) {
                    if (block.runs != null) {
                        runs.addAll(block.runs);
                    }
                } else if (PARAM.equals(block.type)) {
                    if (block.label != null) {
                        runs.addAll(block.label);
                    }
                    if (block.value != null) {
                        runs.addAll(block.value);
                    }
                } else if (LIST.equals(block.type) && block.items != null) {
                    for (List<Run> item : block.items) {
                        if (item != null) {
                            runs.addAll(item);
                        }
                    }
                }
                for (Run run : runs) {
                    if (run != null && run.creature != null && !run.creature.isEmpty()) {
                        String text = run.text == null ? "" : run.text.trim();
                        if (!result.containsKey(run.creature) || result.get(run.creature).isEmpty()) {
                            result.put(run.creature, text);
                        }
                    }
                }
            }
        }
        return result;
    }

    /* JADX WARN: Can't fix incorrect switch cases order, some code will duplicate */
    public static String toPlainText(List<DescriptionBlock> blocks) {
        char c;
        List<String> lines = new ArrayList<>();
        if (blocks != null) {
            for (DescriptionBlock block : blocks) {
                if (block != null && block.type != null) {
                    String str = block.type;
                    switch (str.hashCode()) {
                        case 104:
                            if (str.equals(HEADING)) {
                                c = 3;
                                break;
                            }
                            c = 65535;
                            break;
                        case 112:
                            if (str.equals(PARAGRAPH)) {
                                c = 1;
                                break;
                            }
                            c = 65535;
                            break;
                        case 3198432:
                            if (str.equals(HEAD)) {
                                c = 0;
                                break;
                            }
                            c = 65535;
                            break;
                        case 3322014:
                            if (str.equals(LIST)) {
                                c = 4;
                                break;
                            }
                            c = 65535;
                            break;
                        case 106436749:
                            if (str.equals(PARAM)) {
                                c = 2;
                                break;
                            }
                            c = 65535;
                            break;
                        case 110115790:
                            if (str.equals(TABLE)) {
                                c = 5;
                                break;
                            }
                            c = 65535;
                            break;
                        default:
                            c = 65535;
                            break;
                    }
                    switch (c) {
                        case 0:
                        case 1:
                            lines.add(runsText(block.runs));
                            break;
                        case Store.SAVE_VERSION /* 2 */:
                            lines.add((runsText(block.label) + " " + runsText(block.value)).trim());
                            break;
                        case 3:
                            lines.add("");
                            lines.add(block.text != null ? block.text : "");
                            break;
                        case 4:
                            if (block.items != null) {
                                for (List<Run> item : block.items) {
                                    lines.add("• " + runsText(item));
                                }
                                break;
                            } else {
                                break;
                            }
                        case 5:
                            if (block.rows != null) {
                                for (List<String> row : block.rows) {
                                    lines.add(join(row, " | "));
                                }
                                break;
                            } else {
                                break;
                            }
                    }
                }
            }
        }
        return join(lines, "\n");
    }

    private static String join(List<String> values, String separator) {
        StringBuilder out = new StringBuilder();
        if (values != null) {
            for (int i = 0; i < values.size(); i++) {
                if (i > 0) {
                    out.append(separator);
                }
                out.append(values.get(i) == null ? "" : values.get(i));
            }
        }
        return out.toString();
    }

    /* JADX WARN: Can't fix incorrect switch cases order, some code will duplicate */
    public JSONObject toJson() {
        char c;
        JSONObject jSONObject = new JSONObject();
        try {
            jSONObject.put("type", this.type);
            String str = this.type;
            switch (str.hashCode()) {
                case 104:
                    if (str.equals(HEADING)) {
                        c = 3;
                        break;
                    }
                    c = 65535;
                    break;
                case 112:
                    if (str.equals(PARAGRAPH)) {
                        c = 1;
                        break;
                    }
                    c = 65535;
                    break;
                case 3198432:
                    if (str.equals(HEAD)) {
                        c = 0;
                        break;
                    }
                    c = 65535;
                    break;
                case 3322014:
                    if (str.equals(LIST)) {
                        c = 4;
                        break;
                    }
                    c = 65535;
                    break;
                case 106436749:
                    if (str.equals(PARAM)) {
                        c = 2;
                        break;
                    }
                    c = 65535;
                    break;
                case 110115790:
                    if (str.equals(TABLE)) {
                        c = 5;
                        break;
                    }
                    c = 65535;
                    break;
                default:
                    c = 65535;
                    break;
            }
            String str2 = "";
            switch (c) {
                case 0:
                case 1:
                    jSONObject.put("runs", runsArray(this.runs));
                    break;
                case Store.SAVE_VERSION /* 2 */:
                    jSONObject.put("label", runsArray(this.label));
                    jSONObject.put("value", runsArray(this.value));
                    break;
                case 3:
                    if (this.text != null) {
                        str2 = this.text;
                    }
                    jSONObject.put("text", str2);
                    break;
                case 4:
                    JSONArray itemArray = new JSONArray();
                    if (this.items != null) {
                        for (List<Run> item : this.items) {
                            itemArray.put(runsArray(item));
                        }
                    }
                    jSONObject.put("items", itemArray);
                    break;
                case 5:
                    jSONObject.put("header", this.header);
                    JSONArray rowArray = new JSONArray();
                    if (this.rows != null) {
                        for (List<String> row : this.rows) {
                            JSONArray cells = new JSONArray();
                            Iterator<String> it = row.iterator();
                            while (it.hasNext()) {
                                String cell = it.next();
                                cells.put(cell == null ? "" : cell);
                            }
                            rowArray.put(cells);
                        }
                    }
                    jSONObject.put("rows", rowArray);
                    break;
            }
        } catch (JSONException e) {
        }
        return jSONObject;
    }

    private static JSONArray runsArray(List<Run> runs) {
        JSONArray array = new JSONArray();
        if (runs != null) {
            for (Run run : runs) {
                if (run != null && run.text != null && !run.text.isEmpty()) {
                    JSONObject object = new JSONObject();
                    try {
                        object.put("text", run.text);
                        if (run.bold) {
                            object.put("bold", true);
                        }
                        if (run.italic) {
                            object.put("italic", true);
                        }
                        if (run.sup) {
                            object.put("sup", true);
                        }
                        if (run.creature != null && !run.creature.isEmpty()) {
                            object.put("creature", run.creature);
                        }
                        if (run.spell != null && !run.spell.isEmpty()) {
                            object.put("spell", run.spell);
                        }
                        if (run.item != null && !run.item.isEmpty()) {
                            object.put("item", run.item);
                        }
                        if (run.bestiary != null && !run.bestiary.isEmpty()) {
                            object.put("bestiary", run.bestiary);
                        }
                        array.put(object);
                    } catch (JSONException e) {
                    }
                }
            }
        }
        return array;
    }

    /* JADX WARN: Can't fix incorrect switch cases order, some code will duplicate */
    public static DescriptionBlock fromJson(JSONObject object) {
        if (object == null) {
            return null;
        }
        String type = object.optString("type", "");
        if (HEAD.equals(type)) {
            List<Run> runs = sanitizeRuns(object.optJSONArray("runs"));
            return runs.isEmpty() ? null : head(runs);
        }
        if (PARAGRAPH.equals(type)) {
            List<Run> runs = sanitizeRuns(object.optJSONArray("runs"));
            return runs.isEmpty() ? null : paragraph(runs);
        }
        if (PARAM.equals(type)) {
            List<Run> label = sanitizeRuns(object.optJSONArray("label"));
            List<Run> value = sanitizeRuns(object.optJSONArray("value"));
            if (!label.isEmpty() || !value.isEmpty()) {
                return param(label, value);
            }
            return null;
        }
        if (HEADING.equals(type)) {
            String text = cleanLegacyText(object.optString("text", "")).trim();
            return text.isEmpty() ? null : heading(text);
        }
        if (LIST.equals(type)) {
            List<List<Run>> items = new ArrayList<>();
            JSONArray array = object.optJSONArray("items");
            if (array != null) {
                for (int i = 0; i < array.length(); i++) {
                    List<Run> runs = sanitizeRuns(array.optJSONArray(i));
                    if (!runs.isEmpty()) {
                        items.add(runs);
                    }
                }
            }
            return items.isEmpty() ? null : list(items);
        }
        if (TABLE.equals(type)) {
            List<List<String>> rows = new ArrayList<>();
            JSONArray array = object.optJSONArray("rows");
            if (array != null) {
                for (int i = 0; i < array.length(); i++) {
                    JSONArray cells = array.optJSONArray(i);
                    if (cells == null) {
                        continue;
                    }
                    List<String> row = new ArrayList<>();
                    boolean any = false;
                    for (int j = 0; j < cells.length(); j++) {
                        String cell = cleanLegacyText(cells.optString(j, ""));
                        row.add(cell);
                        if (!cell.isEmpty()) {
                            any = true;
                        }
                    }
                    if (any) {
                        rows.add(row);
                    }
                }
            }
            return rows.isEmpty() ? null : table(object.optBoolean("header", false), rows);
        }
        return null;
    }

    private static String cleanLegacyText(String value) {
        String text = value == null ? "" : value;
        if (text.indexOf('&') >= 0) {
            text = text.replace("&thinsp;", " ")
                    .replace("&ensp;", " ")
                    .replace("&emsp;", " ");
        }
        return text;
    }

    private static List<Run> sanitizeRuns(JSONArray array) {
        List<Run> runs = new ArrayList<>();
        if (array == null) {
            return runs;
        }
        for (int i = 0; i < array.length(); i++) {
            JSONObject object = array.optJSONObject(i);
            if (object != null) {
                String text = cleanLegacyText(object.optString("text", ""));
                if (!text.isEmpty()) {
                    Run run = new Run(text);
                    run.bold = object.optBoolean("bold", false);
                    run.italic = object.optBoolean("italic", false);
                    run.sup = object.optBoolean("sup", false);
                    run.creature = creaturePath(object.optString("creature", ""));
                    run.spell = spellPath(object.optString("spell", ""));
                    run.item = itemPath(object.optString("item", ""));
                    String bestiary = object.optString("bestiary", "").trim();
                    run.bestiary = isBestiaryFilterHref(bestiary) ? bestiary : "";
                    runs.add(run);
                }
            }
        }
        return runs;
    }

    public static List<DescriptionBlock> sanitize(List<DescriptionBlock> blocks) {
        DescriptionBlock copy;
        List<DescriptionBlock> result = new ArrayList<>();
        if (blocks == null) {
            return result;
        }
        for (DescriptionBlock block : blocks) {
            if (block != null && (copy = fromJson(block.toJson())) != null) {
                result.add(copy);
            }
        }
        return result;
    }

    public static JSONObject storedValue(List<DescriptionBlock> blocks) {
        JSONObject object = new JSONObject();
        JSONArray array = new JSONArray();
        for (DescriptionBlock block : sanitize(blocks)) {
            array.put(block.toJson());
        }
        try {
            object.put("blocks", array);
        } catch (JSONException e) {
        }
        return object;
    }

    public static List<DescriptionBlock> fromStored(Object value) {
        JSONArray array;
        List<DescriptionBlock> blocks = new ArrayList<>();
        if (value instanceof String) {
            return fromText((String) value);
        }
        if (value instanceof JSONArray) {
            JSONArray array2 = (JSONArray) value;
            for (int i = 0; i < array2.length(); i++) {
                DescriptionBlock block = fromJson(array2.optJSONObject(i));
                if (block != null) {
                    blocks.add(block);
                }
            }
            return blocks;
        }
        if ((value instanceof JSONObject) && (array = ((JSONObject) value).optJSONArray("blocks")) != null) {
            for (int i2 = 0; i2 < array.length(); i2++) {
                DescriptionBlock block2 = fromJson(array.optJSONObject(i2));
                if (block2 != null) {
                    blocks.add(block2);
                }
            }
        }
        return blocks;
    }

    public static List<DescriptionBlock> fromText(String source) {
        List<DescriptionBlock> blocks = new ArrayList<>();
        String value = source == null ? "" : source.trim();
        if (value.isEmpty()) {
            return blocks;
        }
        boolean first = true;
        for (String paragraph : value.split("\\n\\s*\\n")) {
            List<String> lines = new ArrayList<>();
            for (String str : paragraph.split("\\n")) {
                String trimmed = str.trim();
                if (!trimmed.isEmpty()) {
                    lines.add(trimmed);
                }
            }
            if (!lines.isEmpty()) {
                if (first) {
                    first = false;
                    if (HEAD_LINE.matcher(lines.get(0)).find()) {
                        List<Run> runs = new ArrayList<>();
                        runs.add(new Run(lines.get(0)));
                        blocks.add(head(runs));
                        lines.remove(0);
                    }
                }
                for (String line : lines) {
                    Matcher matcher = PARAM_LINE.matcher(line);
                    if (matcher.matches()) {
                        List<Run> label = new ArrayList<>();
                        label.add(new Run(matcher.group(1) + ":"));
                        List<Run> content = new ArrayList<>();
                        content.add(new Run(matcher.group(2)));
                        blocks.add(param(label, content));
                    } else {
                        List<Run> runs2 = new ArrayList<>();
                        runs2.add(new Run(line));
                        blocks.add(paragraph(runs2));
                    }
                }
            }
        }
        return blocks;
    }

    public static List<DescriptionBlock> fromHtml(String fragment) {
        Parser parser = new Parser(false);
        parser.parse(fragment == null ? "" : fragment);
        parser.flushText();
        return parser.blocks;
    }

    public static List<DescriptionBlock> fromCreatureHtml(String fragment) {
        Parser parser = new Parser(true);
        parser.parse(fragment == null ? "" : fragment);
        parser.flushText();
        return parser.blocks;
    }

    public static boolean isHeading(String tag) {
        return tag.equals("h1") || tag.equals("h2") || tag.equals("h3") || tag.equals("h4") || tag.equals("h5") || tag.equals("h6");
    }

    /* JADX INFO: Access modifiers changed from: private */
    public static String cleanCell(String raw) {
        String text = raw == null ? "" : raw;
        return text.replace((char) 160, ' ').replace("\u00ad", "").replace("\u200b", "").replace("\ufeff", "").replaceAll("\\s+", " ").trim();
    }

    /* JADX INFO: Access modifiers changed from: private */
    public static String attr(String attrs, String name) {
        if (attrs == null || attrs.isEmpty()) {
            return "";
        }
        Matcher matcher = Pattern.compile("(?i)(?:^|\\s)" + Pattern.quote(name) + "\\s*=\\s*\"([^\"]*)\"").matcher(attrs);
        if (matcher.find()) {
            return matcher.group(1);
        }
        Matcher matcher2 = Pattern.compile("(?i)(?:^|\\s)" + Pattern.quote(name) + "\\s*=\\s*'([^']*)'").matcher(attrs);
        return matcher2.find() ? matcher2.group(1) : "";
    }

    /* JADX INFO: Access modifiers changed from: private */
    public static boolean hasWord(String classes, String word) {
        if (classes == null || classes.isEmpty()) {
            return false;
        }
        for (String part : classes.split("\\s+")) {
            if (part.equals(word)) {
                return true;
            }
        }
        return false;
    }

    static List<Run> cleanRuns(List<Run> raw) {
        List<Run> items = new ArrayList<>();
        if (raw != null) {
            for (Run run : raw) {
                if (run != null) {
                    if (run.br) {
                        if (items.isEmpty() || !items.get(items.size() - 1).text.endsWith("\n")) {
                            items.add(new Run("\n"));
                        }
                    } else {
                        String text = run.text == null ? "" : run.text.replace((char) 160, ' ').replaceAll("\\s+", " ");
                        if (!text.isEmpty()) {
                            Run item = new Run(text);
                            item.bold = run.bold;
                            item.italic = run.italic;
                            item.sup = run.sup;
                            item.creature = run.creature != null ? run.creature : "";
        item.spell = run.spell != null ? run.spell : "";
                            item.item = run.item != null ? run.item : "";
                            item.bestiary = run.bestiary != null ? run.bestiary : "";
                            items.add(item);
                        }
                    }
                }
            }
        }
        List<Run> merged = new ArrayList<>();
        for (Run item2 : items) {
            if (!merged.isEmpty() && merged.get(merged.size() - 1).sameFlags(item2)) {
                StringBuilder sb = new StringBuilder();
                Run run2 = merged.get(merged.size() - 1);
                run2.text = sb.append(run2.text).append(item2.text).toString();
            } else {
                merged.add(item2);
            }
        }
        for (Run item3 : merged) {
            item3.text = item3.text.replaceAll("[ \\t]{2,}", " ").replaceAll(" *\\n *", "\n");
        }
        while (!merged.isEmpty() && stripSpaces(merged.get(0).text).isEmpty()) {
            merged.remove(0);
        }
        while (!merged.isEmpty() && stripSpaces(merged.get(merged.size() - 1).text).isEmpty()) {
            merged.remove(merged.size() - 1);
        }
        if (!merged.isEmpty()) {
            merged.get(0).text = lstripSpaces(merged.get(0).text);
            merged.get(merged.size() - 1).text = rstripSpaces(merged.get(merged.size() - 1).text);
        }
        List<Run> result = new ArrayList<>();
        for (Run item4 : merged) {
            if (!item4.text.isEmpty()) {
                if (!result.isEmpty()) {
                    Run previous = result.get(result.size() - 1);
                    while (!item4.text.isEmpty() && !previous.text.isEmpty() && ((previous.text.charAt(previous.text.length() - 1) == ' ' || previous.text.charAt(previous.text.length() - 1) == '\n') && item4.text.charAt(0) == ' ')) {
                        item4.text = item4.text.substring(1);
                    }
                    if (item4.text.isEmpty()) {
                    }
                }
                result.add(item4);
            }
        }
        return result;
    }

    private static String stripSpaces(String value) {
        return rstripSpaces(lstripSpaces(value));
    }

    private static String lstripSpaces(String value) {
        int index = 0;
        while (index < value.length() && (value.charAt(index) == ' ' || value.charAt(index) == '\n')) {
            index++;
        }
        return value.substring(index);
    }

    private static String rstripSpaces(String value) {
        int index = value.length();
        while (index > 0 && (value.charAt(index - 1) == ' ' || value.charAt(index - 1) == '\n')) {
            index--;
        }
        return value.substring(0, index);
    }
}
