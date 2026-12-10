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

final class DescriptionController {
    private final MainActivity host;

    DescriptionController(MainActivity host) {
        this.host = host;
    }

    public void openCreature(String path) {
        List<DescriptionBlock> list;
        String key = DescriptionBlock.creaturePath(path);
        if (key.isEmpty()) {
            return;
        }
        Store.Creature cached = host.store.getCreature(key);
        host.creaturePath = key;
        if (host.creatureSheet != null && host.creatureSheet.isShowing()) {
            if (cached != null) {
                host.creatureSheet.setTitle(cached.name);
                host.creatureSheet.setBlocks(cached.blocks);
            } else {
                host.creatureSheet.setTitle("Существо");
                host.creatureSheet.setBody("Загрузка характеристик…");
            }
            fetchCreature(key, host.creatureSheet);
            return;
        }
        String str = cached != null ? cached.name : "Существо";
        if (cached == null) {
            list = DescriptionBlock.plainBlocks("Загрузка характеристик…");
        } else {
            list = cached.blocks;
        }
        final SpellSheet dialog = new SpellSheet(host, str, list);
        host.creatureSheet = dialog;
        dialog.setOnCreature(new MainActivity$$ExternalSyntheticLambda35(host));
        dialog.setOnBestiary(new SpellSheet.BestiaryListener() {
            @Override
            public void onBestiary(String href) {
                dialog.dismiss();
                if (host.sheet != null) {
                    host.sheet.dismiss();
                }
                showBestiaryLink(href);
            }
        });
        dialog.setOnSpell(new SpellSheet.SpellListener() {
            @Override
            public void onSpell(String path, String name) {
                openSpellFromDescription(path, name);
            }
        });
        dialog.addButton("Открыть в бестиарии", false, false, new Runnable() {
            @Override
            public void run() {
                dialog.dismiss();
                if (host.sheet != null) {
                    host.sheet.dismiss();
                }
                showBestiaryCreature(key);
            }
        });
        dialog.addButton("Добавить в боевую сцену", false, false, new Runnable() {
            @Override
            public void run() {
                String cardName = dialog.getTitleText();
                dialog.dismiss();
                host.showSceneChooser(key, cardName, new Runnable() {
                    @Override
                    public void run() {
                        if (host.sheet != null) {
                            host.sheet.dismiss();
                        }
                    }
                });
            }
        });
        dialog.setOnDismiss(new Runnable() { // from class: com.magicbook.app.MainActivity$$ExternalSyntheticLambda4
            @Override // java.lang.Runnable
            public final void run() {
                DescriptionController.this.lambda$openCreature$16(dialog);
            }
        });
        dialog.show();
        fetchCreature(key, dialog);
    }
    public /* synthetic */ void lambda$openCreature$16(SpellSheet dialog) {
        if (host.creatureSheet == dialog) {
            host.creatureSheet = null;
            host.creaturePath = "";
        }
    }
    private void openSpellFromDescription(String path, final String name) {
        final String key = DescriptionBlock.spellPath(path);
        if (key.isEmpty()) {
            return;
        }
        final String title = name == null || name.trim().isEmpty()
                ? "Заклинание" : name.trim();
        final SpellSheet dialog = new SpellSheet(host, title,
                DescriptionBlock.plainBlocks("Загрузка описания…"));
        host.nestedSpellSheet = dialog;
        dialog.setOnCreature(new SpellSheet.CreatureListener() {
            @Override
            public void onCreature(String creature) {
                dialog.dismiss();
                openCreature(creature);
            }
        });
        dialog.setOnDismiss(new Runnable() {
            @Override
            public void run() {
                if (host.nestedSpellSheet == dialog) {
                    host.nestedSpellSheet = null;
                }
            }
        });
        dialog.addButton("Закрыть", false, false, new Runnable() {
            @Override
            public void run() {
                dialog.dismiss();
            }
        });
        dialog.show();
        host.executor.execute(new Runnable() {
            @Override
            public void run() {
                List<DescriptionBlock> loaded = null;
                try {
                    loaded = DndApi.fetchDescription(key);
                } catch (Exception e) {
                    loaded = null;
                }
                final List<DescriptionBlock> blocks = loaded;
                host.main.post(new Runnable() {
                    @Override
                    public void run() {
                        if (host.nestedSpellSheet != dialog) {
                            return;
                        }
                        if (blocks == null || blocks.isEmpty()) {
                            dialog.setBody(DndApi.CONNECTION_ERROR_TEXT);
                            return;
                        }
                        dialog.setBlocks(blocks);
                        ensureCreatures(
                                DescriptionBlock.collectCreatures(blocks).keySet());
                    }
                });
            }
        });
    }
    private void fetchCreature(final String key, final SpellSheet dialog) {
        if (!host.creatureLoading.add(key)) {
            return;
        }
        host.executor.execute(new Runnable() { // from class: com.magicbook.app.MainActivity$$ExternalSyntheticLambda11
            @Override // java.lang.Runnable
            public final void run() {
                DescriptionController.this.lambda$fetchCreature$18(key, dialog);
            }
        });
    }
    public /* synthetic */ void lambda$fetchCreature$18(final String key, final SpellSheet dialog) {
        DndApi.Creature creature;
        try {
            creature = DndApi.fetchCreature(key);
        } catch (Exception e) {
            creature = null;
        }
        final DndApi.Creature loaded = creature;
        host.main.post(new Runnable() { // from class: com.magicbook.app.MainActivity$$ExternalSyntheticLambda39
            @Override // java.lang.Runnable
            public final void run() {
                DescriptionController.this.lambda$fetchCreature$17(key, loaded, dialog);
            }
        });
    }
    public /* synthetic */ void lambda$fetchCreature$17(String key, DndApi.Creature loaded, SpellSheet dialog) {
        host.creatureLoading.remove(key);
        if (loaded == null) {
            if (host.creatureSheet == dialog && key.equals(host.creaturePath)
                    && host.store.getCreature(key) == null) {
                dialog.setBody(DndApi.CONNECTION_ERROR_TEXT);
            }
            return;
        }
        host.store.setCreature(loaded.link, loaded.name, loaded.blocks);
        host.store.save();
        if (host.creatureSheet == dialog && key.equals(host.creaturePath)) {
            dialog.setTitle(loaded.name);
            dialog.setBlocks(loaded.blocks);
        }
    }
    void ensureCreatures(Collection<String> paths) {
        ensureCreatures(paths, false);
    }
    void ensureCreatures(Collection<String> paths, boolean refresh) {
        final List<String> missing = new ArrayList<>();
        if (paths != null) {
            for (String path : paths) {
                String key = DescriptionBlock.creaturePath(path);
                if (!key.isEmpty() && !host.creatureLoading.contains(key) && !missing.contains(key) && (refresh || !host.store.hasCreature(key))) {
                    missing.add(key);
                }
            }
        }
        if (missing.isEmpty()) {
            return;
        }
        host.creatureLoading.addAll(missing);
        host.executor.execute(new Runnable() { // from class: com.magicbook.app.MainActivity$$ExternalSyntheticLambda8
            @Override // java.lang.Runnable
            public final void run() {
                DescriptionController.this.lambda$ensureCreatures$20(missing);
            }
        });
    }
    public /* synthetic */ void lambda$ensureCreatures$20(final List missing) {
        final Map<String, DndApi.Creature> found = new LinkedHashMap<>();
        Iterator it = missing.iterator();
        while (it.hasNext()) {
            String key = (String) it.next();
            try {
                DndApi.Creature creature = DndApi.fetchCreature(key);
                if (creature != null) {
                    found.put(key, creature);
                }
            } catch (Exception e) {
            }
            try {
                Thread.sleep(150L);
            } catch (InterruptedException e2) {
                Thread.currentThread().interrupt();
            }
        }
        host.main.post(new Runnable() { // from class: com.magicbook.app.MainActivity$$ExternalSyntheticLambda32
            @Override // java.lang.Runnable
            public final void run() {
                DescriptionController.this.lambda$ensureCreatures$19(missing, found);
            }
        });
    }
    public /* synthetic */ void lambda$ensureCreatures$19(List missing, Map found) {
        Store.Creature current;
        host.creatureLoading.removeAll(missing);
        if (found.isEmpty()) {
            return;
        }
        for (Object value : found.values()) {
            DndApi.Creature creature = (DndApi.Creature) value;
            host.store.setCreature(creature.link, creature.name, creature.blocks);
        }
        host.store.save();
        if (host.creatureSheet != null && host.creatureSheet.isShowing() && (current = host.store.getCreature(host.creaturePath)) != null) {
            host.creatureSheet.setTitle(current.name);
            host.creatureSheet.setBlocks(current.blocks);
        }
    }
    private void ensureStoredCreatures() {
        List<String> paths = new ArrayList<>();
        for (List<DescriptionBlock> blocks : host.store.descriptions.values()) {
            for (String path : DescriptionBlock.collectCreatures(blocks).keySet()) {
                if (!paths.contains(path)) {
                    paths.add(path);
                }
            }
        }
        ensureCreatures(paths, true);
    }
    void loadCatalog(final Runnable onDone) {
        if (host.catalog != null) {
            if (onDone != null) {
                onDone.run();
            }
        } else if (host.fetchingCatalog) {
            if (onDone != null) {
                host.catalogWaiters.add(onDone);
            }
        } else {
            host.fetchingCatalog = true;
            host.executor.execute(new Runnable() { // from class: com.magicbook.app.MainActivity$$ExternalSyntheticLambda1
                @Override // java.lang.Runnable
                public final void run() {
                    DescriptionController.this.lambda$loadCatalog$31(onDone);
                }
            });
        }
    }
    public /* synthetic */ void lambda$loadCatalog$31(final Runnable onDone) {
        List<Spell> result;
        try {
            result = DndApi.fetchSpells();
        } catch (Exception e) {
            result = null;
        }
        final List<Spell> spells = result;
        host.main.post(new Runnable() { // from class: com.magicbook.app.MainActivity$$ExternalSyntheticLambda2
            @Override // java.lang.Runnable
            public final void run() {
                DescriptionController.this.lambda$loadCatalog$30(spells, onDone);
            }
        });
    }
    public /* synthetic */ void lambda$loadCatalog$30(List spells, Runnable onDone) {
        host.fetchingCatalog = false;
        if (spells != null && !spells.isEmpty()) {
            host.catalog = spells;
            host.online = true;
            host.statusText = "● Онлайн";
            rebuildLinkMap(spells);
            applyLinksToSaved();
            refreshSavedDescriptions();
        } else {
            host.online = false;
            host.statusText = DndApi.CONNECTION_ERROR_TEXT;
        }
        host.renderStatus();
        if ("search".equals(host.currentScreen) && host.statusView != null) {
            host.statusView.setText(host.statusText);
            host.statusView.setTextColor(host.statusText.equals(DndApi.CONNECTION_ERROR_TEXT) ? Ui.ACCENT : Ui.INK_SOFT);
        }
        if (onDone != null) {
            onDone.run();
        }
        for (Runnable waiter : host.catalogWaiters) {
            waiter.run();
        }
        host.catalogWaiters.clear();
    }
    private void rebuildLinkMap(List<Spell> spells) {
        host.linkByName.clear();
        for (Spell spell : spells) {
            if (spell.link != null && !spell.link.isEmpty()) {
                host.linkByName.put(spell.name.toLowerCase(Locale.ROOT), spell.link);
            }
        }
    }
    private void applyLinksToSaved() {
        boolean changed = false;
        for (Store.Character character : host.store.characters) {
            for (Spell spell : character.spells) {
                if (spell.link == null || spell.link.trim().isEmpty()) {
                    String link = linkFor(spell.name);
                    if (!link.isEmpty()) {
                        spell.link = link;
                        changed = true;
                    }
                }
            }
        }
        if (changed) {
            host.store.save();
        }
    }
    String linkFor(String name) {
        String value = host.linkByName.get(name == null ? "" : name.toLowerCase(Locale.ROOT));
        return value == null ? "" : value;
    }
    static String linkOf(Spell spell) {
        return (spell == null || spell.link == null) ? "" : spell.link.trim();
    }
    private void refreshSavedDescriptions() {
        if (host.descriptionsRefreshed) {
            return;
        }
        host.descriptionsRefreshed = true;
        ensureStoredCreatures();
        final Map<String, Spell> saved = new LinkedHashMap<>();
        final boolean[] linksResolved = {false};
        for (Store.Character character : host.store.characters) {
            for (Spell spell : character.spells) {
                String link = linkOf(spell);
                if (link.isEmpty()) {
                    link = linkFor(spell.name);
                    if (!link.isEmpty()) {
                        spell.link = link;
                        linksResolved[0] = true;
                    }
                }
                if (!link.isEmpty() && !saved.containsKey(link)) {
                    saved.put(link, spell);
                }
            }
        }
        if (saved.isEmpty()) {
            if (linksResolved[0]) {
                host.store.save();
                return;
            }
            return;
        }
        host.executor.execute(new Runnable() { // from class: com.magicbook.app.MainActivity$$ExternalSyntheticLambda3
            @Override // java.lang.Runnable
            public final void run() {
                DescriptionController.this.lambda$refreshSavedDescriptions$33(saved, linksResolved);
            }
        });
    }
    public /* synthetic */ void lambda$refreshSavedDescriptions$33(final Map saved, final boolean[] linksResolved) {
        List<DescriptionBlock> blocks;
        final Map<String, List<DescriptionBlock>> updated = new LinkedHashMap<>();
        for (Object keyObject : saved.keySet()) {
            String link = (String) keyObject;
            try {
                blocks = DndApi.fetchDescription(link);
            } catch (Exception e) {
                blocks = null;
            }
            if (blocks != null && !blocks.isEmpty()) {
                updated.put(link, blocks);
            }
            try {
                Thread.sleep(150L);
            } catch (InterruptedException e2) {
                Thread.currentThread().interrupt();
            }
        }
        if (updated.isEmpty() && !linksResolved[0]) {
            return;
        }
        host.main.post(new Runnable() { // from class: com.magicbook.app.MainActivity$$ExternalSyntheticLambda40
            @Override // java.lang.Runnable
            public final void run() {
                DescriptionController.this.lambda$refreshSavedDescriptions$32(linksResolved, updated, saved);
            }
        });
    }
    public /* synthetic */ void lambda$refreshSavedDescriptions$32(boolean[] linksResolved, Map updated, Map saved) {
        List<DescriptionBlock> blocks;
        boolean changed = linksResolved[0];
        List<String> creaturePaths = new ArrayList<>();
        for (Object entryObject : updated.entrySet()) {
            Map.Entry<String, List<DescriptionBlock>> entry = (Map.Entry<String, List<DescriptionBlock>>) entryObject;
            Spell spell = (Spell) saved.get(entry.getKey());
            if (spell != null && host.store.isSpellOwned(spell)) {
                host.store.setDescription(spell, entry.getValue());
                changed = true;
                for (String path : DescriptionBlock.collectCreatures(entry.getValue()).keySet()) {
                    if (!creaturePaths.contains(path)) {
                        creaturePaths.add(path);
                    }
                }
            }
        }
        if (!changed) {
            return;
        }
        host.store.save();
        ensureCreatures(creaturePaths);
        if (host.sheet != null && host.sheet.isShowing() && (blocks = (List) updated.get(host.sheetLink)) != null) {
            host.sheet.setBlocks(blocks);
        }
    }
    void fetchDescription(final Spell spell, final TextCallback callback) {
        host.executor.execute(new Runnable() { // from class: com.magicbook.app.MainActivity$$ExternalSyntheticLambda0
            @Override // java.lang.Runnable
            public final void run() {
                DescriptionController.this.lambda$fetchDescription$37(spell, callback);
            }
        });
    }
    public /* synthetic */ void lambda$fetchDescription$37(final com.magicbook.app.data.Spell r10, final TextCallback r11) {
        /*
            r9 = host;
            java.lang.String r0 = r10.link
            if (r0 != 0) goto L7
            java.lang.String r0 = ""
            goto Ld
        L7:
            java.lang.String r0 = r10.link
            java.lang.String r0 = r0.trim()
        Ld:
            boolean r1 = r0.isEmpty()
            if (r1 == 0) goto L35
            java.util.List<com.magicbook.app.data.Spell> r1 = r9.catalog
            if (r1 == 0) goto L35
            java.util.Iterator r2 = r1.iterator()
        L1b:
            boolean r3 = r2.hasNext()
            if (r3 == 0) goto L35
            java.lang.Object r3 = r2.next()
            com.magicbook.app.data.Spell r3 = (com.magicbook.app.data.Spell) r3
            java.lang.String r4 = r3.name
            java.lang.String r5 = r10.name
            boolean r4 = r4.equalsIgnoreCase(r5)
            if (r4 == 0) goto L34
            java.lang.String r0 = r3.link
            goto L35
        L34:
            goto L1b
        L35:
            boolean r1 = r0.isEmpty()
            if (r1 == 0) goto L62
            java.util.List r1 = com.magicbook.app.DndApi.fetchSpells()     // Catch: java.lang.Exception -> L5f
            java.util.Iterator r2 = r1.iterator()     // Catch: java.lang.Exception -> L5f
        L43:
            boolean r3 = r2.hasNext()     // Catch: java.lang.Exception -> L5f
            if (r3 == 0) goto L5e
            java.lang.Object r3 = r2.next()     // Catch: java.lang.Exception -> L5f
            com.magicbook.app.data.Spell r3 = (com.magicbook.app.data.Spell) r3     // Catch: java.lang.Exception -> L5f
            java.lang.String r4 = r3.name     // Catch: java.lang.Exception -> L5f
            java.lang.String r5 = r10.name     // Catch: java.lang.Exception -> L5f
            boolean r4 = r4.equalsIgnoreCase(r5)     // Catch: java.lang.Exception -> L5f
            if (r4 == 0) goto L5d
            java.lang.String r2 = r3.link     // Catch: java.lang.Exception -> L5f
            r0 = r2
            goto L5e
        L5d:
            goto L43
        L5e:
            goto L62
        L5f:
            r1 = move-exception
            java.lang.String r0 = ""
        L62:
            boolean r1 = r0.isEmpty()
            if (r1 == 0) goto L79
            java.lang.String r1 = "Не удалось подключиться к dnd.su"
            java.util.List r1 = com.magicbook.app.DescriptionBlock.plainBlocks(r1)
            android.os.Handler r2 = r9.main
            com.magicbook.app.MainActivity$$ExternalSyntheticLambda5 r3 = new com.magicbook.app.MainActivity$$ExternalSyntheticLambda5
            r3.<init>()
            r2.post(r3)
            return
        L79:
            r7 = r0
            java.util.List r4 = com.magicbook.app.DndApi.fetchDescription(r0)     // Catch: java.lang.Exception -> L8e
            android.os.Handler r1 = r9.main     // Catch: java.lang.Exception -> L8e
            com.magicbook.app.MainActivity$$ExternalSyntheticLambda6 r8 = new com.magicbook.app.MainActivity$$ExternalSyntheticLambda6     // Catch: java.lang.Exception -> L8e
            r2 = r8
            r3 = r9
            r5 = r11
            r6 = r10
            r2.<init>()     // Catch: java.lang.Exception -> L8e
            r1.post(r8)     // Catch: java.lang.Exception -> L8e
            goto L99
        L8e:
            r1 = move-exception
            android.os.Handler r2 = r9.main
            com.magicbook.app.MainActivity$$ExternalSyntheticLambda7 r3 = new com.magicbook.app.MainActivity$$ExternalSyntheticLambda7
            r3.<init>()
            r2.post(r3)
        L99:
            return
        */
        String link = r10.link == null ? "" : r10.link.trim();
        if (link.isEmpty() && host.catalog != null) {
            for (Spell item : host.catalog) {
                if (item.name.equalsIgnoreCase(r10.name)) {
                    link = item.link;
                    break;
                }
            }
        }
        if (link.isEmpty()) {
            try {
                List<Spell> spells = DndApi.fetchSpells();
                for (Spell item : spells) {
                    if (item.name.equalsIgnoreCase(r10.name)) {
                        link = item.link;
                        break;
                    }
                }
            } catch (Exception e) {
                link = "";
            }
        }
        if (link.isEmpty()) {
            final List<DescriptionBlock> blocks = DescriptionBlock.plainBlocks("Не удалось подключиться к dnd.su");
            host.main.post(new Runnable() { // from class: com.magicbook.app.MainActivity$$ExternalSyntheticLambda5
                @Override // java.lang.Runnable
                public final void run() {
                    DescriptionController.this.lambda$fetchDescription$34(r11, blocks);
                }
            });
            return;
        }
        final String finalLink = link;
        try {
            final List<DescriptionBlock> blocks = DndApi.fetchDescription(finalLink);
            host.main.post(new Runnable() { // from class: com.magicbook.app.MainActivity$$ExternalSyntheticLambda6
                @Override // java.lang.Runnable
                public final void run() {
                    DescriptionController.this.lambda$fetchDescription$35(blocks, r11, r10, finalLink);
                }
            });
        } catch (Exception e) {
            host.main.post(new Runnable() { // from class: com.magicbook.app.MainActivity$$ExternalSyntheticLambda7
                @Override // java.lang.Runnable
                public final void run() {
                    DescriptionController.this.lambda$fetchDescription$36(r11);
                }
            });
        }
    }
    public /* synthetic */ void lambda$fetchDescription$34(TextCallback callback, List error) {
        markOffline();
        callback.onText(error, false);
    }
    public /* synthetic */ void lambda$fetchDescription$35(List blocks, TextCallback callback, Spell spell, String finalLink) {
        if (blocks == null || blocks.isEmpty()) {
            markOffline();
            callback.onText(DescriptionBlock.plainBlocks(DndApi.CONNECTION_ERROR_TEXT), false);
            return;
        }
        spell.link = finalLink;
        if (host.store.isSpellOwned(spell)) {
            host.store.setDescription(spell, blocks);
            host.store.save();
        }
        host.online = true;
        host.statusText = "● Онлайн";
        host.renderStatus();
        callback.onText(blocks, true);
    }
    public /* synthetic */ void lambda$fetchDescription$36(TextCallback callback) {
        markOffline();
        callback.onText(DescriptionBlock.plainBlocks(DndApi.CONNECTION_ERROR_TEXT), false);
    }
    private void markOffline() {
        host.online = false;
        host.statusText = DndApi.CONNECTION_ERROR_TEXT;
        host.renderStatus();
    }
    void showBestiaryLink(String href) {
        host.showSection("bestiary");
        if (host.bestiaryScreen != null) {
            host.bestiaryScreen.openExternalLink(href);
        }
    }
    private void showBestiaryCreature(String path) {
        host.showSection("bestiary");
        if (host.bestiaryScreen != null) {
            host.bestiaryScreen.openExternalCreature(path);
        }
    }
}
