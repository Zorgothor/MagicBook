package com.magicbook.app;

import com.magicbook.app.ui.Ui;
import com.magicbook.app.ui.Motion;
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

final class SearchScreen {
    private final MainActivity host;

    SearchScreen(MainActivity host) {
        this.host = host;
    }

    void showSearch() {
        if (host.currentCharacter != null) {
            host.currentScreen = "search";
            host.bookContainer.removeAllViews();
            LinearLayout column = host.column();
            host.bookContainer.addView(column, new LinearLayout.LayoutParams(-1, -1));
            LinearLayout bar = new LinearLayout(host);
            bar.setOrientation(LinearLayout.HORIZONTAL);
            bar.setGravity(Gravity.CENTER_VERTICAL);
            bar.setPadding(Ui.dp(host, 12.0f), Ui.dp(host, 10.0f),
                    Ui.dp(host, 12.0f), Ui.dp(host, 2.0f));
            final TextView back = Ui.button(host, "Назад", false, true,
                    "back");
            back.setOnClickListener(new View.OnClickListener() { // from class: com.magicbook.app.MainActivity$$ExternalSyntheticLambda24
                @Override // android.view.View.OnClickListener
                public final void onClick(View view) {
                    SearchScreen.this.lambda$showSearch$21(view);
                }
            });
            bar.addView(back);
            LinearLayout searchTitle = new LinearLayout(host);
            searchTitle.setOrientation(LinearLayout.VERTICAL);
            searchTitle.setGravity(Gravity.CENTER);
            TextView searchEyebrow = Ui.eyebrow(host, "Библиотека заклинаний",
                    Ui.INK_SOFT);
            searchEyebrow.setGravity(Gravity.CENTER);
            searchTitle.addView(searchEyebrow);
            TextView title = Ui.title(host, "Добавить заклинание", 21.0f,
                    Ui.ACCENT_DARK);
            title.setGravity(Gravity.CENTER);
            searchTitle.addView(title);
            bar.addView(searchTitle, new LinearLayout.LayoutParams(0, -2, 1.0f));
            column.addView(bar);
            column.addView(Ui.divider(host), Ui.margins(host, -1,
                    Math.max(1, Ui.dp(host, 1.0f)), 14.0f, 2.0f, 14.0f, 0.0f));
            LinearLayout inputBox = host.column();
            inputBox.setPadding(Ui.dp(host, 14.0f), Ui.dp(host, 8.0f),
                    Ui.dp(host, 14.0f), Ui.dp(host, 4.0f));
            inputBox.addView(Ui.eyebrow(host, "Поиск по названию",
                    Ui.INK_SOFT));
            final EditText edit = new EditText(host);
            edit.setSingleLine(true);
            edit.setHint("Введите название");
            edit.setTextSize(16.0f);
            edit.setTextColor(Ui.INK);
            edit.setHintTextColor(Ui.INK_SOFT);
            edit.setTypeface(Ui.serif());
            edit.setBackground(Ui.rounded(Ui.PAGE_LIGHT, Ui.GOLD_DARK,
                    Ui.dp(host, 1.0f), Ui.dp(host, 8.0f)));
            edit.setCompoundDrawablesRelativeWithIntrinsicBounds(
                    Ui.icon(host, "search", 16.0f, Ui.INK_SOFT),
                    null, null, null);
            edit.setCompoundDrawablePadding(Ui.dp(host, 8.0f));
            edit.setPadding(Ui.dp(host, 12.0f), Ui.dp(host, 10.0f),
                    Ui.dp(host, 12.0f), Ui.dp(host, 10.0f));
            edit.setInputType(16385);
            inputBox.addView(edit, Ui.margins(host, -1, -2,
                    0.0f, 4.0f, 0.0f, 0.0f));
            host.statusView = Ui.italic(host, "", 10.5f, Ui.INK_SOFT);
            inputBox.addView(host.statusView, Ui.margins(host, -1, -2, 0.0f, 6.0f, 0.0f, 0.0f));
            column.addView(inputBox);

            final SuggestionsAdapter adapter = new SuggestionsAdapter();
            LinearLayout searchFilterHead = new LinearLayout(host);
            searchFilterHead.setOrientation(LinearLayout.HORIZONTAL);
            searchFilterHead.setGravity(Gravity.CENTER_VERTICAL);
            searchFilterHead.setPadding(Ui.dp(host, 12.0f), Ui.dp(host, 2.0f),
                    Ui.dp(host, 12.0f), Ui.dp(host, 2.0f));
            column.addView(searchFilterHead);
            final TextView searchFilterToggle = Ui.button(host, "Фильтры",
                    false, true, "filter");
            searchFilterHead.addView(searchFilterToggle);
            View searchFilterSpacer = new View(host);
            searchFilterHead.addView(searchFilterSpacer,
                    new LinearLayout.LayoutParams(0, 1, 1.0f));
            TextView searchReset = Ui.button(host, "Сбросить", false, true,
                    "close");
            searchReset.setOnClickListener(new View.OnClickListener() {
                @Override
                public void onClick(View view) {
                    host.searchAllSelected = true;
                    host.searchSelectedSections.clear();
                    updateSearchChips();
                    refreshSearch(edit, adapter);
                }
            });
            searchFilterHead.addView(searchReset);

            final LinearLayout searchFilterCard = new LinearLayout(host);
            searchFilterCard.setOrientation(LinearLayout.VERTICAL);
            searchFilterCard.setBackground(Ui.rounded(Ui.PAGE_ALT,
                    Ui.GOLD_DARK, Ui.dp(host, 1.0f), Ui.dp(host, 8.0f)));
            FlowLayout searchFilters = new FlowLayout(host,
                    Ui.dp(host, 6.0f), Ui.dp(host, 6.0f));
            searchFilters.setPadding(Ui.dp(host, 10.0f), Ui.dp(host, 6.0f),
                    Ui.dp(host, 10.0f), Ui.dp(host, 6.0f));
            searchFilterCard.addView(searchFilters,
                    new LinearLayout.LayoutParams(-1, -2));
            column.addView(searchFilterCard, Ui.margins(host, -1, -2,
                    12.0f, 0.0f, 12.0f, 4.0f));
            searchFilterCard.setVisibility(host.searchFiltersCollapsed
                    ? View.GONE : View.VISIBLE);
            searchFilterToggle.setText(host.searchFiltersCollapsed
                    ? "Фильтры" : "Скрыть фильтры");

            host.searchChipViews.clear();
            final java.util.List<String> searchSections = new ArrayList<>();
            searchSections.add(Spell.CURSE_SECTION);
            for (int level = 1; level <= 9; level++) {
                searchSections.add(level + " уровень");
            }
            TextView searchAllChip = Ui.chip(host, MainActivity.ALL_FILTER,
                    host.searchAllSelected);
            searchAllChip.setOnClickListener(new View.OnClickListener() {
                @Override
                public void onClick(View view) {
                    host.searchAllSelected = true;
                    host.searchSelectedSections.clear();
                    updateSearchChips();
                    refreshSearch(edit, adapter);
                }
            });
            searchFilters.addView(searchAllChip);
            host.searchChipViews.put(MainActivity.ALL_FILTER, searchAllChip);
            for (final String section : searchSections) {
                TextView chip = Ui.chip(host, section,
                        host.searchSelectedSections.contains(section));
                chip.setOnClickListener(new View.OnClickListener() {
                    @Override
                    public void onClick(View view) {
                        if (host.searchSelectedSections.contains(section)) {
                            host.searchSelectedSections.remove(section);
                        } else {
                            host.searchSelectedSections.add(section);
                        }
                        host.searchAllSelected = host.searchSelectedSections.isEmpty();
                        updateSearchChips();
                        refreshSearch(edit, adapter);
                    }
                });
                searchFilters.addView(chip);
                host.searchChipViews.put(section, chip);
            }
            searchFilterToggle.setOnClickListener(new View.OnClickListener() {
                @Override
                public void onClick(View view) {
                    host.searchFiltersCollapsed = !host.searchFiltersCollapsed;
                    if (host.searchFiltersCollapsed) {
                        Motion.panelOut(searchFilterCard, null);
                    } else {
                        Motion.panelIn(searchFilterCard);
                    }
                    searchFilterToggle.setText(host.searchFiltersCollapsed
                            ? "Фильтры" : "Скрыть фильтры");
                }
            });

            ListView list = new ListView(host);
            list.setDivider(null);
            list.setDividerHeight(0);
            list.setSelector(new ColorDrawable(0));
            list.setCacheColorHint(0);
            list.setBackgroundColor(0);
            list.setVerticalScrollBarEnabled(false);
            list.setPadding(Ui.dp(host, 12.0f), 0, Ui.dp(host, 12.0f), Ui.dp(host, 8.0f));
            list.setClipToPadding(false);
            list.setAdapter((ListAdapter) adapter);
            list.setOnItemClickListener(new AdapterView.OnItemClickListener() { // from class: com.magicbook.app.MainActivity$$ExternalSyntheticLambda26
                @Override // android.widget.AdapterView.OnItemClickListener
                public final void onItemClick(AdapterView adapterView, View view, int i, long j) {
                    SearchScreen.this.lambda$showSearch$23(adapter, adapterView, view, i, j);
                }
            });
            column.addView(list, new LinearLayout.LayoutParams(-1, 0, 1.0f));
            TextWatcher watcher = new TextWatcher() { // from class: com.magicbook.app.MainActivity.2
                @Override // android.text.TextWatcher
                public void beforeTextChanged(CharSequence s, int start, int count, int after) {
                }

                @Override // android.text.TextWatcher
                public void onTextChanged(CharSequence s, int start, int before, int count) {
                }

                @Override // android.text.TextWatcher
                public void afterTextChanged(Editable s) {
                    SearchScreen.this.refreshSearch(edit, adapter);
                }
            };
            edit.addTextChangedListener(watcher);
            if (host.catalog == null) {
                host.statusView.setText("Загрузка заклинаний с dnd.su…");
                host.loadCatalog(new Runnable() { // from class: com.magicbook.app.MainActivity$$ExternalSyntheticLambda27
                    @Override // java.lang.Runnable
                    public final void run() {
                        SearchScreen.this.lambda$showSearch$24(edit, adapter);
                    }
                });
            } else {
                refreshSearch(edit, adapter);
            }
            edit.requestFocus();
            edit.postDelayed(new Runnable() { // from class: com.magicbook.app.MainActivity$$ExternalSyntheticLambda28
                @Override // java.lang.Runnable
                public final void run() {
                    SearchScreen.this.lambda$showSearch$25(edit);
                }
            }, 250L);
            Motion.sectionIn(column);
        }
    }
    public /* synthetic */ void lambda$showSearch$21(View v) {
        host.showCharacter(host.currentCharacter);
    }
    public /* synthetic */ void lambda$showSearch$22(View spacer, TextView back) {
        ViewGroup.LayoutParams params = spacer.getLayoutParams();
        params.width = Math.max(back.getWidth(), Ui.dp(host, 72.0f));
        spacer.setLayoutParams(params);
    }
    public /* synthetic */ void lambda$showSearch$23(SuggestionsAdapter adapter, AdapterView parent, View view, int position, long id) {
        openSearchSheet((Spell) adapter.getItem(position));
    }
    public /* synthetic */ void lambda$showSearch$24(EditText edit, SuggestionsAdapter adapter) {
        if ("search".equals(host.currentScreen)) {
            refreshSearch(edit, adapter);
        }
    }
    public /* synthetic */ void lambda$showSearch$25(EditText edit) {
        InputMethodManager keyboard = (InputMethodManager) host.getSystemService("input_method");
        if (keyboard != null) {
            keyboard.showSoftInput(edit, 1);
        }
    }
    public void refreshSearch(EditText edit, SuggestionsAdapter adapter) {
        if (!"search".equals(host.currentScreen) || host.statusView == null) {
            return;
        }
        List<Spell> source = host.catalog;
        if (source == null) {
            adapter.setData(new ArrayList<>());
            host.statusView.setText(host.statusText.equals(DndApi.CONNECTION_ERROR_TEXT) ? DndApi.CONNECTION_ERROR_TEXT : "Загрузка заклинаний с dnd.su…");
            host.statusView.setTextColor(host.statusText.equals(DndApi.CONNECTION_ERROR_TEXT) ? Ui.ACCENT : Ui.INK_SOFT);
            return;
        }
        String query = edit.getText().toString().trim().toLowerCase(Locale.ROOT);
        List<Spell> found = new ArrayList<>();
        if (query.isEmpty()) {
            found.addAll(source);
        } else {
            for (Spell spell : source) {
                if (SearchUtils.matchesName(spell.name, query)) {
                    found.add(spell);
                }
            }
        }
        if (!host.searchAllSelected && !host.searchSelectedSections.isEmpty()) {
            for (int index = found.size() - 1; index >= 0; index--) {
                Spell spell = found.get(index);
                if (!host.searchSelectedSections.contains(spell.section())) {
                    found.remove(index);
                }
            }
        }
        Collections.sort(found, new Comparator() { // from class: com.magicbook.app.MainActivity$$ExternalSyntheticLambda14
            @Override // java.util.Comparator
            public final int compare(Object obj, Object obj2) {
                int compareToIgnoreCase;
                compareToIgnoreCase = ((Spell) obj).name.compareToIgnoreCase(((Spell) obj2).name);
                return compareToIgnoreCase;
            }
        });
        adapter.setData(found);
        host.statusView.setTextColor(Ui.INK_SOFT);
        if (query.isEmpty()) {
            if (host.searchAllSelected) {
                host.statusView.setText("Загружено заклинаний: " + source.size()
                        + ". Начните вводить название.");
            } else {
                host.statusView.setText("Показано заклинаний: " + found.size());
            }
        } else if (found.isEmpty()) {
            host.statusView.setText("Ничего не найдено");
        } else {
            host.statusView.setText("Найдено: " + found.size());
        }
    }
    private void updateSearchChips() {
        for (Map.Entry<String, TextView> entry : host.searchChipViews.entrySet()) {
            String key = entry.getKey();
            boolean selected = MainActivity.ALL_FILTER.equals(key)
                    ? host.searchAllSelected
                    : host.searchSelectedSections.contains(key);
            Ui.applyChip(entry.getValue(), selected);
        }
    }
    private void openSearchSheet(final Spell spell) {
        host.hideKeyboard();
        final SpellSheet dialog = new SpellSheet(host, spell.name, DescriptionBlock.plainBlocks("Загрузка описания…"));
        host.sheet = dialog;
        host.sheetLink = host.linkOf(spell);
        final List<List<DescriptionBlock>> loaded = new ArrayList<>();
        if (host.store.hasSpell(host.currentCharacter, spell)) {
            dialog.addStatus("Заклинание уже добавлено");
        } else {
            dialog.addButton("Добавить в книгу", true, false, new Runnable() { // from class: com.magicbook.app.MainActivity$$ExternalSyntheticLambda22
                @Override // java.lang.Runnable
                public final void run() {
                    SearchScreen.this.lambda$openSearchSheet$27(spell, loaded, dialog);
                }
            });
        }
        Objects.requireNonNull(dialog);
        dialog.addButton("Закрыть", false, false, new MainActivity$$ExternalSyntheticLambda33(dialog));
        dialog.setOnCreature(new MainActivity$$ExternalSyntheticLambda35(host));
        dialog.setOnBestiary(new SpellSheet.BestiaryListener() {
            @Override
            public void onBestiary(String href) {
                dialog.dismiss();
                host.showBestiaryLink(href);
            }
        });
        dialog.setOnDismiss(new Runnable() { // from class: com.magicbook.app.MainActivity$$ExternalSyntheticLambda36
            @Override // java.lang.Runnable
            public final void run() {
                SearchScreen.this.lambda$openSearchSheet$28(dialog);
            }
        });
        dialog.show();
        host.fetchDescription(spell, new TextCallback() { // from class: com.magicbook.app.MainActivity$$ExternalSyntheticLambda37
            @Override // TextCallback
            public final void onText(List list, boolean z) {
                SearchScreen.this.lambda$openSearchSheet$29(loaded, dialog, list, z);
            }
        });
    }
    public /* synthetic */ void lambda$openSearchSheet$27(Spell spell, List loaded, SpellSheet dialog) {
        if (!host.store.hasSpell(host.currentCharacter, spell)) {
            host.store.addSpell(host.currentCharacter, spell);
            if (!loaded.isEmpty()) {
                host.store.setDescription(spell, (List) loaded.get(0));
                host.store.save();
                host.ensureCreatures(DescriptionBlock.collectCreatures((List) loaded.get(0)).keySet());
            }
        }
        if (host.sheet == dialog) {
            dialog.dismiss();
        }
        host.showCharacter(host.currentCharacter);
    }
    public /* synthetic */ void lambda$openSearchSheet$28(SpellSheet dialog) {
        if (host.sheet == dialog) {
            host.sheet = null;
            host.sheetLink = "";
        }
    }
    public /* synthetic */ void lambda$openSearchSheet$29(List loaded, SpellSheet dialog, List blocks, boolean ok) {
        if (ok) {
            loaded.clear();
            loaded.add(blocks);
        }
        if (host.sheet == dialog) {
            dialog.setBlocks(blocks);
        }
    }
}
