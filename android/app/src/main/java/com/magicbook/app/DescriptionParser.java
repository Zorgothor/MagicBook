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

class TableState {
        boolean header;
        final List<List<String>> rows;

        TableState() {
            this.rows = new ArrayList();
        }
    }

class RowState {
        final List<String> cells;
        boolean header;

        RowState() {
            this.cells = new ArrayList();
        }
    }

class Parser {
        boolean abilities;
        List<String[]> abilityPairs;
        final List<DescriptionBlock> blocks = new ArrayList();
        int bold;
        StringBuilder cell;
        String creatureLink;
        String spellLink;
        String itemLink;
        String bestiaryLink;
        final boolean creatureMode;
        boolean desc;
        int descDepth;
        List<Run> headBuf;
        List<Run> headingRuns;
        int italic;
        int listDepth;
        List<Run> listItem;
        List<List<Run>> listItems;
        boolean paramActive;
        List<Run> paramLabel;
        List<Run> paramValue;
        boolean paramValueStarted;
        RowState row;
        int skipSpans;
        int statDepth;
        List<List<Run>> statParts;
        boolean subsection;
        int sup;
        TableState table;
        List<Run> textRuns;

        Parser(boolean creatureMode) {
            this.creatureMode = creatureMode;
        }

        void parse(String html) {
            int index = 0;
            int length = html.length();
            while (index < length) {
                char current = html.charAt(index);
                if (current == '<') {
                    if (html.startsWith("<!--", index)) {
                        int end = html.indexOf("-->", index + 4);
                        index = end < 0 ? length : end + 3;
                    } else {
                        int close = html.indexOf(62, index + 1);
                        if (close >= 0) {
                            String raw = html.substring(index + 1, close).trim();
                            boolean closing = raw.startsWith("/");
                            if (closing) {
                                raw = raw.substring(1).trim();
                            }
                            boolean self = raw.endsWith("/");
                            if (self) {
                                raw = raw.substring(0, raw.length() - 1).trim();
                            }
                            String tag = raw;
                            String attrs = "";
                            int i = 0;
                            while (true) {
                                if (i >= raw.length()) {
                                    break;
                                }
                                if (!Character.isWhitespace(raw.charAt(i))) {
                                    i++;
                                } else {
                                    tag = raw.substring(0, i);
                                    attrs = raw.substring(i + 1);
                                    break;
                                }
                            }
                            String tag2 = tag.toLowerCase(Locale.ROOT);
                            if (!tag2.isEmpty()) {
                                if (closing) {
                                    end(tag2);
                                } else {
                                    start(tag2, attrs);
                                    if (self) {
                                        end(tag2);
                                    }
                                }
                            }
                            int index2 = close + 1;
                            index = index2;
                        } else {
                            return;
                        }
                    }
                } else {
                    int next = html.indexOf(60, index);
                    if (next < 0) {
                        next = length;
                    }
                    text(DndApi.decodeEntities(html.substring(index, next)));
                    index = next;
                }
            }
        }

        void text(String data) {
            if (data == null || data.isEmpty() || this.skipSpans > 0) {
                return;
            }
            if (this.cell != null) {
                this.cell.append(data);
                return;
            }
            if (this.statParts != null && !this.statParts.isEmpty()) {
                appendText(this.statParts.get(this.statParts.size() - 1), data);
                return;
            }
            if (this.headingRuns != null) {
                appendText(this.headingRuns, data);
                return;
            }
            if (this.headBuf != null) {
                appendText(this.headBuf, data);
                return;
            }
            if (this.paramActive) {
                appendText(this.paramValueStarted ? this.paramValue : this.paramLabel, data);
                return;
            }
            if ((this.desc || this.subsection) && this.listItem != null) {
                appendText(this.listItem, data);
                return;
            }
            if ((this.desc || this.subsection) && this.textRuns != null) {
                appendText(this.textRuns, data);
            } else if (this.desc || this.subsection) {
                this.textRuns = new ArrayList();
                appendText(this.textRuns, data);
            }
        }

        void appendText(List<Run> target, String data) {
            String text = data.replace((char) 160, ' ').replace("\u00ad", "").replace("\u200b", "").replace("\ufeff", "").replaceAll("\\s+", " ");
            if (text.isEmpty() || target == null) {
                return;
            }
            Run run = new Run(text);
            run.bold = this.bold > 0;
            run.italic = this.italic > 0;
            run.sup = this.sup > 0;
            run.creature = this.creatureLink != null ? this.creatureLink : "";
            run.spell = this.spellLink != null ? this.spellLink : "";
            run.item = this.itemLink != null ? this.itemLink : "";
            run.bestiary = this.bestiaryLink != null ? this.bestiaryLink : "";
            target.add(run);
        }

