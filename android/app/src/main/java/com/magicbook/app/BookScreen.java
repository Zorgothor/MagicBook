package com.magicbook.app;

import com.magicbook.app.ui.Ui;
import com.magicbook.app.ui.Motion;
import com.magicbook.app.ui.FlowLayout;
import com.magicbook.app.ui.BookDialog;
import com.magicbook.app.ui.FilterButton;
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
import android.app.Dialog;
import android.content.DialogInterface;
import android.content.Intent;
import android.graphics.Color;
import android.graphics.drawable.ColorDrawable;
import android.net.Uri;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.text.Editable;
import android.text.InputFilter;
import android.text.InputType;
import android.text.Spanned;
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
    private boolean showItemsMode = false;
    private String itemsFilterCharacter = "";
    private String itemsSearchQuery = "";
    private boolean itemsFiltersCollapsed = false;
    private final Set<String> itemsTypeSelected = new LinkedHashSet<>();
    private final Set<String> itemsRaritySelected = new LinkedHashSet<>();
    private final Set<String> itemsAttunementSelected = new LinkedHashSet<>();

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
        showItemsMode = false;
        itemsFilterCharacter = "";
        itemsSearchQuery = "";
        itemsFiltersCollapsed = false;
        itemsTypeSelected.clear();
        itemsRaritySelected.clear();
        itemsAttunementSelected.clear();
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
                        showCharacterView(title, showItemsMode);
                    }
                });
    }
    void showCharacter(String name) {
        showCharacterView(name, false);
    }
    void showCharacterItems(String name) {
        showCharacterView(name, true);
    }
    void showCharacterView(String name, boolean itemsMode) {
        showItemsMode = itemsMode;
        renderCharacter(name);
    }
    void notifyCharacterItemsChanged(String name) {
        if ("character".equals(host.currentScreen) && showItemsMode
                && name != null && name.equals(host.currentCharacter)) {
            renderCharacter(name);
        }
    }
    private void renderCharacter(String name) {
        boolean itemsMode = showItemsMode;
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
            int screenWidth = host.getResources().getDisplayMetrics().widthPixels;
            TextView eyebrow = Ui.eyebrow(host, "Лист персонажа", Ui.INK_SOFT);
            eyebrow.setGravity(Gravity.CENTER);
            column.addView(eyebrow, Ui.margins(host, -1, -2,
                    12.0f, 10.0f, 12.0f, 0.0f));
            LinearLayout topBar = new LinearLayout(host);
            topBar.setOrientation(0);
            topBar.setGravity(Gravity.CENTER_VERTICAL);
            topBar.setPadding(Ui.dp(host, 12.0f), Ui.dp(host, 2.0f),
                    Ui.dp(host, 12.0f), 0);
            int buttonHeight = Ui.dp(host, 42.0f);
            TextView back = Ui.button(host, "Назад", false, true, "back");
            back.setOnClickListener(new View.OnClickListener() { // from class: com.magicbook.app.MainActivity$$ExternalSyntheticLambda15
                @Override
                public void onClick(View view) {
                    BookScreen.this.lambda$showCharacter$3(view);
                }
            });
            topBar.addView(back, new LinearLayout.LayoutParams(-2, buttonHeight));

            LinearLayout nameRow = new LinearLayout(host);
            nameRow.setOrientation(0);
            nameRow.setGravity(Gravity.CENTER);
            TextView rename = Ui.iconButton(host, "Изменить имя", "pencil",
                    Ui.ACCENT, 17.0f, 42.0f);
            rename.setContentDescription("Изменить имя персонажа");
            rename.setOnClickListener(new View.OnClickListener() {
                @Override
                public void onClick(View view) {
                    promptRenameCharacter(name);
                }
            });
            nameRow.addView(rename, Ui.margins(host, -2, buttonHeight,
                    0.0f, 0.0f, 6.0f, 0.0f));
            final TextView title = Ui.title(host, name, 21.0f, Ui.ACCENT_DARK);
            title.setSingleLine(false);
            title.setGravity(Gravity.CENTER);
            title.setMaxWidth(Math.max(Ui.dp(host, 120.0f),
                    screenWidth - Ui.dp(host, 240.0f)));
            nameRow.addView(title, new LinearLayout.LayoutParams(-2, -2));
            topBar.addView(nameRow, new LinearLayout.LayoutParams(0, -2, 1.0f));
            final View topBalance = new View(host);
            topBar.addView(topBalance, new LinearLayout.LayoutParams(0, 1));
            column.addView(topBar);
            topBalance.post(new Runnable() {
                @Override
                public void run() {
                    android.view.ViewGroup.LayoutParams params =
                            topBalance.getLayoutParams();
                    params.width = back.getWidth();
                    topBalance.setLayoutParams(params);
                }
            });
            TextView subtitle = Ui.italic(host,
                    itemsMode ? "магические предметы персонажа"
                            : "заклинания персонажа",
                    10.5f, Ui.INK_SOFT);
            subtitle.setGravity(Gravity.CENTER);
            column.addView(subtitle, Ui.margins(host, -1, -2,
                    12.0f, 2.0f, 12.0f, 0.0f));
            LinearLayout addRow = new LinearLayout(host);
            addRow.setOrientation(LinearLayout.HORIZONTAL);
            TextView add = Ui.button(host,
                    itemsMode ? "Добавить предмет" : "Заклинание",
                    true, true, "plus");
            add.setOnClickListener(new View.OnClickListener() { // from class: com.magicbook.app.MainActivity$$ExternalSyntheticLambda16
                @Override // android.view.View.OnClickListener
                public final void onClick(View view) {
                    if (itemsMode) {
                        host.openMagicItemsForCharacter(name);
                    } else {
                        host.showSearch();
                    }
                }
            });
            addRow.addView(add, new LinearLayout.LayoutParams(-1,
                    Ui.dp(host, 44.0f)));
            column.addView(addRow, Ui.margins(host, -1, -2,
                    12.0f, 2.0f, 12.0f, 6.0f));
            LinearLayout toggleRow = new LinearLayout(host);
            toggleRow.setOrientation(LinearLayout.HORIZONTAL);
            toggleRow.setGravity(Gravity.CENTER_VERTICAL);
            TextView viewToggle = Ui.button(host,
                    itemsMode ? "Книга заклинаний" : "Магические предметы",
                    false, true, "tab");
            viewToggle.setContentDescription(
                    itemsMode ? "Книга заклинаний" : "Магические предметы");
            viewToggle.setOnClickListener(new View.OnClickListener() {
                @Override
                public void onClick(View view) {
                    BookScreen.this.showCharacterView(name, !itemsMode);
                }
            });
            toggleRow.addView(viewToggle, new LinearLayout.LayoutParams(-1,
                    Ui.dp(host, 40.0f)));
            column.addView(toggleRow, Ui.margins(host, -1, -2,
                    12.0f, 0.0f, 12.0f, 4.0f));
            column.addView(Ui.divider(host), Ui.margins(host, -1, Math.max(1, Ui.dp(host, 1.0f)), 14.0f, 2.0f, 14.0f, 0.0f));
            if (itemsMode) {
                if (!name.equals(itemsFilterCharacter)) {
                    itemsFilterCharacter = name;
                    itemsSearchQuery = "";
                    itemsFiltersCollapsed = false;
                    itemsTypeSelected.clear();
                    itemsRaritySelected.clear();
                    itemsAttunementSelected.clear();
                }
                buildCharacterItemsContent(column, name);
                addCharacterBottom(column);
                host.renderStatus();
                if (fromSearch) {
                    lastScreenKey = "";
                }
                animateScreen("character:" + name + ":items", column);
                return;
            }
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
            addCharacterBottom(column);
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
    private void addCharacterBottom(LinearLayout column) {
        LinearLayout bottom = new LinearLayout(host);
        bottom.setOrientation(LinearLayout.HORIZONTAL);
        bottom.setGravity(Gravity.CENTER_VERTICAL);
        bottom.setPadding(Ui.dp(host, 12.0f), Ui.dp(host, 4.0f),
                Ui.dp(host, 12.0f), Ui.dp(host, 10.0f));
        host.statusView = Ui.italic(host, host.statusText, 10.5f, Ui.INK_SOFT);
        bottom.addView(host.statusView, new LinearLayout.LayoutParams(0, -2, 1.0f));
        TextView delete = Ui.dangerButton(host, "Удалить персонажа", true,
                "trash");
        delete.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View view) {
                confirmDeleteCharacter();
            }
        });
        bottom.addView(delete);
        column.addView(bottom);
    }

    private void buildCharacterItemsContent(final LinearLayout column,
                                             final String name) {
        final List<Store.CharacterItem> items =
                host.store.getCharacterItems(name);
        final Runnable[] refreshRef = new Runnable[1];
        Runnable filterChanged = new Runnable() {
            @Override
            public void run() {
                if (refreshRef[0] != null) {
                    refreshRef[0].run();
                }
            }
        };

        LinearLayout searchCard = new LinearLayout(host);
        searchCard.setOrientation(LinearLayout.VERTICAL);
        searchCard.setBackground(Ui.rounded(Ui.PAGE_ALT, Ui.GOLD_DARK,
                Ui.dp(host, 1.0f), Ui.dp(host, 8.0f)));
        searchCard.setPadding(Ui.dp(host, 10.0f), Ui.dp(host, 8.0f),
                Ui.dp(host, 10.0f), Ui.dp(host, 8.0f));
        LinearLayout searchRow = new LinearLayout(host);
        searchRow.setOrientation(LinearLayout.HORIZONTAL);
        searchRow.setGravity(Gravity.CENTER_VERTICAL);
        searchCard.addView(searchRow, new LinearLayout.LayoutParams(-1, -2));
        final EditText searchInput = new EditText(host);
        searchInput.setHint("Поиск по названию");
        searchInput.setSingleLine(true);
        searchInput.setTextSize(14.0f);
        searchInput.setTextColor(Ui.INK);
        searchInput.setHintTextColor(Ui.INK_SOFT);
        searchInput.setTypeface(Ui.serif());
        searchInput.setBackground(Ui.rounded(Ui.PAGE_LIGHT,
                Ui.GOLD_DARK, Ui.dp(host, 1.0f), Ui.dp(host, 6.0f)));
        searchInput.setCompoundDrawablesRelativeWithIntrinsicBounds(
                Ui.icon(host, "search", 16.0f, Ui.INK_SOFT),
                null, null, null);
        searchInput.setCompoundDrawablePadding(Ui.dp(host, 8.0f));
        searchInput.setPadding(Ui.dp(host, 10.0f), Ui.dp(host, 6.0f),
                Ui.dp(host, 10.0f), Ui.dp(host, 6.0f));
        if (!itemsSearchQuery.isEmpty()) {
            searchInput.setText(itemsSearchQuery);
            searchInput.setSelection(searchInput.length());
        }
        searchRow.addView(searchInput,
                new LinearLayout.LayoutParams(0, -2, 1.0f));
        TextView filtersToggle = Ui.button(host, "Фильтры", false, true,
                "filter");
        searchRow.addView(filtersToggle, Ui.margins(host, -2, -2,
                6.0f, 0.0f, 0.0f, 0.0f));

        final LinearLayout filterPanel = new LinearLayout(host);
        filterPanel.setOrientation(LinearLayout.VERTICAL);
        searchCard.addView(filterPanel, Ui.margins(host, -1, -2,
                0.0f, 6.0f, 0.0f, 0.0f));
        filterPanel.setVisibility(itemsFiltersCollapsed
                ? View.GONE : View.VISIBLE);
        filtersToggle.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View view) {
                itemsFiltersCollapsed = !itemsFiltersCollapsed;
                if (itemsFiltersCollapsed) {
                    Motion.panelOut(filterPanel, null);
                } else {
                    Motion.panelIn(filterPanel);
                }
            }
        });

        LinearLayout filtersTop = new LinearLayout(host);
        filtersTop.setOrientation(LinearLayout.HORIZONTAL);
        filtersTop.setGravity(Gravity.CENTER_VERTICAL);
        filterPanel.addView(filtersTop,
                new LinearLayout.LayoutParams(-1, -2));
        final FilterButton typeFilter = addCharacterItemFilter(filtersTop,
                "Тип", filterChanged);
        final FilterButton rarityFilter = addCharacterItemFilter(filtersTop,
                "Редкость", filterChanged);
        LinearLayout filtersBottom = new LinearLayout(host);
        filtersBottom.setOrientation(LinearLayout.HORIZONTAL);
        filtersBottom.setGravity(Gravity.CENTER_VERTICAL);
        filterPanel.addView(filtersBottom,
                new LinearLayout.LayoutParams(-1, -2));
        final FilterButton attunementFilter = addCharacterItemFilter(
                filtersBottom, "Настройка", filterChanged);

        List<String> typeOptions = new ArrayList<>();
        List<String> rarityOptions = new ArrayList<>();
        List<String> attunementOptions = new ArrayList<>();
        for (Store.CharacterItem instance : items) {
            Store.MagicItemInfo info =
                    host.store.getMagicItemInfo(instance.itemId);
            if (info == null) {
                continue;
            }
            for (String value : info.types) {
                if (!value.isEmpty() && !typeOptions.contains(value)) {
                    typeOptions.add(value);
                }
            }
            for (String value : effectiveRarities(instance, info)) {
                if (!value.isEmpty() && !rarityOptions.contains(value)) {
                    rarityOptions.add(value);
                }
            }
            for (String value : info.attunements) {
                if (!value.isEmpty() && !attunementOptions.contains(value)) {
                    attunementOptions.add(value);
                }
            }
        }
        typeFilter.setOptions(typeOptions, new ArrayList<>(typeOptions));
        typeFilter.setSelected(new ArrayList<>(itemsTypeSelected));
        rarityFilter.setOptions(rarityOptions, new ArrayList<>(rarityOptions));
        rarityFilter.setSelected(new ArrayList<>(itemsRaritySelected));
        attunementFilter.setOptions(attunementOptions,
                new ArrayList<>(attunementOptions));
        attunementFilter.setSelected(
                new ArrayList<>(itemsAttunementSelected));

        column.addView(searchCard, Ui.margins(host, -1, -2,
                12.0f, 4.0f, 12.0f, 4.0f));

        LinearLayout meta = new LinearLayout(host);
        meta.setOrientation(LinearLayout.HORIZONTAL);
        meta.setGravity(Gravity.CENTER_VERTICAL);
        filterPanel.addView(meta, Ui.margins(host, -1, -2,
                0.0f, 6.0f, 0.0f, 0.0f));
        View spacer = new View(host);
        meta.addView(spacer, new LinearLayout.LayoutParams(0, 1, 1.0f));
        TextView reset = Ui.button(host, "Сбросить", false, true, "close");
        reset.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View view) {
                typeFilter.clear(false);
                rarityFilter.clear(false);
                attunementFilter.clear(false);
                itemsTypeSelected.clear();
                itemsRaritySelected.clear();
                itemsAttunementSelected.clear();
                itemsSearchQuery = "";
                searchInput.setText("");
                if (refreshRef[0] != null) {
                    refreshRef[0].run();
                }
            }
        });
        meta.addView(reset, new LinearLayout.LayoutParams(-2, -2));
        TextView refresh = Ui.button(host, "Обновить", false, true,
                "refresh");
        refresh.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View view) {
                renderCharacter(name);
            }
        });
        meta.addView(refresh, Ui.margins(host, -2, -2,
                6.0f, 0.0f, 0.0f, 0.0f));

        ScrollView scroll = new ScrollView(host);
        scroll.setFillViewport(true);
        final LinearLayout listBox = host.column();
        listBox.setPadding(Ui.dp(host, 12.0f), Ui.dp(host, 2.0f),
                Ui.dp(host, 12.0f), Ui.dp(host, 4.0f));
        scroll.addView(listBox, new FrameLayout.LayoutParams(-1, -2));
        column.addView(scroll, new LinearLayout.LayoutParams(-1, 0, 1.0f));

        final Runnable refreshList = new Runnable() {
            @Override
            public void run() {
                itemsTypeSelected.clear();
                itemsTypeSelected.addAll(typeFilter.selectedValues());
                itemsRaritySelected.clear();
                itemsRaritySelected.addAll(rarityFilter.selectedValues());
                itemsAttunementSelected.clear();
                itemsAttunementSelected.addAll(
                        attunementFilter.selectedValues());
                populateCharacterItemsList(listBox, name, items);
            }
        };
        refreshRef[0] = refreshList;
        searchInput.addTextChangedListener(new TextWatcher() {
            @Override
            public void beforeTextChanged(CharSequence value, int start,
                                          int count, int after) {
            }

            @Override
            public void onTextChanged(CharSequence value, int start,
                                      int before, int count) {
            }

            @Override
            public void afterTextChanged(Editable value) {
                itemsSearchQuery = value == null
                        ? "" : value.toString().trim();
                if (refreshRef[0] != null) {
                    refreshRef[0].run();
                }
            }
        });
        refreshList.run();
        host.ensureCharacterItemDetails(name);
    }

    private FilterButton addCharacterItemFilter(LinearLayout parent,
                                                String label,
                                                Runnable onChange) {
        LinearLayout column = new LinearLayout(host);
        column.setOrientation(LinearLayout.VERTICAL);
        LinearLayout.LayoutParams params =
                new LinearLayout.LayoutParams(0, -2, 1.0f);
        params.setMargins(0, 0, Ui.dp(host, 5.0f), 0);
        column.setLayoutParams(params);
        parent.addView(column);
        TextView caption = Ui.eyebrow(host, label, Ui.INK_SOFT);
        caption.setGravity(Gravity.CENTER);
        column.addView(caption, new LinearLayout.LayoutParams(-1, -2));
        FilterButton button = new FilterButton(host, label, onChange);
        column.addView(button, Ui.margins(host, -1,
                Ui.dp(host, 42.0f), 0.0f, 2.0f, 0.0f, 0.0f));
        return button;
    }

    private static String joinValues(List<String> values) {
        StringBuilder out = new StringBuilder();
        for (String value : values) {
            if (out.length() > 0) {
                out.append(", ");
            }
            out.append(value);
        }
        return out.toString();
    }

    private static boolean containsAny(List<String> values,
                                       Set<String> selected) {
        for (String value : values) {
            if (selected.contains(value)) {
                return true;
            }
        }
        return false;
    }

    private static List<String> effectiveRarities(
            Store.CharacterItem instance, Store.MagicItemInfo info) {
        List<String> values = new ArrayList<>();
        if (instance != null && instance.rarity != null
                && !instance.rarity.trim().isEmpty()) {
            values.add(instance.rarity.trim());
        } else if (info != null) {
            values.addAll(info.rarities);
        }
        return values;
    }

    private void populateCharacterItemsList(final LinearLayout listBox,
                                            final String name,
                                            List<Store.CharacterItem> allItems) {
        listBox.removeAllViews();
        if (allItems.isEmpty()) {
            LinearLayout empty = Ui.card(host);
            empty.setGravity(Gravity.CENTER);
            android.widget.ImageView icon = Ui.imageIcon(host, "diamond",
                    34.0f, Ui.GOLD_DARK);
            empty.addView(icon, new LinearLayout.LayoutParams(-1,
                    Ui.dp(host, 44.0f)));
            TextView hint = Ui.italic(host,
                    "У персонажа пока нет магических предметов.\n\n"
                            + "Нажмите «Добавить предмет», чтобы выдать первый.",
                    14.0f, Ui.INK_SOFT);
            hint.setGravity(Gravity.CENTER);
            hint.setLineSpacing(Ui.dp(host, 4.0f), 1.0f);
            empty.addView(hint, Ui.margins(host, -1, -2,
                    8.0f, 6.0f, 8.0f, 12.0f));
            listBox.addView(empty, Ui.margins(host, -1, -2,
                    2.0f, 8.0f, 2.0f, 8.0f));
            return;
        }
        List<Store.CharacterItem> visible = new ArrayList<>();
        for (Store.CharacterItem instance : allItems) {
            Store.MagicItemInfo info =
                    host.store.getMagicItemInfo(instance.itemId);
            List<String> types = info == null
                    ? new ArrayList<>() : info.types;
            List<String> rarities = effectiveRarities(instance, info);
            List<String> attunements = info == null
                    ? new ArrayList<>() : info.attunements;
            if (!itemsTypeSelected.isEmpty()
                    && !containsAny(types, itemsTypeSelected)) {
                continue;
            }
            if (!itemsRaritySelected.isEmpty()
                    && !containsAny(rarities, itemsRaritySelected)) {
                continue;
            }
            if (!itemsAttunementSelected.isEmpty()
                    && !containsAny(attunements, itemsAttunementSelected)) {
                continue;
            }
            String baseName = info == null || info.name == null
                    ? instance.itemId : info.name;
            if (!SearchUtils.matchesName(baseName, itemsSearchQuery)) {
                continue;
            }
            visible.add(instance);
        }
        Collections.sort(visible, new Comparator<Store.CharacterItem>() {
            @Override
            public int compare(Store.CharacterItem first,
                               Store.CharacterItem second) {
                Store.MagicItemInfo firstInfo =
                        host.store.getMagicItemInfo(first.itemId);
                Store.MagicItemInfo secondInfo =
                        host.store.getMagicItemInfo(second.itemId);
                String firstName = firstInfo == null
                        || firstInfo.name == null
                        ? first.itemId : firstInfo.name;
                String secondName = secondInfo == null
                        || secondInfo.name == null
                        ? second.itemId : secondInfo.name;
                int rankFirst = SearchUtils.searchRank(
                        firstName, itemsSearchQuery);
                int rankSecond = SearchUtils.searchRank(
                        secondName, itemsSearchQuery);
                if (rankFirst != rankSecond) {
                    return rankFirst - rankSecond;
                }
                int byName = SearchUtils.normalizeName(firstName)
                        .compareTo(SearchUtils.normalizeName(secondName));
                if (byName != 0) {
                    return byName;
                }
                if (first.number != second.number) {
                    return first.number - second.number;
                }
                return first.id.compareTo(second.id);
            }
        });
        if (visible.isEmpty()) {
            TextView none = Ui.italic(host, "Ничего не найдено", 14.0f,
                    Ui.INK_SOFT);
            none.setGravity(Gravity.CENTER);
            listBox.addView(none, Ui.margins(host, -1, -2,
                    0.0f, 28.0f, 0.0f, 20.0f));
            return;
        }
        int index = 0;
        for (Store.CharacterItem instance : visible) {
            final Store.CharacterItem currentItem = instance;
            Store.MagicItemInfo info =
                    host.store.getMagicItemInfo(instance.itemId);
            LinearLayout row = new LinearLayout(host);
            row.setOrientation(LinearLayout.HORIZONTAL);
            row.setGravity(Gravity.CENTER_VERTICAL);
            row.setBackgroundColor(index % 2 == 0
                    ? Ui.PAGE_LIGHT : Ui.PAGE_ALT);
            row.setPadding(Ui.dp(host, 12.0f), Ui.dp(host, 8.0f),
                    Ui.dp(host, 8.0f), Ui.dp(host, 8.0f));
            row.setClickable(true);
            row.setFocusable(true);
            TextView icon = Ui.text(host, "", 1.0f, Color.TRANSPARENT);
            Ui.setIcon(icon, "diamond", 18.0f, Ui.GOLD_DARK);
            icon.setGravity(Gravity.CENTER);
            row.addView(icon, new LinearLayout.LayoutParams(
                    Ui.dp(host, 26.0f), -2));
            LinearLayout text = new LinearLayout(host);
            text.setOrientation(LinearLayout.VERTICAL);
            TextView label = Ui.bold(host,
                    host.store.characterItemDisplayName(name, instance),
                    15.5f, Ui.INK);
            label.setSingleLine(true);
            label.setEllipsize(TextUtils.TruncateAt.END);
            text.addView(label, new LinearLayout.LayoutParams(-1, -2));
            boolean varyingRarity = info != null
                    && ItemRarity.isVarying(info.rarities, info.blocks);
            List<String> rarityVariants = varyingRarity
                    ? ItemRarity.variants(info.blocks) : new ArrayList<String>();
            boolean showRarityPicker = !rarityVariants.isEmpty();
            String metaText = "";
            if (info != null) {
                StringBuilder meta = new StringBuilder();
                if (!info.types.isEmpty()) {
                    meta.append(joinValues(info.types));
                }
                if (!showRarityPicker && !info.rarities.isEmpty()) {
                    if (meta.length() > 0) {
                        meta.append(" · ");
                    }
                    meta.append(joinValues(info.rarities));
                }
                if (!info.attunements.isEmpty()) {
                    if (meta.length() > 0) {
                        meta.append(" · ");
                    }
                    meta.append(joinValues(info.attunements)
                            .toLowerCase(Locale.ROOT));
                }
                metaText = meta.toString();
            }
            TextView metaView = Ui.text(host, metaText, 11.5f, Ui.INK_SOFT);
            metaView.setSingleLine(true);
            metaView.setEllipsize(TextUtils.TruncateAt.END);
            text.addView(metaView, Ui.margins(host, -1, -2,
                    0.0f, 2.0f, 0.0f, 0.0f));
            if (showRarityPicker) {
                final List<String> options = rarityVariants;
                String selectedRarity = currentItem.rarity == null
                        ? "" : currentItem.rarity.trim();
                TextView picker = Ui.text(host,
                        selectedRarity.isEmpty()
                                ? "Редкость: выберите"
                                : "Редкость: " + selectedRarity,
                        11.5f, Ui.ACCENT_DARK);
                picker.setTypeface(Ui.serifBold());
                picker.setSingleLine(true);
                picker.setEllipsize(TextUtils.TruncateAt.END);
                picker.setGravity(Gravity.CENTER_VERTICAL);
                picker.setBackground(Ui.stateBg(host, Ui.PAGE,
                        Ui.PAGE_DEEP, Ui.GOLD_DARK, 6.0f));
                picker.setPadding(Ui.dp(host, 8.0f), 0,
                        Ui.dp(host, 6.0f), 0);
                picker.setCompoundDrawablesRelativeWithIntrinsicBounds(
                        null, null, Ui.icon(host, "down", 12.0f,
                                Ui.ACCENT), null);
                picker.setCompoundDrawablePadding(Ui.dp(host, 4.0f));
                picker.setContentDescription("Редкость");
                picker.setOnClickListener(new View.OnClickListener() {
                    @Override
                    public void onClick(View view) {
                        showRarityDialog(name, currentItem, options);
                    }
                });
                text.addView(picker, Ui.margins(host, -2,
                        Ui.dp(host, 30.0f), 0.0f, 4.0f, 0.0f, 0.0f));
            }
            row.addView(text, new LinearLayout.LayoutParams(0, -2, 1.0f));
            if (instance.chargesEnabled) {
                TextView charge = Ui.button(host,
                        host.store.characterItemChargesText(instance),
                        false, true);
                charge.setTextSize(2, 12.0f);
                charge.setSingleLine(true);
                charge.setPadding(Ui.dp(host, 2.0f), 0, Ui.dp(host, 2.0f), 0);
                charge.setGravity(Gravity.CENTER);
                charge.setContentDescription("Заряды");
                charge.setOnClickListener(new View.OnClickListener() {
                    @Override
                    public void onClick(View view) {
                        showChargesDialog(name, currentItem);
                    }
                });
                row.addView(charge, Ui.margins(host,
                        Ui.dp(host, 44.0f), Ui.dp(host, 44.0f),
                        0.0f, 0.0f, 4.0f, 0.0f));
            }
            TextView delete = Ui.iconButton(host, "Удалить предмет", "trash",
                    Ui.ACCENT, 17.0f, 38.0f, Ui.PAGE_LIGHT, Ui.PAGE_DEEP,
                    Ui.GOLD_DARK);
            delete.setContentDescription("Удалить предмет");
            delete.setOnClickListener(new View.OnClickListener() {
                @Override
                public void onClick(View view) {
                    confirmDeleteCharacterItem(name, currentItem);
                }
            });
            row.addView(delete, new LinearLayout.LayoutParams(
                    Ui.dp(host, 42.0f), Ui.dp(host, 40.0f)));
            row.setOnClickListener(new View.OnClickListener() {
                @Override
                public void onClick(View view) {
                    host.openCharacterItemOverlay(name, currentItem.id,
                            currentItem.itemId);
                }
            });
            listBox.addView(row, Ui.margins(host, -1, -2,
                    0.0f, 0.0f, 0.0f, 4.0f));
            index++;
        }
    }

    private void showRarityDialog(final String characterName,
                                  final Store.CharacterItem instance,
                                  final List<String> options) {
        if (instance == null || options == null || options.isEmpty()) {
            return;
        }
        final Dialog[] holder = new Dialog[1];
        final String selected = instance.rarity == null
                ? "" : instance.rarity.trim();
        LinearLayout list = host.column();
        for (final String option : options) {
            final boolean active = option.equals(selected);
            LinearLayout row = new LinearLayout(host);
            row.setOrientation(LinearLayout.HORIZONTAL);
            row.setGravity(Gravity.CENTER_VERTICAL);
            row.setClickable(true);
            row.setFocusable(true);
            row.setBackground(Ui.stateBg(host,
                    active ? Ui.PAGE_DEEP : Ui.PAGE_LIGHT,
                    Ui.PAGE_DEEP, Ui.GOLD_DARK, 7.0f));
            row.setPadding(Ui.dp(host, 12.0f), 0,
                    Ui.dp(host, 12.0f), 0);
            TextView label = Ui.bold(host, option, 14.0f,
                    active ? Ui.ACCENT_DARK : Ui.INK);
            row.addView(label, new LinearLayout.LayoutParams(0, -2, 1.0f));
            if (active) {
                TextView mark = Ui.text(host, "", 1.0f, Color.TRANSPARENT);
                Ui.setIcon(mark, "check", 16.0f, Ui.ACCENT);
                mark.setGravity(Gravity.CENTER);
                row.addView(mark, new LinearLayout.LayoutParams(
                        Ui.dp(host, 24.0f), -2));
            }
            row.setOnClickListener(new View.OnClickListener() {
                @Override
                public void onClick(View view) {
                    host.store.setCharacterItemRarity(
                            characterName, instance.id, option);
                    if (holder[0] != null) {
                        holder[0].dismiss();
                    }
                    notifyCharacterItemsChanged(characterName);
                }
            });
            list.addView(row, Ui.margins(host, -1, Ui.dp(host, 44.0f),
                    0.0f, 0.0f, 0.0f, 4.0f));
        }
        Dialog dialog = BookDialog.custom(host, "Редкость предмета",
                list, null);
        holder[0] = dialog;
    }

    private void showChargesDialog(final String characterName,
                                   final Store.CharacterItem instance) {
        if (instance == null) {
            return;
        }
        final int max = ItemCharges.normalizeMax(instance.chargesMax);
        final int[] lastValidMax = {max};
        final int[] lastValid = {
                ItemCharges.clamp(instance.chargesCurrent, max)
        };
        LinearLayout content = host.column();
        LinearLayout maxRow = new LinearLayout(host);
        maxRow.setOrientation(LinearLayout.HORIZONTAL);
        maxRow.setGravity(Gravity.CENTER_VERTICAL);
        content.addView(maxRow, new LinearLayout.LayoutParams(-1, -2));
        final TextView maxInfo = Ui.text(host,
                max > 0 ? "Максимум зарядов: " + max
                        : "Максимум зарядов не указан",
                13.5f, max > 0 ? Ui.INK : Ui.INK_SOFT);
        maxRow.addView(maxInfo, new LinearLayout.LayoutParams(0, -2, 1.0f));
        final EditText maxInput = new EditText(host);
        styleChargeInput(maxInput, 16.0f);
        maxInput.setText(max > 0 ? String.valueOf(max) : "");
        maxInput.setSelection(maxInput.length());
        maxRow.addView(maxInput, Ui.margins(host,
                Ui.dp(host, 72.0f), Ui.dp(host, 40.0f),
                8.0f, 0.0f, 0.0f, 0.0f));
        content.addView(Ui.text(host,
                        "Пусто или 0 — максимум не указан", 11.5f,
                        Ui.INK_SOFT),
                Ui.margins(host, -1, -2, 0.0f, 4.0f, 0.0f, 0.0f));
        content.addView(Ui.eyebrow(host, "Текущее количество зарядов",
                        Ui.INK_SOFT),
                Ui.margins(host, -1, -2, 0.0f, 10.0f, 0.0f, 3.0f));
        LinearLayout controls = new LinearLayout(host);
        controls.setOrientation(LinearLayout.HORIZONTAL);
        controls.setGravity(Gravity.CENTER_VERTICAL);
        content.addView(controls, new LinearLayout.LayoutParams(-1, -2));
        final TextView minus = Ui.button(host, "−", false, true);
        controls.addView(minus, new LinearLayout.LayoutParams(
                Ui.dp(host, 46.0f), Ui.dp(host, 42.0f)));
        final EditText input = new EditText(host);
        styleChargeInput(input, 18.0f);
        input.setText(String.valueOf(lastValid[0]));
        input.setSelection(input.length());
        controls.addView(input, Ui.margins(host, 0, Ui.dp(host, 42.0f),
                10.0f, 0.0f, 10.0f, 0.0f));
        LinearLayout.LayoutParams inputParams =
                (LinearLayout.LayoutParams) input.getLayoutParams();
        inputParams.width = 0;
        inputParams.weight = 1.0f;
        input.setLayoutParams(inputParams);
        final TextView plus = Ui.button(host, "+", false, true);
        controls.addView(plus, new LinearLayout.LayoutParams(
                Ui.dp(host, 46.0f), Ui.dp(host, 42.0f)));
        final TextView error = Ui.text(host, "", 11.5f, Ui.DANGER);
        content.addView(error, Ui.margins(host, -1, -2,
                0.0f, 6.0f, 0.0f, 0.0f));
        maxInput.addTextChangedListener(new TextWatcher() {
            @Override
            public void beforeTextChanged(CharSequence value, int start,
                                          int count, int after) {
            }

            @Override
            public void onTextChanged(CharSequence value, int start,
                                      int before, int count) {
            }

            @Override
            public void afterTextChanged(Editable value) {
                String raw = value == null ? "" : value.toString().trim();
                int parsed;
                if (raw.isEmpty()) {
                    parsed = 0;
                } else {
                    try {
                        parsed = Integer.parseInt(raw);
                    } catch (NumberFormatException exception) {
                        return;
                    }
                    if (parsed < 0 || parsed > ItemCharges.MAX_CHARGES) {
                        return;
                    }
                }
                lastValidMax[0] = parsed;
                maxInfo.setText(parsed > 0
                        ? "Максимум зарядов: " + parsed
                        : "Максимум зарядов не указан");
                maxInfo.setTextColor(parsed > 0 ? Ui.INK : Ui.INK_SOFT);
                int limit = ItemCharges.chargesLimit(parsed);
                String currentRaw = input.getText().toString().trim();
                int current = ItemCharges.parseCurrentValue(
                        currentRaw, limit);
                if (current >= 0) {
                    lastValid[0] = current;
                    error.setText("");
                    input.setTextColor(Ui.INK);
                    return;
                }
                if (lastValid[0] > limit) {
                    lastValid[0] = limit;
                    input.setText(String.valueOf(limit));
                    input.setSelection(input.length());
                    error.setText("");
                    input.setTextColor(Ui.INK);
                } else if (!currentRaw.isEmpty()) {
                    error.setText("Не более " + limit + " зарядов");
                    input.setTextColor(Ui.DANGER);
                }
            }
        });
        input.addTextChangedListener(new TextWatcher() {
            @Override
            public void beforeTextChanged(CharSequence value, int start,
                                          int count, int after) {
            }

            @Override
            public void onTextChanged(CharSequence value, int start,
                                      int before, int count) {
            }

            @Override
            public void afterTextChanged(Editable value) {
                int limit = ItemCharges.chargesLimit(lastValidMax[0]);
                String raw = value == null ? "" : value.toString().trim();
                int parsed = ItemCharges.parseCurrentValue(raw, limit);
                if (parsed < 0) {
                    error.setText(raw.isEmpty() || !raw.matches("\\d+")
                            ? "Введите целое число от 0 до " + limit
                            : "Не более " + limit + " зарядов");
                    input.setTextColor(Ui.DANGER);
                    return;
                }
                lastValid[0] = parsed;
                error.setText("");
                input.setTextColor(Ui.INK);
            }
        });
        minus.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View view) {
                stepChargesInput(input, lastValid,
                        ItemCharges.chargesLimit(lastValidMax[0]),
                        -1, error);
            }
        });
        plus.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View view) {
                stepChargesInput(input, lastValid,
                        ItemCharges.chargesLimit(lastValidMax[0]),
                        1, error);
            }
        });
        final Dialog[] holder = new Dialog[1];
        final boolean[] saved = {false};
        final Runnable commit = new Runnable() {
            @Override
            public void run() {
                if (saved[0]) {
                    return;
                }
                saved[0] = true;
                int newMax = ItemCharges.parseMaxValue(
                        maxInput.getText().toString().trim());
                if (newMax < 0) {
                    newMax = lastValidMax[0];
                }
                int limit = ItemCharges.chargesLimit(newMax);
                String raw = input.getText().toString().trim();
                int parsed = ItemCharges.parseCurrentValue(raw, limit);
                int value = parsed >= 0 ? parsed
                        : Math.min(lastValid[0], limit);
                if (newMax != max) {
                    host.store.setCharacterItemChargesMax(
                            characterName, instance.id, newMax);
                }
                host.store.setCharacterItemChargesCurrent(
                        characterName, instance.id, value);
                notifyCharacterItemsChanged(characterName);
            }
        };
        LinearLayout footer = new LinearLayout(host);
        footer.setOrientation(LinearLayout.HORIZONTAL);
        footer.setGravity(Gravity.CENTER_VERTICAL);
        TextView close = Ui.button(host, "Закрыть", true, true, "check");
        close.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View view) {
                commit.run();
                if (holder[0] != null) {
                    holder[0].dismiss();
                }
            }
        });
        footer.addView(close, new LinearLayout.LayoutParams(
                0, Ui.dp(host, 42.0f), 1.0f));
        final Dialog dialog = BookDialog.custom(host, "Заряды предмета",
                content, input, footer);
        holder[0] = dialog;
        dialog.setOnDismissListener(new DialogInterface.OnDismissListener() {
            @Override
            public void onDismiss(DialogInterface unused) {
                commit.run();
            }
        });
    }

    private void styleChargeInput(EditText input, float textSize) {
        input.setInputType(InputType.TYPE_CLASS_NUMBER);
        input.setSingleLine(true);
        input.setFilters(new InputFilter[]{
                new InputFilter() {
                    @Override
                    public CharSequence filter(CharSequence source,
                                               int start, int end,
                                               Spanned dest, int dstart,
                                               int dend) {
                        if (source == null) {
                            return null;
                        }
                        for (int index = start; index < end; index++) {
                            char value = source.charAt(index);
                            if (value < '0' || value > '9') {
                                return "";
                            }
                        }
                        return null;
                    }
                },
                new InputFilter.LengthFilter(2)
        });
        input.setTextSize(2, textSize);
        input.setGravity(Gravity.CENTER);
        input.setTypeface(Ui.serifBold());
        input.setTextColor(Ui.INK);
        input.setBackground(Ui.rounded(Ui.PAGE_LIGHT, Ui.GOLD_DARK,
                Ui.dp(host, 1.0f), Ui.dp(host, 7.0f)));
        input.setPadding(Ui.dp(host, 6.0f), Ui.dp(host, 8.0f),
                Ui.dp(host, 6.0f), Ui.dp(host, 8.0f));
    }

    private static void stepChargesInput(EditText input, int[] lastValid,
                                         int limit, int delta,
                                         TextView error) {
        String raw = input.getText().toString().trim();
        int parsed = ItemCharges.parseCurrentValue(raw, limit);
        int base = parsed >= 0 ? parsed : lastValid[0];
        int value = Math.max(0, Math.min(limit, base + delta));
        lastValid[0] = value;
        input.setText(String.valueOf(value));
        input.setSelection(input.length());
        input.setTextColor(Ui.INK);
        if (error != null) {
            error.setText("");
        }
    }

    private void confirmDeleteCharacterItem(final String characterName,
                                            final Store.CharacterItem instance) {
        BookDialog.confirm(host, "Удалить магический предмет",
                "Удалить этот магический предмет у персонажа?",
                "Удалить", new Runnable() {
                    @Override
                    public void run() {
                        host.store.deleteCharacterItem(characterName,
                                instance.id);
                        if (host.currentCharacter != null
                                && host.currentCharacter.equals(characterName)) {
                            showCharacterView(characterName, true);
                        }
                    }
                });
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
