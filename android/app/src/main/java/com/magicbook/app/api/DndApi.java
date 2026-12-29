package com.magicbook.app.api;

import com.magicbook.app.DescriptionBlock;

import com.magicbook.app.data.Store;
import com.magicbook.app.data.Spell;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import org.json.JSONArray;
import org.json.JSONObject;

public final class DndApi {
    public static final String CONNECTION_ERROR_TEXT = "Не удалось подключиться к dnd.su";
    private static final String LIST_URL = "https://dnd.su/piece/spells/index-list/";
    private static final String PAGE_URL = "https://dnd.su/spells/";
    private static final String USER_AGENT = "Mozilla/5.0 (Linux; Android 13; MagicBook)";
    private static final String[] CREATURE_SITES = {"https://5e14.dnd.su", "https://dnd.su"};
    private static final Pattern LIST_PATTERN = Pattern.compile("window\\.LIST\\s*=\\s*(\\{.*\\})\\s*;?\\s*</script>", 32);
    private static final Pattern BODY_PATTERN = Pattern.compile("<div class=\"card__body new-article\"[^>]*>(.*?)</div>\\s*<div class=\"card__footer\">", 32);
    private static final Pattern COPY_PATTERN = Pattern.compile("<span[^>]*data-copy=\"([^\"]+)\"", 32);
    private static final Pattern H1_PATTERN = Pattern.compile("<h1[^>]*>(.*?)</h1>", 32);
    private static final Pattern TITLE_PATTERN = Pattern.compile("<title[^>]*>(.*?)</title>", 32);

    public static class Creature {
        public final List<DescriptionBlock> blocks;
        public final String link;
        public final String name;

        Creature(String name, String link, List<DescriptionBlock> blocks) {
            this.name = name == null ? "" : name;
            this.link = link != null ? link : "";
            this.blocks = blocks == null ? new ArrayList() : new ArrayList(blocks);
        }
    }

    private DndApi() {
    }

    public static boolean checkOnline() {
        try {
            download(PAGE_URL, 8);
            return true;
        } catch (Exception e) {
            return false;
        }
    }

    public static List<Spell> fetchSpells() throws IOException {
        int level;
        String data = download(LIST_URL, 25);
        Matcher matcher = LIST_PATTERN.matcher(data);
        if (!matcher.find()) {
            throw new IOException("Список заклинаний не найден");
        }
        try {
            JSONObject payload = new JSONObject(matcher.group(1));
            JSONArray cards = payload.optJSONArray("cards");
            List<Spell> spells = new ArrayList<>();
            if (cards == null) {
                return spells;
            }
            int i = 0;
            while (i < cards.length()) {
                JSONObject card = cards.optJSONObject(i);
                if (card != null) {
                    String title = card.optString("title", "").trim();
                    if (!title.isEmpty()) {
                        String levelRaw = card.optString("level", "1").trim();
                        boolean isCurse = levelRaw.toLowerCase(Locale.ROOT).equals("заговор")
                                || card.optInt("item_prefix", -1) == 0;
                        if (isCurse) {
                            level = 0;
                        } else {
                            try {
                                level = Integer.parseInt(levelRaw);
                            } catch (NumberFormatException e) {
                                level = 1;
                            }
                        }
                        String link = card.optString("link", "").trim();
                        spells.add(new Spell(i + 1, title, level, isCurse, link));
                    }
                }
                i++;
            }
            return spells;
        } catch (Exception exception) {
            throw new IOException("Ошибка разбора списка заклинаний", exception);
        }
    }

    public static List<DescriptionBlock> fetchDescription(String link) throws IOException {
        if (link == null || link.trim().isEmpty()) {
            return null;
        }
        String data = download(absoluteUrl(link), 25);
        String body = articleBody(data);
        if (body == null) {
            return null;
        }
        List<DescriptionBlock> blocks = DescriptionBlock.fromHtml(body);
        if (blocks.isEmpty()) {
            return null;
        }
        return blocks;
    }

    static String articleBody(String page) {
        if (page == null) {
            return null;
        }
        Matcher matcher = BODY_PATTERN.matcher(page);
        return matcher.find() ? matcher.group(1) : null;
    }