        void br() {
            if (this.cell != null) {
                this.cell.append(' ');
                return;
            }
            Run marker = new Run();
            marker.br = true;
            if (this.statParts != null && !this.statParts.isEmpty()) {
                this.statParts.get(this.statParts.size() - 1).add(marker);
                return;
            }
            if (this.headingRuns != null) {
                this.headingRuns.add(marker);
                return;
            }
            if (this.headBuf != null) {
                this.headBuf.add(marker);
                return;
            }
            if (this.paramActive) {
                (this.paramValueStarted ? this.paramValue : this.paramLabel).add(marker);
                return;
            }
            if (this.listItem != null) {
                this.listItem.add(marker);
                return;
            }
            if (this.textRuns != null) {
                this.textRuns.add(marker);
            } else if (this.desc || this.subsection) {
                this.textRuns = new ArrayList();
                this.textRuns.add(marker);
            }
        }

        /* JADX WARN: Multi-variable type inference failed */
        void start(String str, String str2) {
            if (str.equals("strong") || str.equals("b")) {
                this.bold++;
            } else if (str.equals("em") || str.equals("i")) {
                this.italic++;
            } else if (str.equals("sup")) {
                this.sup++;
            }
            if (str.equals("br")) {
                br();
                return;
            }
            if (str.equals("span")) {
                if (DescriptionBlock.hasWord(DescriptionBlock.attr(str2, "class"), "no-decor")) {
                    this.skipSpans++;
                    return;
                }
                return;
            }
            if (str.equals("a")) {
                if (this.creatureLink == null) {
                    String href = DescriptionBlock.attr(str2, "href");
                    String creaturePath = DescriptionBlock.creaturePath(href);
                    if (!creaturePath.isEmpty()) {
                        this.creatureLink = creaturePath;
                    } else {
                        String spellPath = DescriptionBlock.spellPath(href);
                        if (!spellPath.isEmpty()) {
                            this.spellLink = spellPath;
                        } else {
                            String itemPath = DescriptionBlock.itemPath(href);
                            if (!itemPath.isEmpty()) {
                                this.itemLink = itemPath;
                            } else if (this.bestiaryLink == null
                                    && DescriptionBlock.isBestiaryFilterHref(href)) {
                                this.bestiaryLink = href.trim();
                            }
                        }
                    }
                }
                return;
            }
            if (this.creatureMode) {
                creatureStart(str, str2);
                return;
            }
            if (str.equals("li")) {
                if (!this.desc) {
                    String attr = DescriptionBlock.attr(str2, "class");
                    if (DescriptionBlock.hasWord(attr, "size-type-alignment")) {
                        this.headBuf = new ArrayList();
                        return;
                    } else {
                        if (!DescriptionBlock.hasWord(attr, "subsection")) {
                            this.paramActive = true;
                            this.paramValueStarted = false;
                            this.paramLabel = new ArrayList();
                            this.paramValue = new ArrayList();
                            return;
                        }
                        return;
                    }
                }
                if (this.listItems != null) {
                    this.listItem = new ArrayList();
                    return;
                }
                return;
            }
            if (str.equals("div")) {
                if (!this.desc) {
                    if ("description".equals(DescriptionBlock.attr(str2, "itemprop"))) {
                        this.desc = true;
                        this.descDepth = 0;
                        return;
                    }
                    return;
                }
                this.descDepth++;
                return;
            }
            if (!this.desc) {
                return;
            }
            if (str.equals("blockquote")) {
                flushText();
                this.textRuns = new ArrayList();
                return;
            }
            if (str.equals(DescriptionBlock.PARAGRAPH)) {
                flushText();
                this.textRuns = new ArrayList();
                return;
            }
            if (DescriptionBlock.isHeading(str)) {
                flushText();
                this.headingRuns = new ArrayList();
                return;
            }
            if (str.equals(DescriptionBlock.TABLE)) {
                flushText();
                this.table = new TableState();
                return;
            }
            if (str.equals("ul") || str.equals("ol")) {
                flushText();
                if (this.listItems == null) {
                    this.listItems = new ArrayList();
                    this.listDepth = 1;
                    return;
                } else {
                    this.listDepth++;
                    return;
                }
            }
            if (str.equals("tr") && this.table != null) {
                this.row = new RowState();
                this.row.header = DescriptionBlock.hasWord(DescriptionBlock.attr(str2, "class"), "table_header");
            } else if ((str.equals("td") || str.equals("th")) && this.row != null) {
                this.cell = new StringBuilder();
                if (str.equals("th")) {
                    this.row.header = true;
                }
            }
        }

