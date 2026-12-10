package com.magicbook.app;

import com.magicbook.app.ui.Ui;
import com.magicbook.app.ui.FlowLayout;
import com.magicbook.app.ui.BookDialog;
import com.magicbook.app.ui.SpellSheet;
import com.magicbook.app.ui.SpellRowsAdapter;
import com.magicbook.app.ui.SuggestionsAdapter;
import com.magicbook.app.data.Store;
import com.magicbook.app.data.Spell;
import com.magicbook.app.api.DndApi;
import com.magicbook.app.api.UpdateService;
import com.magicbook.app.screens.BestiaryScreen;
import com.magicbook.app.screens.DmToolsScreen;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.DialogInterface;
import android.content.Intent;
import android.graphics.Color;
import android.graphics.drawable.ColorDrawable;
import android.net.Uri;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.text.Editable;
import android.text.TextUtils;
import android.text.TextWatcher;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.Window;
import android.view.inputmethod.InputMethodManager;
import android.widget.AdapterView;
import android.widget.EditText;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.ListAdapter;
import android.widget.ListView;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;
import java.io.File;
import java.util.ArrayList;
import java.util.Collection;
import java.util.Collections;
import java.util.Comparator;
import java.util.HashMap;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

final class SceneIntegration {
    private final MainActivity host;

    SceneIntegration(MainActivity host) {
        this.host = host;
    }