    public static Creature fetchCreature(String path) throws IOException {
        return fetchCreature(path, CREATURE_SITES);
    }

    public static Creature fetchCreature(String path, String[] sites) throws IOException {
        String key = DescriptionBlock.creaturePath(path);
        if (key.isEmpty()) {
            return null;
        }
        IOException error = null;
        for (String site : sites) {
            try {
                String data = download(site + key, 25);
                String body = articleBody(data);
                if (body == null) {
                    continue;
                }
                List<DescriptionBlock> blocks = DescriptionBlock.fromCreatureHtml(body);
                if (!blocks.isEmpty()) {
                    String name = pageName(data);
                    return new Creature(name.isEmpty() ? key : name, key, blocks);
                }
            } catch (IOException exception) {
                error = exception;
            }
        }
        if (error == null) {
            return null;
        }
        throw error;
    }

    static String creatureName(String page) {
        return pageName(page);
    }

    static String pageName(String page) {
        String source = page == null ? "" : page;
        Matcher matcher = COPY_PATTERN.matcher(source);
        if (!matcher.find()) {
            matcher = H1_PATTERN.matcher(source);
            if (!matcher.find()) {
                matcher = TITLE_PATTERN.matcher(source);
                if (!matcher.find()) {
                    return "";
                }
            }
        }
        String name = decodeEntities(matcher.group(1).replaceAll("<[^>]+>", " "));
        String name2 = name.replace((char) 160, ' ').replaceAll("\\s+", " ").trim();
        String[] strArr = {" — ", " – ", " / "};
        for (int i = 0; i < 3; i++) {
            String separator = strArr[i];
            int index = name2.indexOf(separator);
            if (index >= 0) {
                name2 = name2.substring(0, index).trim();
            }
        }
        return name2;
    }

    public static String absoluteUrl(String link) {
        String value = link == null ? "" : link.trim();
        if (value.startsWith("http://") || value.startsWith("https://")) {
            return value;
        }
        if (!value.startsWith("/")) {
            value = "/" + value;
        }
        return "https://dnd.su" + value;
    }

    static String download(String url, int timeoutSeconds) throws IOException {
        HttpURLConnection connection = null;
        try {
            connection = (HttpURLConnection) new URL(url).openConnection();
            connection.setConnectTimeout(timeoutSeconds * 1000);
            connection.setReadTimeout(timeoutSeconds * 1000);
            connection.setInstanceFollowRedirects(true);
            connection.setRequestProperty("User-Agent", USER_AGENT);
            connection.setRequestProperty("Accept-Encoding", "identity");
            connection.setRequestProperty("Accept", "text/html,application/json,*/*");
            int code = connection.getResponseCode();
            if (code < 200 || code >= 300) {
                throw new IOException("HTTP " + code);
            }
            InputStream input = connection.getInputStream();
            try {
                ByteArrayOutputStream output = new ByteArrayOutputStream();
                byte[] buffer = new byte[16384];
                while (true) {
                    int read = input.read(buffer);
                    if (read == -1) {
                        break;
                    }
                    output.write(buffer, 0, read);
                }
                String str = new String(output.toByteArray(), StandardCharsets.UTF_8);
                if (input != null) {
                    input.close();
                }
                return str;
            } finally {
            }
        } finally {
            if (connection != null) {
                connection.disconnect();
            }
        }
    }

    static String htmlToText(String fragment) {
        String text = fragment.replaceAll("(?i)<br\\s*/?>", "\n");
        String text2 = decodeEntities(text.replaceAll("(?i)</p\\s*>", "\n\n").replaceAll("(?i)<p[^>]*>", "").replaceAll("(?i)<li[^>]*>", "\n").replaceAll("(?i)</li\\s*>", "").replaceAll("(?i)<h[1-6][^>]*>", "\n\n").replaceAll("(?i)</h[1-6]\\s*>", "\n").replaceAll("<[^>]+>", "")).replace((char) 160, ' ');
        StringBuilder cleaned = new StringBuilder();
        for (String line : text2.split("\n", -1)) {
            if (cleaned.length() > 0) {
                cleaned.append('\n');
            }
            cleaned.append(line.trim());
        }
        String text3 = cleaned.toString();
        return text3.replaceAll("\n{3,}", "\n\n").trim();
    }