        /* JADX WARN: Multi-variable type inference failed */
        void creatureStart(String str, String str2) {
            if (str.equals("li")) {
                if (this.subsection && this.listItems != null) {
                    this.listItem = new ArrayList();
                    return;
                }
                if (this.abilities) {
                    return;
                }
                String attr = DescriptionBlock.attr(str2, "class");
                if (DescriptionBlock.hasWord(attr, "size-type-alignment")) {
                    this.headBuf = new ArrayList();
                    return;
                }
                if (DescriptionBlock.hasWord(attr, "abilities")) {
                    this.abilities = true;
                    this.abilityPairs = new ArrayList();
                    return;
                } else {
                    if (DescriptionBlock.hasWord(attr, "subsection")) {
                        this.subsection = true;
                        return;
                    }
                    this.paramActive = true;
                    this.paramValueStarted = false;
                    this.paramLabel = new ArrayList();
                    this.paramValue = new ArrayList();
                    return;
                }
            }
            if (str.equals("div")) {
                if (this.abilities) {
                    if (DescriptionBlock.hasWord(DescriptionBlock.attr(str2, "class"), "stat")) {
                        if (this.statParts == null) {
                            this.statParts = new ArrayList();
                            this.statParts.add(new ArrayList());
                            this.statDepth = 1;
                            return;
                        }
                        return;
                    }
                    if (this.statParts != null) {
                        this.statDepth++;
                        this.statParts.add(new ArrayList());
                        return;
                    }
                    return;
                }
                if (this.subsection && this.textRuns == null) {
                    this.textRuns = new ArrayList();
                    return;
                }
                return;
            }
            if (!this.subsection) {
                return;
            }
            if (str.equals("blockquote")) {
                flushText();
                this.textRuns = new ArrayList();
                return;
            }
            if (str.equals(DescriptionBlock.PARAGRAPH)) {
                flushText();
                this.textRuns = new ArrayList();
                return;
            }
            if (DescriptionBlock.isHeading(str)) {
                flushText();
                this.headingRuns = new ArrayList();
                return;
            }
            if (str.equals(DescriptionBlock.TABLE)) {
                flushText();
                this.table = new TableState();
                return;
            }
            if (str.equals("ul") || str.equals("ol")) {
                flushText();
                if (this.listItems == null) {
                    this.listItems = new ArrayList();
                    this.listDepth = 1;
                    return;
                } else {
                    this.listDepth++;
                    return;
                }
            }
            if (str.equals("tr") && this.table != null) {
                this.row = new RowState();
                this.row.header = DescriptionBlock.hasWord(DescriptionBlock.attr(str2, "class"), "table_header");
            } else if ((str.equals("td") || str.equals("th")) && this.row != null) {
                this.cell = new StringBuilder();
                if (str.equals("th")) {
                    this.row.header = true;
                }
            }
        }

