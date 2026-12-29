package com.magicbook.app.api;

import java.io.BufferedReader;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import org.json.JSONArray;
import org.json.JSONObject;

/** Проверка стабильных релизов MagicBook на GitHub. */
public final class UpdateService {
    public static final String API_URL =
            "https://api.github.com/repos/Zorgothor/MagicBook/releases/latest";
    public static final String SUMMARY_MARKER = "<!-- app-summary-end -->";

    public static final class Asset {
        public final String name;
        public final String url;

        Asset(String name, String url) {
            this.name = name;
            this.url = url;
        }
    }

    public static final class Release {
        public final String tag;
        public final String version;
        public final String name;
        public final String body;
        public final String htmlUrl;
        public final List<Asset> assets;

        Release(String tag, String version, String name, String body,
                String htmlUrl, List<Asset> assets) {
            this.tag = tag;
            this.version = version;
            this.name = name;
            this.body = body;
            this.htmlUrl = htmlUrl;
            this.assets = assets;
        }
    }

    private UpdateService() {
    }

    /** Короткий текст для окна обновления из тела релиза GitHub. */
    public static String releaseNotes(String body) {
        String text = body == null ? "" : body.trim();
        int marker = text.indexOf(SUMMARY_MARKER);
        if (marker >= 0) {
            text = text.substring(0, marker).trim();
        }
        return text;
    }

    public static int[] parseVersion(String value) {
        String text = value == null ? "" : value.trim();
        if (text.startsWith("v") || text.startsWith("V")) {
            text = text.substring(1);
        }
        if (text.isEmpty()) {
            return null;
        }
        String[] parts = text.split("\\.");
        if (parts.length < 1 || parts.length > 3) {
            return null;
        }
        int[] result = new int[3];
        for (int i = 0; i < parts.length; i++) {
            if (!parts[i].matches("\\d+")) {
                return null;
            }
            try {
                result[i] = Integer.parseInt(parts[i]);
            } catch (NumberFormatException e) {
                return null;
            }
        }
        return result;
    }

    public static boolean isNewer(String current, String latest) {
        int[] currentVersion = parseVersion(current);
        int[] latestVersion = parseVersion(latest);
        if (currentVersion == null || latestVersion == null) {
            return false;
        }
        for (int i = 0; i < 3; i++) {
            if (latestVersion[i] != currentVersion[i]) {
                return latestVersion[i] > currentVersion[i];
            }
        }
        return false;
    }

    public static Release fetchLatest() {
        HttpURLConnection connection = null;
        try {
            connection = (HttpURLConnection) new URL(API_URL).openConnection();
            connection.setRequestMethod("GET");
            connection.setConnectTimeout(8000);
            connection.setReadTimeout(8000);
            connection.setRequestProperty("User-Agent",
                    "MagicBook-Updater");
            connection.setRequestProperty("Accept",
                    "application/vnd.github+json");
            if (connection.getResponseCode() != 200) {
                return null;
            }
            String text = read(connection.getInputStream());
            return parse(text);
        } catch (Exception e) {
            return null;
        } finally {
            if (connection != null) {
                connection.disconnect();
            }
        }
    }

    public static Release parse(String text) {
        try {
            JSONObject root = new JSONObject(text);
            if (root.optBoolean("draft", false)
                    || root.optBoolean("prerelease", false)) {
                return null;
            }
            String tag = root.optString("tag_name", "").trim();
            int[] version = parseVersion(tag);
            String htmlUrl = root.optString("html_url", "").trim();
            if (version == null || htmlUrl.isEmpty()
                    || !htmlUrl.startsWith(
                            "https://github.com/Zorgothor/MagicBook/releases/")) {
                return null;
            }
            List<Asset> assets = new ArrayList<>();
            JSONArray array = root.optJSONArray("assets");
            if (array != null) {
                for (int i = 0; i < array.length(); i++) {
                    JSONObject item = array.optJSONObject(i);
                    if (item == null) {
                        continue;
                    }
                    String name = item.optString("name", "").trim();
                    String url = item.optString(
                            "browser_download_url", "").trim();
                    if (!name.isEmpty() && !url.isEmpty()) {
                        assets.add(new Asset(name, url));
                    }
                }
            }
            String versionText = tag.startsWith("v") || tag.startsWith("V")
                    ? tag.substring(1) : tag;
            return new Release(tag, versionText,
                    root.optString("name", tag).trim(),
                    root.optString("body", ""),
                    htmlUrl, assets);
        } catch (Exception e) {
            return null;
        }
    }

    public static Asset pickAsset(Release release, String platform) {
        if (release == null) {
            return null;
        }
        if ("windows".equals(platform)) {
            for (String preferred : new String[]{
                    "magicbook-setup.exe", "magicbook.exe"}) {
                for (Asset asset : release.assets) {
                    if (asset.name.toLowerCase().equals(preferred)) {
                        return asset;
                    }
                }
            }
            for (Asset asset : release.assets) {
                if (asset.name.toLowerCase().endsWith(".exe")) {
                    return asset;
                }
            }
            return null;
        }
        if ("android".equals(platform)) {
            for (Asset asset : release.assets) {
                if (asset.name.toLowerCase().endsWith(".apk")) {
                    return asset;
                }
            }
        }
        return null;
    }

    private static String read(InputStream stream) throws Exception {
        BufferedReader reader = new BufferedReader(
                new InputStreamReader(stream, StandardCharsets.UTF_8));
        StringBuilder text = new StringBuilder();
        String line;
        while ((line = reader.readLine()) != null) {
            text.append(line).append('\n');
        }
        reader.close();
        return text.toString();
    }
}