    /* JADX WARN: Removed duplicated region for block: B:15:0x0061  */
    /* JADX WARN: Removed duplicated region for block: B:17:0x0068  */
    /* JADX WARN: Removed duplicated region for block: B:20:0x006e  */
    /*
        Code decompiled incorrectly, please refer to instructions dump.
        To view partially-correct add '--show-bad-code' argument
    */
    public static String decodeEntities(String string) {
        /*
            java.lang.String r0 = "&(#x?[0-9a-fA-F]+|[a-zA-Z]+);"
            java.util.regex.Pattern r0 = java.util.regex.Pattern.compile(r0)
            java.util.regex.Matcher r1 = r0.matcher(r8)
            java.lang.StringBuffer r2 = new java.lang.StringBuffer
            r2.<init>()
        Lf:
            boolean r3 = r1.find()
            if (r3 == 0) goto L77
            r3 = 1
            java.lang.String r4 = r1.group(r3)
            r5 = 0
            java.lang.String r6 = "#x"
            boolean r6 = r4.startsWith(r6)     // Catch: java.lang.Exception -> L5d
            if (r6 != 0) goto L47
            java.lang.String r6 = "#X"
            boolean r6 = r4.startsWith(r6)     // Catch: java.lang.Exception -> L5d
            if (r6 == 0) goto L2c
            goto L47
        L2c:
            java.lang.String r6 = "#"
            boolean r6 = r4.startsWith(r6)     // Catch: java.lang.Exception -> L5d
            if (r6 == 0) goto L5c
            java.lang.String r6 = new java.lang.String     // Catch: java.lang.Exception -> L5d
            java.lang.String r3 = r4.substring(r3)     // Catch: java.lang.Exception -> L5d
            int r3 = java.lang.Integer.parseInt(r3)     // Catch: java.lang.Exception -> L5d
            char[] r3 = java.lang.Character.toChars(r3)     // Catch: java.lang.Exception -> L5d
            r6.<init>(r3)     // Catch: java.lang.Exception -> L5d
            r5 = r6
            goto L5c
        L47:
            java.lang.String r3 = new java.lang.String     // Catch: java.lang.Exception -> L5d
            r6 = 2
            java.lang.String r6 = r4.substring(r6)     // Catch: java.lang.Exception -> L5d
            r7 = 16
            int r6 = java.lang.Integer.parseInt(r6, r7)     // Catch: java.lang.Exception -> L5d
            char[] r6 = java.lang.Character.toChars(r6)     // Catch: java.lang.Exception -> L5d
            r3.<init>(r6)     // Catch: java.lang.Exception -> L5d
            r5 = r3
        L5c:
            goto L5f
        L5d:
            r3 = move-exception
            r5 = 0
        L5f:
            if (r5 != 0) goto L65
            java.lang.String r5 = namedEntity(r4)
        L65:
            if (r5 != 0) goto L6e
            r3 = 0
            java.lang.String r3 = r1.group(r3)
            goto L6f
        L6e:
            r3 = r5
        L6f:
            java.lang.String r3 = java.util.regex.Matcher.quoteReplacement(r3)
            r1.appendReplacement(r2, r3)
            goto Lf
        L77:
            r1.appendTail(r2)
            java.lang.String r3 = r2.toString()
            return r3
        */
        Matcher matcher = Pattern.compile("&(#x?[0-9a-fA-F]+|[a-zA-Z]+);").matcher(string);
        StringBuffer out = new StringBuffer();
        while (matcher.find()) {
            String entity = matcher.group(1);
            String replacement = null;
            try {
                if (entity.startsWith("#x") || entity.startsWith("#X")) {
                    replacement = new String(Character.toChars(Integer.parseInt(entity.substring(2), 16)));
                } else if (entity.startsWith("#")) {
                    replacement = new String(Character.toChars(Integer.parseInt(entity.substring(1))));
                }
            } catch (Exception e) {
                replacement = null;
            }
            if (replacement == null) {
                replacement = namedEntity(entity);
            }
            if (replacement == null) {
                replacement = matcher.group(0);
            }
            matcher.appendReplacement(out, Matcher.quoteReplacement(replacement));
        }
        matcher.appendTail(out);
        return out.toString();
    }