        void end(String tag) {
            if (tag.equals("strong") || tag.equals("b")) {
                this.bold = Math.max(0, this.bold - 1);
                if (this.paramActive) {
                    this.paramValueStarted = true;
                }
            } else if (tag.equals("em") || tag.equals("i")) {
                this.italic = Math.max(0, this.italic - 1);
            } else if (tag.equals("sup")) {
                this.sup = Math.max(0, this.sup - 1);
            } else if (tag.equals("span")) {
                if (this.skipSpans > 0) {
                    this.skipSpans--;
                }
            } else if (tag.equals("a")) {
                this.creatureLink = null;
                this.spellLink = null;
                this.itemLink = null;
                this.bestiaryLink = null;
            } else if (tag.equals("br")) {
                return;
            }
            if (this.creatureMode) {
                creatureEnd(tag);
                return;
            }
            if (tag.equals("li")) {
                if (this.headBuf != null) {
                    List<Run> runs = DescriptionBlock.cleanRuns(this.headBuf);
                    if (!runs.isEmpty()) {
                        this.blocks.add(DescriptionBlock.head(runs));
                    }
                    this.headBuf = null;
                } else if (this.paramActive) {
                    List<Run> labelRuns = DescriptionBlock.cleanRuns(this.paramLabel);
                    List<Run> valueRuns = DescriptionBlock.cleanRuns(this.paramValue);
                    if (!labelRuns.isEmpty()) {
                        this.blocks.add(DescriptionBlock.param(labelRuns, valueRuns));
                    } else if (!valueRuns.isEmpty()) {
                        this.blocks.add(DescriptionBlock.paragraph(valueRuns));
                    }
                    this.paramActive = false;
                    this.paramValueStarted = false;
                } else if (this.listItem != null) {
                    List<Run> runs2 = DescriptionBlock.cleanRuns(this.listItem);
                    if (!runs2.isEmpty() && this.listItems != null) {
                        this.listItems.add(runs2);
                    }
                    this.listItem = null;
                }
                flushText();
                return;
            }
            if (tag.equals("blockquote")) {
                flushText();
                return;
            }
            if (tag.equals(DescriptionBlock.PARAGRAPH) && this.textRuns != null) {
                List<Run> runs3 = DescriptionBlock.cleanRuns(this.textRuns);
                if (!runs3.isEmpty()) {
                    this.blocks.add(DescriptionBlock.paragraph(runs3));
                }
                this.textRuns = null;
                return;
            }
            if (DescriptionBlock.isHeading(tag) && this.headingRuns != null) {
                String value = DescriptionBlock.runsText(DescriptionBlock.cleanRuns(this.headingRuns)).trim();
                if (!value.isEmpty()) {
                    this.blocks.add(DescriptionBlock.heading(value));
                }
                this.headingRuns = null;
                return;
            }
            if ((tag.equals("td") || tag.equals("th")) && this.cell != null && this.row != null) {
                String value2 = DescriptionBlock.cleanCell(this.cell.toString());
                this.row.cells.add(value2);
                if (this.row.header && this.table != null) {
                    this.table.header = true;
                }
                this.cell = null;
                return;
            }
            if (tag.equals("tr") && this.row != null && this.table != null) {
                boolean any = false;
                Iterator<String> it = this.row.cells.iterator();
                while (true) {
                    if (!it.hasNext()) {
                        break;
                    }
                    String value3 = it.next();
                    if (!value3.isEmpty()) {
                        any = true;
                        break;
                    }
                }
                if (any) {
                    this.table.rows.add(this.row.cells);
                }
                this.row = null;
                return;
            }
            if (tag.equals(DescriptionBlock.TABLE) && this.table != null) {
                if (!this.table.rows.isEmpty()) {
                    this.blocks.add(DescriptionBlock.table(this.table.header, this.table.rows));
                }
                this.table = null;
                return;
            }
            if ((tag.equals("ul") || tag.equals("ol")) && this.listItems != null) {
                this.listDepth--;
                if (this.listDepth <= 0) {
                    if (!this.listItems.isEmpty()) {
                        this.blocks.add(DescriptionBlock.list(this.listItems));
                    }
                    this.listItems = null;
                    this.listDepth = 0;
                    return;
                }
                return;
            }
            if (tag.equals("div") && this.desc) {
                if (this.descDepth <= 0) {
                    flushText();
                    this.desc = false;
                } else {
                    this.descDepth--;
                }
            }
        }

