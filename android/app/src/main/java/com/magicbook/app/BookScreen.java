package com.magicbook.app;

import android.graphics.Paint;
import android.util.TypedValue;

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

final class BookScreen {
    private final MainActivity host;
    private String lastScreenKey = "";

    BookScreen(MainActivity host) {
        this.host = host;
    }

    private void animateScreen(String key, LinearLayout content) {
        if (!key.equals(lastScreenKey)) {
            lastScreenKey = key;
            Motion.sectionIn(content);
        }
    }

    void showMain() {
        host.currentScreen = "main";
        host.currentCharacter = null;
        host.bookContainer.removeAllViews();
        LinearLayout column = host.column();
        host.bookContainer.addView(column, new LinearLayout.LayoutParams(-1, -1));
        ScrollView scrollView = new ScrollView(host);
        scrollView.setFillViewport(true);
        column.addView(scrollView, new LinearLayout.LayoutParams(-1, 0, 1.0f));
        LinearLayout body = host.column();
        body.setPadding(Ui.dp(host, 18.0f), Ui.dp(host, 12.0f),
                Ui.dp(host, 18.0f), Ui.dp(host, 12.0f));
        scrollView.addView(body, new FrameLayout.LayoutParams(-1, -2));

        body.addView(Ui.eyebrow(host, "Полка героев", Ui.INK_SOFT),
                new LinearLayout.LayoutParams(-1, -2));
        body.addView(Ui.title(host, "Герои вашей книги", 24.0f,
                Ui.ACCENT_DARK), new LinearLayout.LayoutParams(-1, -2));
        TextView intro = Ui.text(host,
                "Выберите персонажа, чтобы открыть его заклинания.",
                13.5f, Ui.INK_SOFT);
        body.addView(intro, Ui.margins(host, -1, -2, 0.0f, 2.0f, 0.0f, 0.0f));
        body.addView(Ui.ornament(host, Ui.GOLD_DARK),
                Ui.margins(host, -1, Ui.dp(host, 14.0f),
                        0.0f, 6.0f, 0.0f, 8.0f));

        List<String> names = host.store.listCharacters();
        if (names.isEmpty()) {
            LinearLayout empty = Ui.card(host);
            empty.setGravity(Gravity.CENTER);
            android.widget.ImageView icon = Ui.imageIcon(host, "book",
                    34.0f, Ui.GOLD_DARK);
            empty.addView(icon, new LinearLayout.LayoutParams(-1,
                    Ui.dp(host, 44.0f)));
            TextView hint = Ui.italic(host,
                    "Полка пока пуста.\n\nДобавьте первого персонажа — "
                            + "и он займёт здесь своё место.",
                    14.0f, Ui.INK_SOFT);
            hint.setGravity(Gravity.CENTER);
            hint.setLineSpacing(Ui.dp(host, 4.0f), 1.0f);
            empty.addView(hint, Ui.margins(host, -1, -2,
                    8.0f, 6.0f, 8.0f, 12.0f));
            body.addView(empty, Ui.margins(host, -1, -2,
                    0.0f, 4.0f, 0.0f, 10.0f));
        } else {
            for (String name : names) {
                body.addView(characterCard(name), Ui.margins(host, -1, -2,
                        0.0f, 0.0f, 0.0f, 9.0f));
            }
        }
        LinearLayout bottom = host.column();
        bottom.setPadding(Ui.dp(host, 16.0f), Ui.dp(host, 8.0f),
                Ui.dp(host, 16.0f), Ui.dp(host, 16.0f));
        TextView add = Ui.button(host, "Добавить персонажа", true, false,
                "plus");
        add.setOnClickListener(new View.OnClickListener() { // from class: com.magicbook.app.MainActivity$$ExternalSyntheticLambda34
            @Override // android.view.View.OnClickListener
            public final void onClick(View view) {
                BookScreen.this.lambda$showMain$0(view);
            }
        });
        bottom.addView(add, new LinearLayout.LayoutParams(-1, Ui.dp(host, 48.0f)));
        host.statusView = Ui.italic(host, host.statusText, 10.5f, Ui.INK_SOFT);
        host.statusView.setGravity(Gravity.CENTER);
        bottom.addView(host.statusView, Ui.margins(host, -1, -2, 0.0f, 8.0f, 0.0f, 0.0f));
        column.addView(bottom);
        host.renderStatus();
        animateScreen("main", column);
    }
    public /* synthetic */ void lambda$showMain$0(View v) {
        promptAddCharacter();
    }
    private View characterCard(final String name) {
        LinearLayout card = new LinearLayout(host);
        card.setOrientation(LinearLayout.HORIZONTAL);
        card.setGravity(Gravity.CENTER_VERTICAL);
        card.setBackground(Ui.stateBg(host, Ui.PAGE_LIGHT, Ui.PAGE_ALT,
                Ui.GOLD_DARK, 9.0f));
        card.setClickable(true);
        card.setFocusable(true);
        View bar = new View(host);
        bar.setBackgroundColor(Ui.ACCENT);
        card.addView(bar, new LinearLayout.LayoutParams(Ui.dp(host, 4.0f), -1));

        LinearLayout inner = new LinearLayout(host);
        inner.setOrientation(LinearLayout.HORIZONTAL);
        inner.setGravity(Gravity.CENTER_VERTICAL);
        inner.setPadding(Ui.dp(host, 14.0f), Ui.dp(host, 12.0f),
                Ui.dp(host, 12.0f), Ui.dp(host, 12.0f));
        card.addView(inner, new LinearLayout.LayoutParams(0, -2, 1.0f));

        TextView icon = Ui.text(host, "", 1.0f, Color.TRANSPARENT);
        Ui.setIcon(icon, "book", 25.0f, Ui.GOLD_DARK);
        icon.setGravity(Gravity.CENTER);
        inner.addView(icon, new LinearLayout.LayoutParams(Ui.dp(host, 32.0f), -2));

        LinearLayout text = new LinearLayout(host);
        text.setOrientation(LinearLayout.VERTICAL);
        text.setPadding(Ui.dp(host, 8.0f), 0, 0, 0);
        TextView title = Ui.title(host, name, 19.0f, Ui.INK);
        title.setSingleLine(true);
        title.setEllipsize(TextUtils.TruncateAt.END);
        text.addView(title, new LinearLayout.LayoutParams(-1, -2));
        TextView hint = Ui.text(host, "Открыть книгу", 11.0f, Ui.ACCENT);
        hint.setTypeface(Ui.serifItalic());
        text.addView(hint, Ui.margins(host, -1, -2, 0.0f, 2.0f, 0.0f, 0.0f));
        inner.addView(text, new LinearLayout.LayoutParams(0, -2, 1.0f));

        TextView chevron = Ui.text(host, "", 1.0f, Color.TRANSPARENT);
        Ui.setIcon(chevron, "forward", 18.0f, Ui.GOLD_DARK);
        chevron.setGravity(Gravity.CENTER);
        inner.addView(chevron, new LinearLayout.LayoutParams(Ui.dp(host, 26.0f), -2));

        card.setOnClickListener(new View.OnClickListener() { // from class: com.magicbook.app.MainActivity$$ExternalSyntheticLambda30
            @Override // android.view.View.OnClickListener
            public final void onClick(View view) {
                BookScreen.this.lambda$characterCard$1(name, view);
            }
        });
        return card;
    }
    private static void uiIconRight(TextView view, String name, float size,
                                    int color) {
        android.graphics.drawable.Drawable drawable =
                Ui.icon(view.getContext(), name, size, color);
        view.setCompoundDrawablesRelativeWithIntrinsicBounds(null, null,
                drawable, null);
        view.setCompoundDrawablePadding(Ui.dp(view.getContext(), 5.0f));
    }
    public /* synthetic */ void lambda$characterCard$1(String name, View v) {
        showCharacter(name);
    }
    private void promptAddCharacter() {
        BookDialog.input(host, "Добавить персонажа", "Имя персонажа", new BookDialog.InputHandler() { // from class: com.magicbook.app.MainActivity$$ExternalSyntheticLambda31
            @Override // com.magicbook.app.BookDialog.InputHandler
            public final void onInput(String str) {
                BookScreen.this.lambda$promptAddCharacter$2(str);
            }
        });
    }
    public /* synthetic */ void lambda$promptAddCharacter$2(String value) {
        String name = value == null ? "" : value.trim();
        if (name.isEmpty()) {
            return;
        }
        host.store.createCharacter(name);
        showMain();
    }
    private void promptRenameCharacter(final String oldName) {
        BookDialog.input(host, "Изменить имя персонажа", "Новое имя",
                oldName, "Сохранить", false, new BookDialog.InputHandler() {
                    @Override
                    public void onInput(String value) {
                        String title = value == null ? "" : value.trim();
                        if (title.isEmpty() || title.equals(oldName)) {
                            return;
                        }
                        if (!host.store.renameCharacter(oldName, title)) {
                            Toast.makeText(host,
                                    "Персонаж с именем «" + title + "» уже существует",
                                    Toast.LENGTH_SHORT).show();
                            return;
                        }
                        host.currentCharacter = title;
                        showCharacter(title);
                    }
                });
    }
    void showCharacter(String name) {
        boolean fromSearch = "search".equals(host.currentScreen);
        if (host.store.getCharacter(name) != null) {
            host.currentScreen = "character";
            host.currentCharacter = name;
            host.allSelected = true;
            host.selectedSections.clear();
            host.chipViews.clear();
            host.bookContainer.removeAllViews();
            LinearLayout column = host.column();
            host.bookContainer.addView(column, new LinearLayout.LayoutParams(-1, -1));
            LinearLayout topBar = new LinearLayout(host);
            topBar.setOrientation(0);
            topBar.setGravity(16);
            topBar.setPadding(Ui.dp(host, 12.0f), Ui.dp(host, 10.0f),
                    Ui.dp(host, 12.0f), 0);
            TextView back = Ui.button(host, "Назад", false, true, "back");
            back.setOnClickListener(new View.OnClickListener() { // from class: com.magicbook.app.MainActivity$$ExternalSyntheticLambda15
                @Override // android.view.View.OnClickListener
                public final void onClick(View view) {
                    BookScreen.this.lambda$showCharacter$3(view);
                }
            });
            topBar.addView(back, new LinearLayout.LayoutParams(-2, -2));
            int screenWidth = host.getResources().getDisplayMetrics().widthPixels;
            int shortMax = Math.max(Ui.dp(host, 70.0f),
                    screenWidth - Ui.dp(host, 340.0f));
            Paint namePaint = new Paint(Paint.ANTI_ALIAS_FLAG);
            namePaint.setTypeface(Ui.displayBold());
            namePaint.setTextSize(TypedValue.applyDimension(
                    TypedValue.COMPLEX_UNIT_SP, 21.0f,
                    host.getResources().getDisplayMetrics()));
            final boolean longName = name.length() > 9
                    || namePaint.measureText(name) > shortMax;

            LinearLayout titleBox = host.column();
            titleBox.setGravity(1);
            TextView eyebrow = Ui.eyebrow(host, "Лист персонажа", Ui.INK_SOFT);
            eyebrow.setGravity(17);
            LinearLayout nameRow = new LinearLayout(host);
            nameRow.setOrientation(0);
            nameRow.setGravity(17);
            TextView rename = Ui.iconButton(host, "Изменить имя", "pencil",
                    Ui.ACCENT, 17.0f, 40.0f);
            rename.setContentDescription("Изменить имя персонажа");
            rename.setOnClickListener(new View.OnClickListener() {
                @Override
                public void onClick(View view) {
                    promptRenameCharacter(name);
                }
            });
            nameRow.addView(rename, Ui.margins(host, -2, -2,
                    0.0f, 0.0f, 6.0f, 0.0f));
            final TextView title = Ui.title(host, name, 21.0f, Ui.ACCENT_DARK);
            title.setSingleLine(false);
            title.setGravity(17);
            if (longName) {
                title.setMaxWidth(Math.max(Ui.dp(host, 160.0f),
                        screenWidth - Ui.dp(host, 220.0f)));
            } else {
                title.setMaxWidth(shortMax);
            }
            nameRow.addView(title, new LinearLayout.LayoutParams(-2, -2));
            View nameBalance = new View(host);
            nameRow.addView(nameBalance, new LinearLayout.LayoutParams(
                    Ui.dp(host, 46.0f), 1));
            if (!longName) {
                titleBox.addView(eyebrow);
            }
            titleBox.addView(nameRow, new LinearLayout.LayoutParams(-2, -2));
            TextView subtitle = Ui.italic(host, "заклинания персонажа", 10.5f, Ui.INK_SOFT);
            subtitle.setGravity(17);
            titleBox.addView(subtitle);

            final View topBalance = new View(host);
            if (longName) {
                topBar.addView(eyebrow, new LinearLayout.LayoutParams(0, -2, 1.0f));
                topBar.addView(topBalance, new LinearLayout.LayoutParams(0, 1));
                column.addView(topBar);
                column.addView(titleBox, Ui.margins(host, -1, -2,
                        12.0f, 2.0f, 12.0f, 6.0f));
                titleBox.post(new Runnable() {
                    @Override
                    public void run() {
                        int available = titleBox.getWidth()
                                - Ui.dp(host, 92.0f) - Ui.dp(host, 32.0f);
                        if (available > Ui.dp(host, 120.0f)) {
                            title.setMaxWidth(available);
                        }
                    }
                });
            } else {
                topBar.addView(titleBox, new LinearLayout.LayoutParams(0, -2, 1.0f));
                topBar.addView(topBalance, new LinearLayout.LayoutParams(0, 1));
                column.addView(topBar);
            }
            topBalance.post(new Runnable() {
                @Override
                public void run() {
                    android.view.ViewGroup.LayoutParams params =
                            topBalance.getLayoutParams();
                    params.width = back.getWidth();
                    topBalance.setLayoutParams(params);
                }
            });
            LinearLayout addRow = new LinearLayout(host);
            addRow.setOrientation(LinearLayout.HORIZONTAL);
            TextView add = Ui.button(host, "Заклинание", true, true, "plus");
            add.setOnClickListener(new View.OnClickListener() { // from class: com.magicbook.app.MainActivity$$ExternalSyntheticLambda16
                @Override // android.view.View.OnClickListener
                public final void onClick(View view) {
                    BookScreen.this.lambda$showCharacter$4(view);
                }
            });
            addRow.addView(add, new LinearLayout.LayoutParams(-1,
                    Ui.dp(host, 44.0f)));
            column.addView(addRow, Ui.margins(host, -1, -2,
                    12.0f, 2.0f, 12.0f, 6.0f));
            column.addView(Ui.divider(host), Ui.margins(host, -1, Math.max(1, Ui.dp(host, 1.0f)), 14.0f, 2.0f, 14.0f, 0.0f));
            LinearLayout filterToggleRow = new LinearLayout(host);
            filterToggleRow.setOrientation(0);
            filterToggleRow.setGravity(16);
            column.addView(filterToggleRow, Ui.margins(host, -1, -2,
                    12.0f, 4.0f, 12.0f, 2.0f));
            TextView filterLabel = Ui.eyebrow(host, "Фильтр по уровню",
                    Ui.INK_SOFT);
            filterToggleRow.addView(filterLabel);
            View actionSpacer = new View(host);
            filterToggleRow.addView(actionSpacer, new LinearLayout.LayoutParams(0, 1, 1.0f));
            final TextView filterToggle = Ui.button(host, "Фильтры", false, true, "filter");
            filterToggle.setContentDescription("Фильтры");
            filterToggleRow.addView(filterToggle);

            final LinearLayout filterPanel = new LinearLayout(host);
            filterPanel.setOrientation(1);
            filterPanel.setBackground(Ui.rounded(Ui.PAGE_ALT, Ui.GOLD_DARK,
                    Ui.dp(host, 1.0f), Ui.dp(host, 8.0f)));
            column.addView(filterPanel, Ui.margins(host, -1, -2,
                    12.0f, 4.0f, 12.0f, 4.0f));
            FlowLayout filters = new FlowLayout(host, Ui.dp(host, 6.0f), Ui.dp(host, 6.0f));
            filters.setPadding(Ui.dp(host, 12.0f), Ui.dp(host, 2.0f), Ui.dp(host, 12.0f), Ui.dp(host, 6.0f));
            filterPanel.addView(filters, new LinearLayout.LayoutParams(-1, -2));
            filterPanel.setVisibility(host.spellFiltersCollapsed ? 8 : 0);
            filterToggle.setOnClickListener(new View.OnClickListener() {
                @Override
                public void onClick(View view) {
                    host.spellFiltersCollapsed = !host.spellFiltersCollapsed;
                    if (host.spellFiltersCollapsed) {
                        Motion.panelOut(filterPanel, null);
                    } else {
                        Motion.panelIn(filterPanel);
                    }
                }
            });
            addChip(filters, MainActivity.ALL_FILTER, host.allSelected, new Runnable() { // from class: com.magicbook.app.MainActivity$$ExternalSyntheticLambda17
                @Override // java.lang.Runnable
                public final void run() {
                    BookScreen.this.toggleAll();
                }
            });
            addResetChip(filters);
            addChip(filters, Spell.CURSE_SECTION, host.selectedSections.contains(Spell.CURSE_SECTION), new Runnable() { // from class: com.magicbook.app.MainActivity$$ExternalSyntheticLambda18
                @Override // java.lang.Runnable
                public final void run() {
                    BookScreen.this.lambda$showCharacter$5();
                }
            });
            for (int level = 1; level <= 9; level++) {
                final String section = level + " уровень";
                addChip(filters, section, host.selectedSections.contains(section), new Runnable() { // from class: com.magicbook.app.MainActivity$$ExternalSyntheticLambda19
                    @Override // java.lang.Runnable
                    public final void run() {
                        BookScreen.this.lambda$showCharacter$6(section);
                    }
                });
            }
            ListView list = new ListView(host);
            list.setDivider(null);
            list.setDividerHeight(0);
            list.setSelector(new ColorDrawable(0));
            list.setCacheColorHint(0);
            list.setBackgroundColor(0);
            list.setVerticalScrollBarEnabled(false);
            list.setPadding(Ui.dp(host, 12.0f), 0, Ui.dp(host, 12.0f), 0);
            list.setClipToPadding(false);
            host.rowsAdapter = new SpellRowsAdapter();
            list.setAdapter((ListAdapter) host.rowsAdapter);
            list.setOnItemClickListener(new AdapterView.OnItemClickListener() { // from class: com.magicbook.app.MainActivity$$ExternalSyntheticLambda20
                @Override // android.widget.AdapterView.OnItemClickListener
                public final void onItemClick(AdapterView adapterView, View view, int i, long j) {
                    BookScreen.this.lambda$showCharacter$7(adapterView, view, i, j);
                }
            });
            column.addView(list, new LinearLayout.LayoutParams(-1, 0, 1.0f));
            LinearLayout bottom = new LinearLayout(host);
            bottom.setOrientation(0);
            bottom.setGravity(16);
            bottom.setPadding(Ui.dp(host, 12.0f), Ui.dp(host, 4.0f), Ui.dp(host, 12.0f), Ui.dp(host, 10.0f));
            host.statusView = Ui.italic(host, host.statusText, 10.5f, Ui.INK_SOFT);
            bottom.addView(host.statusView, new LinearLayout.LayoutParams(0, -2, 1.0f));
            TextView delete = Ui.dangerButton(host, "Удалить персонажа", true, "trash");
            delete.setOnClickListener(new View.OnClickListener() { // from class: com.magicbook.app.MainActivity$$ExternalSyntheticLambda21
                @Override // android.view.View.OnClickListener
                public final void onClick(View view) {
                    BookScreen.this.lambda$showCharacter$8(view);
                }
            });
            bottom.addView(delete);
            column.addView(bottom);
            updateChips();
            refreshRows();
            host.renderStatus();
            if (fromSearch) {
                lastScreenKey = "";
            }
            animateScreen("character:" + name, column);
            return;
        }
        showMain();
    }
    public /* synthetic */ void lambda$showCharacter$3(View v) {
        showMain();
    }
    public /* synthetic */ void lambda$showCharacter$4(View v) {
        host.showSearch();
    }
    public /* synthetic */ void lambda$showCharacter$5() {
        lambda$showCharacter$6(Spell.CURSE_SECTION);
    }
    public /* synthetic */ void lambda$showCharacter$7(AdapterView parent, View view, int position, long id) {
        Object item = host.rowsAdapter.getItem(position);
        if (item instanceof SpellRowsAdapter.Row) {
            SpellRowsAdapter.Row row = (SpellRowsAdapter.Row) item;
            if (row.header != null) {
                toggleSpellSection(row.header);
            } else if (row.spell != null) {
                openOwnedSheet(row.spell);
            }
        }
    }
    public /* synthetic */ void lambda$showCharacter$8(View v) {
        confirmDeleteCharacter();
    }
    private void addChip(FlowLayout parent, String section, boolean selected, final Runnable action) {
        TextView chip = Ui.chip(host, section, selected);
        chip.setOnClickListener(new View.OnClickListener() { // from class: com.magicbook.app.MainActivity$$ExternalSyntheticLambda23
            @Override // android.view.View.OnClickListener
            public final void onClick(View view) {
                action.run();
            }
        });
        host.chipViews.put(section, chip);
        parent.addView(chip);
    }
    private void addResetChip(FlowLayout parent) {
        TextView reset = Ui.text(host, "Сбросить", 12.5f, Ui.INK);
        Ui.setIcon(reset, "close", 13.0f, Ui.ACCENT);
        reset.setGravity(17);
        reset.setPadding(Ui.dp(host, 11.0f), Ui.dp(host, 6.0f), Ui.dp(host, 11.0f), Ui.dp(host, 6.0f));
        reset.setBackground(Ui.stateBg(host, Ui.PAGE_LIGHT, Ui.PAGE_DEEP, Ui.GOLD_DARK, 6.0f));
        reset.setClickable(true);
        reset.setFocusable(true);
        reset.setOnClickListener(new View.OnClickListener() { // from class: com.magicbook.app.MainActivity$$ExternalSyntheticLambda9
            @Override // android.view.View.OnClickListener
            public final void onClick(View view) {
                BookScreen.this.lambda$addResetChip$10(view);
            }
        });
        parent.addView(reset);
    }
    public /* synthetic */ void lambda$addResetChip$10(View v) {
        resetFilters();
    }
    public void toggleAll() {
        host.allSelected = !host.allSelected;
        if (host.allSelected) {
            host.selectedSections.clear();
        } else if (host.selectedSections.isEmpty()) {
            host.allSelected = true;
        }
        updateChips();
        refreshRows();
    }
    public void lambda$showCharacter$6(String section) {
        if (host.selectedSections.contains(section)) {
            host.selectedSections.remove(section);
        } else {
            host.selectedSections.add(section);
            host.allSelected = false;
        }
        if (host.selectedSections.isEmpty()) {
            host.allSelected = true;
        }
        updateChips();
        refreshRows();
    }
    private void resetFilters() {
        host.allSelected = true;
        host.selectedSections.clear();
        updateChips();
        refreshRows();
    }
    private void updateChips() {
        for (Map.Entry<String, TextView> entry : host.chipViews.entrySet()) {
            boolean selected = entry.getKey().equals(MainActivity.ALL_FILTER) ? host.allSelected : host.selectedSections.contains(entry.getKey());
            Ui.applyChip(entry.getValue(), selected);
        }
    }
    private void toggleSpellSection(String section) {
        if (host.collapsedSpellSections.contains(section)) {
            host.collapsedSpellSections.remove(section);
        } else {
            host.collapsedSpellSections.add(section);
        }
        refreshRows();
    }
    private void refreshRows() {
        if (host.rowsAdapter == null || host.currentCharacter == null) {
            return;
        }
        List<Spell> spells = host.store.getSpells(host.currentCharacter);
        List<Spell> visible = new ArrayList<>();
        for (Spell spell : spells) {
            if (host.allSelected || host.selectedSections.isEmpty() || host.selectedSections.contains(spell.section())) {
                visible.add(spell);
            }
        }
        Collections.sort(visible, new Comparator<Spell>() { // from class: com.magicbook.app.MainActivity.1
            @Override // java.util.Comparator
            public int compare(Spell first, Spell second) {
                int rankFirst = first.isCurse ? 0 : first.level;
                int rankSecond = second.isCurse ? 0 : second.level;
                int bySection = Integer.compare(rankFirst, rankSecond);
                if (bySection != 0) {
                    return bySection;
                }
                return first.name.compareToIgnoreCase(second.name);
            }
        });
        List<SpellRowsAdapter.Row> rows = new ArrayList<>();
        String previousSection = null;
        int index = 0;
        for (Spell spell2 : visible) {
            String section = spell2.section();
            if (!section.equals(previousSection)) {
                SpellRowsAdapter.Row header = new SpellRowsAdapter.Row();
                header.header = section;
                header.collapsed = host.collapsedSpellSections.contains(section);
                rows.add(header);
                previousSection = section;
                index = 0;
            }
            if (host.collapsedSpellSections.contains(section)) {
                continue;
            }
            SpellRowsAdapter.Row row = new SpellRowsAdapter.Row();
            row.spell = spell2;
            boolean z = true;
            if (index % 2 != 1) {
                z = false;
            }
            row.alt = z;
            rows.add(row);
            index++;
        }
        if (rows.isEmpty()) {
            SpellRowsAdapter.Row empty = new SpellRowsAdapter.Row();
            empty.empty = "Заклинаний нет.\nНажмите «+ Заклинание».";
            rows.add(empty);
        }
        host.rowsAdapter.setRows(rows);
    }
    private void confirmDeleteCharacter() {
        final String name = host.currentCharacter;
        if (name == null) {
            return;
        }
        BookDialog.confirm(host, "Удалить персонажа", "Удалить персонажа «" + name + "»?\n\nВсе его заклинания тоже будут удалены.", "Удалить", new Runnable() { // from class: com.magicbook.app.MainActivity$$ExternalSyntheticLambda38
            @Override // java.lang.Runnable
            public final void run() {
                BookScreen.this.lambda$confirmDeleteCharacter$11(name);
            }
        });
    }
    public /* synthetic */ void lambda$confirmDeleteCharacter$11(String name) {
        host.store.deleteCharacter(name);
        showMain();
    }
    private void openOwnedSheet(final Spell spell) {
        List<DescriptionBlock> list;
        List<DescriptionBlock> cached = host.store.getDescription(spell);
        String str = spell.name;
        if (cached.isEmpty()) {
            list = DescriptionBlock.plainBlocks("Загрузка описания…");
        } else {
            list = cached;
        }
        final SpellSheet dialog = new SpellSheet(host, str, list);
        host.sheet = dialog;
        host.sheetLink = host.linkOf(spell);
        if (host.sheetLink.isEmpty()) {
            host.sheetLink = host.linkFor(spell.name);
        }
        dialog.addButton("Удалить из книги", false, true, new Runnable() { // from class: com.magicbook.app.MainActivity$$ExternalSyntheticLambda10
            @Override // java.lang.Runnable
            public final void run() {
                BookScreen.this.lambda$openOwnedSheet$13(spell, dialog);
            }
        });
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
        dialog.setOnDismiss(new Runnable() { // from class: com.magicbook.app.MainActivity$$ExternalSyntheticLambda12
            @Override // java.lang.Runnable
            public final void run() {
                BookScreen.this.lambda$openOwnedSheet$14(dialog);
            }
        });
        dialog.show();
        if (!cached.isEmpty()) {
            host.ensureCreatures(DescriptionBlock.collectCreatures(cached).keySet());
        } else {
            host.hideKeyboard();
            host.fetchDescription(spell, new TextCallback() { // from class: com.magicbook.app.MainActivity$$ExternalSyntheticLambda13
                @Override // com.magicbook.app.MainActivity.TextCallback
                public final void onText(List list2, boolean z) {
                    BookScreen.this.lambda$openOwnedSheet$15(dialog, list2, z);
                }
            });
        }
    }
    public /* synthetic */ void lambda$openOwnedSheet$13(final Spell spell, final SpellSheet dialog) {
        BookDialog.confirm(host, "Удалить заклинание", "Удалить «" + spell.name + "» из книги персонажа «" + host.currentCharacter + "»?", "Удалить", new Runnable() { // from class: com.magicbook.app.MainActivity$$ExternalSyntheticLambda29
            @Override // java.lang.Runnable
            public final void run() {
                BookScreen.this.lambda$openOwnedSheet$12(spell, dialog);
            }
        });
    }
    public /* synthetic */ void lambda$openOwnedSheet$12(Spell spell, SpellSheet dialog) {
        host.store.deleteSpell(host.currentCharacter, spell);
        if (host.sheet == dialog) {
            dialog.dismiss();
        }
        showCharacter(host.currentCharacter);
    }
    public /* synthetic */ void lambda$openOwnedSheet$14(SpellSheet dialog) {
        if (host.sheet == dialog) {
            host.sheet = null;
            host.sheetLink = "";
        }
    }
    public /* synthetic */ void lambda$openOwnedSheet$15(SpellSheet dialog, List blocks, boolean ok) {
        if (host.sheet == dialog) {
            dialog.setBlocks(blocks);
            if (ok) {
                host.ensureCreatures(DescriptionBlock.collectCreatures(blocks).keySet());
            }
        }
    }
}