    private void addCreatureToSceneWithHealth(final String sceneId, final String link,
                                              final String name,
                                              final Runnable afterAdd) {
        String path = DescriptionBlock.creaturePath(link);
        final String key = path.isEmpty()
                ? (link == null ? "" : link.trim()) : path;
        if (key.isEmpty()) {
            return;
        }
        Integer cached = host.creatureHpCache.get(key);
        if (cached != null && cached.intValue() > 0
                && host.store.getCreature(key) != null) {
            host.store.addCreatureToScene(sceneId, key, name, cached.intValue());
            if (afterAdd != null) {
                afterAdd.run();
            }
            return;
        }
        Store.Creature stored = host.store.getCreature(key);
        if (stored != null) {
            int hp = Store.creatureHitPoints(stored.blocks);
            if (hp > 0) {
                host.creatureHpCache.put(key, hp);
                host.store.addCreatureToScene(sceneId, key, name, hp);
                if (afterAdd != null) {
                    afterAdd.run();
                }
                return;
            }
        }
        Toast.makeText(host, "Загрузка характеристик…", Toast.LENGTH_SHORT).show();
        host.executor.execute(new Runnable() {
            @Override
            public void run() {
                DndApi.Creature loaded = null;
                try {
                    loaded = DndApi.fetchCreature(key);
                } catch (Exception e) {
                    loaded = null;
                }
                final DndApi.Creature result = loaded;
                host.main.post(new Runnable() {
                    @Override
                    public void run() {
                        int hp = result == null
                                ? -1 : Store.creatureHitPoints(result.blocks);
                        if (result != null && result.blocks != null
                                && !result.blocks.isEmpty()) {
                            host.store.setCreature(key,
                                    result.name == null ? name : result.name,
                                    result.blocks);
                            host.store.save();
                        }
                        if (hp > 0) {
                            host.creatureHpCache.put(key, hp);
                        }
                        if (hp <= 0 && cached != null) {
                            hp = cached.intValue();
                        }
                        host.store.addCreatureToScene(sceneId, key, name, hp);
                        if (hp <= 0) {
                            Toast.makeText(host,
                                    "Не удалось определить здоровье",
                                    Toast.LENGTH_SHORT).show();
                        }
                        if (afterAdd != null) {
                            afterAdd.run();
                        }
                    }
                });
            }
        });
    }
    public void ensureSceneHealth(final String sceneId) {
        Store.Scene scene = host.store.getScene(sceneId);
        if (scene == null) {
            return;
        }
        final Map<String, Integer> cached = new HashMap<>();
        final List<String> missing = new ArrayList<>();
        for (Store.SceneCreature creature : scene.creatures) {
            String link = creature.link;
            if (link == null || link.isEmpty()) {
                continue;
            }
            if (creature.maxHp > 0 && host.store.getCreature(link) != null) {
                continue;
            }
            Integer value = host.creatureHpCache.get(link);
            if (value != null && value.intValue() > 0) {
                cached.put(link, value);
                continue;
            }
            if (host.sceneHpLoading.contains(link) || missing.contains(link)) {
                continue;
            }
            missing.add(link);
        }
        if (!cached.isEmpty()) {
            final int cachedChanged = host.store.fillSceneHealth(sceneId, cached);
            if (cachedChanged > 0 && "dm-tools".equals(host.currentSection)
                    && host.dmToolsScreen != null
                    && host.dmToolsScreen.isShowingScene(sceneId)) {
                host.main.post(new Runnable() {
                    @Override
                    public void run() {
                        if ("dm-tools".equals(host.currentSection)
                                && host.dmToolsScreen != null
                                && host.dmToolsScreen.isShowingScene(sceneId)) {
                            host.dmToolsScreen.openScene(sceneId);
                        }
                    }
                });
            }
        }
        if (missing.isEmpty()) {
            return;
        }
        host.sceneHpLoading.addAll(missing);
        host.executor.execute(new Runnable() {
            @Override
            public void run() {
                final Map<String, Integer> found = new HashMap<>();
                final Map<String, DndApi.Creature> fetched = new HashMap<>();
                for (String link : missing) {
                    try {
                        DndApi.Creature loaded = DndApi.fetchCreature(link);
                        if (loaded != null) {
                            fetched.put(link, loaded);
                            int hp = Store.creatureHitPoints(loaded.blocks);
                            if (hp > 0) {
                                found.put(link, hp);
                            }
                        }
                    } catch (Exception e) {
                    }
                }
                host.main.post(new Runnable() {
                    @Override
                    public void run() {
                        host.sceneHpLoading.removeAll(missing);
                        if (!fetched.isEmpty()) {
                            for (Map.Entry<String, DndApi.Creature> entry
                                    : fetched.entrySet()) {
                                DndApi.Creature loaded = entry.getValue();
                                host.store.setCreature(entry.getKey(),
                                        loaded.name == null
                                                ? entry.getKey() : loaded.name,
                                        loaded.blocks);
                            }
                            host.store.save();
                        }
                        for (Map.Entry<String, Integer> entry : found.entrySet()) {
                            host.creatureHpCache.put(entry.getKey(), entry.getValue());
                        }
                        int changed = host.store.fillSceneHealth(sceneId, found);
                        if (changed > 0 && "dm-tools".equals(host.currentSection)
                                && host.dmToolsScreen != null
                                && host.dmToolsScreen.isShowingScene(sceneId)) {
                            host.dmToolsScreen.openScene(sceneId);
                        }
                    }
                });
            }
        });
    }
    public void pickCreatureForScene(String sceneId) {
        if (sceneId == null || sceneId.isEmpty()) {
            return;
        }
        host.pendingSceneId = sceneId;
        host.showSection("bestiary");
        host.bestiaryScreen.startPick(new BestiaryScreen.PickListener() {
            @Override
            public void onPicked(String link, String name) {
                String id = host.pendingSceneId;
                host.pendingSceneId = "";
                if (id.isEmpty()) {
                    return;
                }
                addCreatureToSceneWithHealth(id, link, name, new Runnable() {
                    @Override
                    public void run() {
                        host.showSection("dm-tools");
                        if (host.dmToolsScreen != null) {
                            host.dmToolsScreen.openScene(id);
                        }
                        Toast.makeText(host,
                                "Существо добавлено в сцену",
                                Toast.LENGTH_SHORT).show();
                    }
                });
            }
        });
    }
    void showSceneChooser(final String link, final String name,
                                  final Runnable onNavigate) {
        final java.util.List<Store.Scene> scenes = host.store.listScenes();
        final android.app.Dialog[] holder = new android.app.Dialog[1];
        LinearLayout content = new LinearLayout(host);
        content.setOrientation(LinearLayout.VERTICAL);

        LinearLayout footer = new LinearLayout(host);
        footer.setOrientation(LinearLayout.HORIZONTAL);
        footer.setGravity(android.view.Gravity.END);
        TextView cancel = Ui.button(host, "Отмена", false, true, "close");
        cancel.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View view) {
                if (holder[0] != null) {
                    holder[0].dismiss();
                }
            }
        });
        footer.addView(cancel);

        if (scenes.isEmpty()) {
            TextView empty = Ui.italic(host,
                    "Сейчас нет боевых сцен. Создайте первую — и существо "
                            + "сразу окажется в ней.",
                    13.0f, Ui.INK_SOFT);
            empty.setPadding(0, Ui.dp(host, 4.0f), 0, Ui.dp(host, 4.0f));
            content.addView(empty, new LinearLayout.LayoutParams(-1, -2));
        } else {
            ScrollView scroll = new ScrollView(host);
            LinearLayout list = new LinearLayout(host);
            list.setOrientation(LinearLayout.VERTICAL);
            scroll.addView(list, new ScrollView.LayoutParams(-1, -2));
            for (final Store.Scene scene : scenes) {
                TextView button = Ui.button(host,
                        scene.name + " · " + scene.creatures.size()
                                + " " + scenePeople(scene.creatures.size()),
                        false, true, "map");
                button.setGravity(android.view.Gravity.START | android.view.Gravity.CENTER_VERTICAL);
                button.setSingleLine(true);
                button.setOnClickListener(new View.OnClickListener() {
                    @Override
                    public void onClick(View view) {
                        if (holder[0] != null) {
                            holder[0].dismiss();
                        }
                        addCreatureToSceneWithHealth(scene.id, link, name,
                                new Runnable() {
                                    @Override
                                    public void run() {
                                        Toast.makeText(host,
                                                "Добавлено в сцену «" + scene.name + "»",
                                                Toast.LENGTH_SHORT).show();
                                    }
                                });
                    }
                });
                list.addView(button, Ui.margins(host, -1, Ui.dp(host, 42.0f),
                        0.0f, 0.0f, 0.0f, 6.0f));
            }
            FrameLayout scrollBox = new FrameLayout(host);
            scrollBox.setLayoutParams(new LinearLayout.LayoutParams(-1,
                    Ui.dp(host, Math.min(320.0f, 52.0f * scenes.size()))));
            scrollBox.addView(scroll, new FrameLayout.LayoutParams(-1, -1));
            content.addView(scrollBox);
        }

        TextView create = Ui.button(host, "Новая сцена", true, true, "plus");
        create.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View view) {
                if (holder[0] != null) {
                    holder[0].dismiss();
                }
                final Store.Scene scene = host.store.createScene("");
                addCreatureToSceneWithHealth(scene.id, link, name,
                        new Runnable() {
                            @Override
                            public void run() {
                                if (onNavigate != null) {
                                    onNavigate.run();
                                }
                                host.showSection("dm-tools");
                                if (host.dmToolsScreen != null) {
                                    host.dmToolsScreen.openScene(scene.id);
                                }
                                Toast.makeText(host,
                                        "Сцена создана, существо добавлено",
                                        Toast.LENGTH_SHORT).show();
                            }
                        });
            }
        });
        footer.addView(create, Ui.margins(host, -2, -2,
                8.0f, 0.0f, 0.0f, 0.0f));
        holder[0] = BookDialog.custom(host, "Добавить в боевую сцену",
                content, null, footer);
    }
    private static String scenePeople(int count) {
        int mod100 = count % 100;
        int mod10 = count % 10;
        if (mod100 >= 11 && mod100 <= 14) {
            return "существ";
        }
        if (mod10 == 1) {
            return "существо";
        }
        if (mod10 >= 2 && mod10 <= 4) {
            return "существа";
        }
        return "существ";
    }
}