        void creatureEnd(String tag) {
            if (tag.equals("li")) {
                if (this.listItem != null && this.listItems != null) {
                    List<Run> runs = DescriptionBlock.cleanRuns(this.listItem);
                    if (!runs.isEmpty()) {
                        this.listItems.add(runs);
                    }
                    this.listItem = null;
                    return;
                }
                if (this.headBuf != null) {
                    List<Run> runs2 = DescriptionBlock.cleanRuns(this.headBuf);
                    if (!runs2.isEmpty()) {
                        this.blocks.add(DescriptionBlock.head(runs2));
                    }
                    this.headBuf = null;
                    return;
                }
                if (this.abilities) {
                    flushAbilities();
                    return;
                }
                if (this.paramActive) {
                    List<Run> labelRuns = DescriptionBlock.cleanRuns(this.paramLabel);
                    List<Run> valueRuns = DescriptionBlock.cleanRuns(this.paramValue);
                    if (!labelRuns.isEmpty()) {
                        this.blocks.add(DescriptionBlock.param(labelRuns, valueRuns));
                    } else if (!valueRuns.isEmpty()) {
                        this.blocks.add(DescriptionBlock.paragraph(valueRuns));
                    }
                    this.paramActive = false;
                    this.paramValueStarted = false;
                    return;
                }
                if (this.subsection) {
                    flushText();
                    this.subsection = false;
                    return;
                }
                return;
            }
            if (tag.equals("div")) {
                if (this.abilities) {
                    if (this.statParts != null) {
                        this.statDepth--;
                        if (this.statDepth <= 0) {
                            flushStat();
                            return;
                        }
                        return;
                    }
                    return;
                }
                if (this.subsection) {
                    flushText();
                    return;
                }
                return;
            }
            if (!this.subsection) {
                return;
            }
            if (tag.equals("blockquote")) {
                flushText();
                return;
            }
            if (tag.equals(DescriptionBlock.PARAGRAPH)) {
                flushText();
                return;
            }
            if (DescriptionBlock.isHeading(tag) && this.headingRuns != null) {
                String value = DescriptionBlock.runsText(DescriptionBlock.cleanRuns(this.headingRuns)).trim();
                if (!value.isEmpty()) {
                    this.blocks.add(DescriptionBlock.heading(value));
                }
                this.headingRuns = null;
                return;
            }
            if ((tag.equals("td") || tag.equals("th")) && this.cell != null && this.row != null) {
                String value2 = DescriptionBlock.cleanCell(this.cell.toString());
                this.row.cells.add(value2);
                if (this.row.header && this.table != null) {
                    this.table.header = true;
                }
                this.cell = null;
                return;
            }
            if (tag.equals("tr") && this.row != null && this.table != null) {
                boolean any = false;
                Iterator<String> it = this.row.cells.iterator();
                while (true) {
                    if (!it.hasNext()) {
                        break;
                    }
                    String value3 = it.next();
                    if (!value3.isEmpty()) {
                        any = true;
                        break;
                    }
                }
                if (any) {
                    this.table.rows.add(this.row.cells);
                }
                this.row = null;
                return;
            }
            if (tag.equals(DescriptionBlock.TABLE) && this.table != null) {
                if (!this.table.rows.isEmpty()) {
                    this.blocks.add(DescriptionBlock.table(this.table.header, this.table.rows));
                }
                this.table = null;
            } else if ((tag.equals("ul") || tag.equals("ol")) && this.listItems != null) {
                this.listDepth--;
                if (this.listDepth <= 0) {
                    if (!this.listItems.isEmpty()) {
                        this.blocks.add(DescriptionBlock.list(this.listItems));
                    }
                    this.listItems = null;
                    this.listDepth = 0;
                }
            }
        }

        void flushText() {
            if (this.textRuns != null) {
                List<Run> runs = DescriptionBlock.cleanRuns(this.textRuns);
                if (!runs.isEmpty()) {
                    this.blocks.add(DescriptionBlock.paragraph(runs));
                }
                this.textRuns = null;
            }
        }

        void flushStat() {
            if (this.statParts != null) {
                List<String> parts = new ArrayList<>();
                for (List<Run> part : this.statParts) {
                    String value = DescriptionBlock.runsText(DescriptionBlock.cleanRuns(part)).trim();
                    if (!value.isEmpty()) {
                        parts.add(value);
                    }
                }
                if (this.abilityPairs != null && !parts.isEmpty()) {
                    List<String[]> list = this.abilityPairs;
                    String[] strArr = new String[2];
                    strArr[0] = parts.get(0);
                    strArr[1] = parts.size() > 1 ? parts.get(1) : "";
                    list.add(strArr);
                }
            }
            this.statParts = null;
            this.statDepth = 0;
        }

        void flushAbilities() {
            if (this.abilityPairs != null && !this.abilityPairs.isEmpty()) {
                List<String> arrayList = new ArrayList<>();
                List<String> arrayList2 = new ArrayList<>();
                for (String[] pair : this.abilityPairs) {
                    arrayList.add(pair[0]);
                    arrayList2.add(pair[1]);
                }
                List<List<String>> rows = new ArrayList<>();
                rows.add(arrayList);
                rows.add(arrayList2);
                this.blocks.add(DescriptionBlock.table(true, rows));
            }
            this.abilityPairs = null;
            this.abilities = false;
        }
    }

    /* JADX INFO: Access modifiers changed from: private */