    /* JADX WARN: Can't fix incorrect switch cases order, some code will duplicate */
    private static String namedEntity(String entity) {
        char c;
        String lowerCase = entity.toLowerCase(Locale.ROOT);
        if ("thinsp".equals(lowerCase) || "ensp".equals(lowerCase)
                || "emsp".equals(lowerCase)) {
            return " ";
        }
        switch (lowerCase.hashCode()) {
            case -1220935388:
                if (lowerCase.equals("hellip")) {
                    c = 11;
                    break;
                }
                c = 65535;
                break;
            case 3309:
                if (lowerCase.equals("gt")) {
                    c = 2;
                    break;
                }
                c = 65535;
                break;
            case 3464:
                if (lowerCase.equals("lt")) {
                    c = 1;
                    break;
                }
                c = 65535;
                break;
            case 96708:
                if (lowerCase.equals("amp")) {
                    c = 0;
                    break;
                }
                c = 65535;
                break;
            case 99334:
                if (lowerCase.equals("deg")) {
                    c = 17;
                    break;
                }
                c = 65535;
                break;
            case 113860:
                if (lowerCase.equals("shy")) {
                    c = 6;
                    break;
                }
                c = 65535;
                break;
            case 3000915:
                if (lowerCase.equals("apos")) {
                    c = 4;
                    break;
                }
                c = 65535;
                break;
            case 3059573:
                if (lowerCase.equals("copy")) {
                    c = 16;
                    break;
                }
                c = 65535;
                break;
            case 3374865:
                if (lowerCase.equals("nbsp")) {
                    c = 5;
                    break;
                }
                c = 65535;
                break;
            case 3482377:
                if (lowerCase.equals("quot")) {
                    c = 3;
                    break;
                }
                c = 65535;
                break;
            case 102742326:
                if (lowerCase.equals("laquo")) {
                    c = '\t';
                    break;
                }
                c = 65535;
                break;
            case 102831699:
                if (lowerCase.equals("ldquo")) {
                    c = 14;
                    break;
                }
                c = 65535;
                break;
            case 103278564:
                if (lowerCase.equals("lsquo")) {
                    c = '\f';
                    break;
                }
                c = 65535;
                break;
            case 103739775:
                if (lowerCase.equals("mdash")) {
                    c = 7;
                    break;
                }
                c = 65535;
                break;
            case 104663296:
                if (lowerCase.equals("ndash")) {
                    c = '\b';
                    break;
                }
                c = 65535;
                break;
            case 108283452:
                if (lowerCase.equals("raquo")) {
                    c = '\n';
                    break;
                }
                c = 65535;
                break;
            case 108372825:
                if (lowerCase.equals("rdquo")) {
                    c = 15;
                    break;
                }
                c = 65535;
                break;
            case 108819690:
                if (lowerCase.equals("rsquo")) {
                    c = '\r';
                    break;
                }
                c = 65535;
                break;
            case 110364486:
                if (lowerCase.equals("times")) {
                    c = 18;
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
                return "&";
            case 1:
                return "<";
            case Store.SAVE_VERSION /* 2 */:
                return ">";
            case 3:
                return "\"";
            case 4:
                return "'";
            case 5:
                return " ";
            case 6:
                return "\u00ad";
            case 7:
                return "—";
            case '\b':
                return "–";
            case '\t':
                return "«";
            case '\n':
                return "»";
            case 11:
                return "…";
            case '\f':
                return "‘";
            case '\r':
                return "’";
            case 14:
                return "“";
            case 15:
                return "”";
            case 16:
                return "©";
            case 17:
                return "°";
            case 18:
                return "×";
            default:
                return null;
        }
    }
}
