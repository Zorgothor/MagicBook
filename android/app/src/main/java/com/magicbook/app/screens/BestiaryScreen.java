package com.magicbook.app.screens;

import com.magicbook.app.DescriptionBlock;
import com.magicbook.app.SearchUtils;

import com.magicbook.app.ui.Ui;
import com.magicbook.app.ui.Motion;
import com.magicbook.app.ui.BookDialog;
import com.magicbook.app.ui.SpellSheet;
import com.magicbook.app.api.DndApi;
import com.magicbook.app.api.BestiaryApi;
import com.magicbook.app.api.BestiaryLinks;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.DialogInterface;
import android.content.res.ColorStateList;
import android.graphics.Color;
import android.graphics.drawable.ColorDrawable;
import android.os.Handler;
import android.text.Editable;
import android.text.TextUtils;
import android.text.TextWatcher;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.AdapterView;
import android.widget.BaseAdapter;
import android.widget.CheckBox;
import android.widget.EditText;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.ListView;
import android.widget.ScrollView;
import android.widget.TextView;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;
import java.util.concurrent.ExecutorService;

/** Экран раздела «Бестиарий». */
public final class BestiaryScreen extends LinearLayout {
    private static final String ALL_TEXT = "Все";
    private static final String ONLINE_TEXT = "● Онлайн";
    private static final String LOADING_TEXT = "Загрузка бестиария с dnd.su…";

    private final Activity activity;
    private final ExecutorService executor;
    private final Handler main;
    private final List<BestiaryApi.Creature> filtered = new ArrayList<>();
    private final Set<String> sheetLoading = new HashSet<>();
    private final CreatureAdapter adapter;
    private final ListView listView;
    private final TextView emptyView;
    private final TextView statusView;
    private final TextView countView;
    private final FilterButton letterFilter;
    private final FilterButton crFilter;
    private final FilterButton typeFilter;
    private final FilterButton sizeFilter;
    private final LinearLayout filterPanel;
    private final TextView noticeView;
    private final TextView pickView;
    private final EditText searchInput;
    private SceneAdder sceneAdder;
    private PickListener pickListener;
    private String searchQuery = "";
    private BestiaryApi.Snapshot snapshot;
    private boolean loading;
    private boolean loaded;
    private Set<String> allowedLinks = null;
    private Set<String> allowedNames = new HashSet<>();
    private String pendingLink = "";
    private String pendingCreature = "";
    private SpellSheet sheet;
    private SpellSheet nestedSpellSheet;
    private String sheetPath = "";

    public interface SceneAdder {
        void add(String link, String name);
    }

    public interface PickListener {
        void onPicked(String link, String name);
    }

    public void setSceneAdder(SceneAdder adder) {
        this.sceneAdder = adder;
        if (this.adapter != null) {
            this.adapter.notifyDataSetChanged();
        }
    }

    public void startPick(PickListener listener) {
        this.pickListener = listener;
        this.pickView.setVisibility(View.VISIBLE);
        this.adapter.notifyDataSetChanged();
        this.listView.setSelection(0);
    }

    public void cancelPick() {
        this.pickListener = null;
        this.pickView.setVisibility(View.GONE);
        this.adapter.notifyDataSetChanged();
    }

    public boolean pickActive() {
        return this.pickListener != null;
    }

    public BestiaryScreen(Activity activity, ExecutorService executor, Handler main) {
        super(activity);
        this.activity = activity;
        this.executor = executor;
        this.main = main;
        setOrientation(VERTICAL);
        setBackground(Ui.pageBackground());
        setPadding(Ui.dp(activity, 16.0f), Ui.dp(activity, 8.0f),
                Ui.dp(activity, 16.0f), Ui.dp(activity, 6.0f));

        LinearLayout head = new LinearLayout(activity);
        head.setOrientation(HORIZONTAL);
        head.setGravity(Gravity.CENTER_VERTICAL);
        addView(head, new LayoutParams(-1, -2));
        LinearLayout headText = new LinearLayout(activity);
        headText.setOrientation(VERTICAL);
        head.addView(headText, new LayoutParams(0, -2, 1.0f));
        headText.addView(Ui.eyebrow(activity, "Бестиарий — D&D 5E",
                Ui.INK_SOFT));
        headText.addView(Ui.title(activity, "Бестиарий", 20.0f,
                Ui.ACCENT_DARK));
        this.countView = Ui.pill(activity, "—", Ui.ACCENT_DARK,
                Ui.PAGE_DEEP, Ui.GOLD_DARK);
        head.addView(this.countView);

        LinearLayout searchCard = new LinearLayout(activity);
        searchCard.setOrientation(VERTICAL);
        searchCard.setBackground(Ui.rounded(Ui.PAGE_ALT, Ui.GOLD_DARK,
                Ui.dp(activity, 1.0f), Ui.dp(activity, 8.0f)));
        searchCard.setPadding(Ui.dp(activity, 10.0f), Ui.dp(activity, 8.0f),
                Ui.dp(activity, 10.0f), Ui.dp(activity, 8.0f));
        addView(searchCard, new LayoutParams(-1, -2));

        LinearLayout searchRow = new LinearLayout(activity);
        searchRow.setOrientation(HORIZONTAL);
        searchRow.setGravity(Gravity.CENTER_VERTICAL);
        searchCard.addView(searchRow, new LayoutParams(-1, -2));
        this.searchInput = new EditText(activity);
        this.searchInput.setHint("Поиск по названию");
        this.searchInput.setSingleLine(true);
        this.searchInput.setTextSize(14.0f);
        this.searchInput.setTextColor(Ui.INK);
        this.searchInput.setHintTextColor(Ui.INK_SOFT);
        this.searchInput.setTypeface(Ui.serif());
        this.searchInput.setBackground(Ui.rounded(Ui.PAGE_LIGHT,
                Ui.GOLD_DARK, Ui.dp(activity, 1.0f), Ui.dp(activity, 6.0f)));
        this.searchInput.setCompoundDrawablesRelativeWithIntrinsicBounds(
                Ui.icon(activity, "search", 16.0f, Ui.INK_SOFT),
                null, null, null);
        this.searchInput.setCompoundDrawablePadding(Ui.dp(activity, 8.0f));
        this.searchInput.setPadding(Ui.dp(activity, 10.0f), Ui.dp(activity, 6.0f),
                Ui.dp(activity, 10.0f), Ui.dp(activity, 6.0f));
        this.searchInput.addTextChangedListener(new TextWatcher() {
            @Override
            public void beforeTextChanged(CharSequence value, int start, int count,
                                          int after) {
            }

            @Override
            public void onTextChanged(CharSequence value, int start, int before,
                                      int count) {
            }

            @Override
            public void afterTextChanged(Editable value) {
                searchQuery = value == null ? "" : value.toString().trim();
                applyFilters();
            }
        });
        searchRow.addView(this.searchInput, new LayoutParams(0, -2, 1.0f));
        TextView filtersToggle = Ui.button(activity, "Фильтры", false, true,
                "filter");
        searchRow.addView(filtersToggle, Ui.margins(activity, -2, -2,
                6.0f, 0.0f, 0.0f, 0.0f));

        Runnable filterChanged = new Runnable() {
            @Override
            public void run() {
                applyFilters();
            }
        };
        this.filterPanel = new LinearLayout(activity);
        this.filterPanel.setOrientation(VERTICAL);
        searchCard.addView(this.filterPanel, Ui.margins(activity, -1, -2,
                0.0f, 6.0f, 0.0f, 0.0f));
        this.filterPanel.setVisibility(View.GONE);
        filtersToggle.setOnClickListener(new OnClickListener() {
            @Override
            public void onClick(View view) {
                if (filterPanel.getVisibility() == View.VISIBLE) {
                    Motion.panelOut(filterPanel, null);
                } else {
                    Motion.panelIn(filterPanel);
                }
            }
        });

        LinearLayout filtersTop = new LinearLayout(activity);
        filtersTop.setOrientation(HORIZONTAL);
        filtersTop.setGravity(Gravity.CENTER_VERTICAL);
        this.filterPanel.addView(filtersTop, new LayoutParams(-1, -2));
        this.letterFilter = addFilter(filtersTop, "Буква", filterChanged);
        this.crFilter = addFilter(filtersTop, "CR", filterChanged);
        LinearLayout filtersBottom = new LinearLayout(activity);
        filtersBottom.setOrientation(HORIZONTAL);
        filtersBottom.setGravity(Gravity.CENTER_VERTICAL);
        this.filterPanel.addView(filtersBottom, new LayoutParams(-1, -2));
        this.typeFilter = addFilter(filtersBottom, "Вид", filterChanged);
        this.sizeFilter = addFilter(filtersBottom, "Размер", filterChanged);

        this.noticeView = Ui.italic(activity, "", 10.5f, Ui.INK_SOFT);
        this.noticeView.setVisibility(View.GONE);
        addView(this.noticeView, Ui.margins(activity, -1, -2,
                0.0f, 2.0f, 0.0f, 0.0f));
        this.pickView = Ui.text(activity, "Выберите существо для боевой сцены",
                12.0f, Ui.SELECT_FG);
        this.pickView.setPadding(Ui.dp(activity, 10.0f), Ui.dp(activity, 6.0f),
                Ui.dp(activity, 10.0f), Ui.dp(activity, 6.0f));
        this.pickView.setBackground(Ui.rounded(Ui.ACCENT, Ui.GOLD_DARK,
                Ui.dp(activity, 1.0f), Ui.dp(activity, 6.0f)));
        this.pickView.setVisibility(View.GONE);
        addView(this.pickView, Ui.margins(activity, -1, -2,
                0.0f, 2.0f, 0.0f, 2.0f));

        LinearLayout meta = new LinearLayout(activity);
        meta.setOrientation(HORIZONTAL);
        meta.setGravity(Gravity.CENTER_VERTICAL);
        this.filterPanel.addView(meta, Ui.margins(activity, -1, -2,
                0.0f, 6.0f, 0.0f, 0.0f));
        View spacer = new View(activity);
        meta.addView(spacer, new LayoutParams(0, 1, 1.0f));
        TextView reset = Ui.button(activity, "Сбросить", false, true,
                "close");
        reset.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View view) {
                resetFilters();
            }
        });
        meta.addView(reset, new LayoutParams(-2, -2));
        TextView refresh = Ui.button(activity, "Обновить", false, true,
                "refresh");
        refresh.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View view) {
                load(true);
            }
        });
        meta.addView(refresh, Ui.margins(activity, -2, -2,
                6.0f, 0.0f, 0.0f, 0.0f));

        FrameLayout listHost = new FrameLayout(activity);
        addView(listHost, new LinearLayout.LayoutParams(-1, 0, 1.0f));
        this.listView = new ListView(activity);
        this.listView.setBackgroundColor(Color.TRANSPARENT);
        this.listView.setCacheColorHint(Color.TRANSPARENT);
        this.listView.setDivider(new ColorDrawable(Ui.PAGE_DEEP));
        this.listView.setDividerHeight(Ui.dp(activity, 1.0f));
        this.listView.setSelector(new ColorDrawable(Ui.PAGE_ALT));
        listHost.addView(this.listView, new FrameLayout.LayoutParams(-1, -1));
        LinearLayout emptyBox = new LinearLayout(activity);
        emptyBox.setOrientation(LinearLayout.VERTICAL);
        emptyBox.setGravity(Gravity.CENTER);
        android.widget.ImageView emptyIcon = Ui.imageIcon(activity, "paw",
                32.0f, Ui.GOLD_DARK);
        emptyBox.addView(emptyIcon, new LinearLayout.LayoutParams(-1,
                Ui.dp(activity, 42.0f)));
        this.emptyView = Ui.italic(activity, "Загрузка бестиария…",
                14.0f, Ui.INK_SOFT);
        this.emptyView.setGravity(Gravity.CENTER);
        emptyBox.addView(this.emptyView, Ui.margins(activity, -1, -2,
                14.0f, 4.0f, 14.0f, 8.0f));
        listHost.addView(emptyBox, new FrameLayout.LayoutParams(-1, -1));
        this.listView.setEmptyView(emptyBox);

        this.adapter = new CreatureAdapter();
        this.listView.setAdapter(this.adapter);
        this.listView.setOnItemClickListener(new AdapterView.OnItemClickListener() {
            @Override
            public void onItemClick(AdapterView<?> parent, View view,
                                    int position, long id) {
                if (position < 0 || position >= filtered.size()) {
                    return;
                }
                activateCreature(filtered.get(position));
            }
        });

        this.statusView = Ui.italic(activity, "Проверка связи…",
                10.5f, Ui.INK_SOFT);
        this.statusView.setGravity(Gravity.CENTER);
        addView(this.statusView, Ui.margins(activity, -1, -2,
                0.0f, 4.0f, 0.0f, 0.0f));
    }

    private FilterButton addFilter(LinearLayout parent, String label,
                                   Runnable onChange) {
        LinearLayout column = new LinearLayout(activity);
        column.setOrientation(VERTICAL);
        LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(0, -2, 1.0f);
        params.setMargins(0, 0, Ui.dp(activity, 5.0f), 0);
        column.setLayoutParams(params);
        parent.addView(column);

        TextView caption = Ui.eyebrow(activity, label, Ui.INK_SOFT);
        caption.setGravity(Gravity.CENTER);
        column.addView(caption, new LayoutParams(-1, -2));
        FilterButton button = new FilterButton(label, onChange);
        column.addView(button, Ui.margins(activity, -1, Ui.dp(activity, 42.0f),
                0.0f, 2.0f, 0.0f, 0.0f));
        return button;
    }

    /** Вызывается при открытии вкладки; данные загружаются лениво. */
    public void onShown() {
        if (!loaded && !loading) {
            load(false);
        }
    }

    private void load(final boolean force) {
        if (loading) {
            return;
        }
        loading = true;
        setStatus(LOADING_TEXT, false);
        if (snapshot == null) {
            emptyView.setText("Загрузка бестиария…");
        }
        executor.execute(new Runnable() {
            @Override
            public void run() {
                BestiaryApi.Snapshot result;
                boolean online;
                try {
                    result = BestiaryApi.get(force);
                    online = true;
                } catch (Exception e) {
                    result = BestiaryApi.cached();
                    online = false;
                }
                final BestiaryApi.Snapshot loadedResult = result;
                final boolean isOnline = online;
                main.post(new Runnable() {
                    @Override
                    public void run() {
                        applyLoaded(loadedResult, isOnline);
                    }
                });
            }
        });
    }

    private void applyLoaded(BestiaryApi.Snapshot result, boolean online) {
        loading = false;
        if (result == null) {
            setStatus(BestiaryApi.CONNECTION_ERROR_TEXT, true);
            if (filtered.isEmpty()) {
                emptyView.setText("Не удалось загрузить бестиарий.\n"
                        + "Проверьте соединение и нажмите «Обновить».");
            }
            return;
        }
        snapshot = result;
        loaded = true;
        updateFilterOptions(result);
        applyFilters();
        setStatus(online ? ONLINE_TEXT : BestiaryApi.CONNECTION_ERROR_TEXT, !online);
        processPending();
    }

    private void updateFilterOptions(BestiaryApi.Snapshot data) {
        List<String> values = new ArrayList<>();
        List<String> labels = new ArrayList<>();
        for (String letter : data.letters) {
            values.add(letter);
            labels.add(letter.toUpperCase(Locale.ROOT));
        }
        letterFilter.setOptions(values, labels);

        values = new ArrayList<>();
        labels = new ArrayList<>();
        for (String cr : data.crValues) {
            values.add(cr);
            labels.add("CR " + cr);
        }
        crFilter.setOptions(values, labels);

        values = new ArrayList<>();
        labels = new ArrayList<>();
        for (String type : data.typeOrder) {
            values.add(type);
            labels.add(type);
        }
        typeFilter.setOptions(values, labels);

        values = new ArrayList<>();
        labels = new ArrayList<>();
        for (String size : data.sizeOrder) {
            values.add(size);
            labels.add(size);
        }
        sizeFilter.setOptions(values, labels);
    }

    private void activateCreature(BestiaryApi.Creature item) {
        if (item == null) {
            return;
        }
        if (pickListener != null) {
            PickListener listener = pickListener;
            cancelPick();
            listener.onPicked(item.link, item.name);
        } else {
            openCreature(item.name, item.link);
        }
    }

    private void applyFilters() {
        if (snapshot == null) {
            return;
        }
        Set<String> letters = letterFilter.selected;
        Set<String> crValues = crFilter.selected;
        Set<String> types = typeFilter.selected;
        Set<String> sizes = sizeFilter.selected;
        filtered.clear();
        for (BestiaryApi.Creature creature : snapshot.creatures) {
            if (!letters.isEmpty() && !letters.contains(creature.letter)) {
                continue;
            }
            if (!crValues.isEmpty() && !crValues.contains(creature.cr)) {
                continue;
            }
            if (!types.isEmpty() && !containsAny(creature.types, types)) {
                continue;
            }
            if (!sizes.isEmpty() && !containsAny(creature.sizes, sizes)) {
                continue;
            }
            if (!SearchUtils.matchesName(creature.name, searchQuery)) {
                continue;
            }
            if (!allowed(creature)) {
                continue;
            }
            filtered.add(creature);
        }
        final String normalizedQuery = BestiaryApi.normalizeName(searchQuery);
        Collections.sort(filtered, new Comparator<BestiaryApi.Creature>() {
            @Override
            public int compare(BestiaryApi.Creature first,
                               BestiaryApi.Creature second) {
                int rankFirst = searchRank(first.name, normalizedQuery);
                int rankSecond = searchRank(second.name, normalizedQuery);
                if (rankFirst != rankSecond) {
                    return rankFirst - rankSecond;
                }
                int byName = BestiaryApi.normalizeName(first.name)
                        .compareTo(BestiaryApi.normalizeName(second.name));
                if (byName != 0) {
                    return byName;
                }
                return first.name.compareToIgnoreCase(second.name);
            }
        });
        adapter.notifyDataSetChanged();
        listView.setSelection(0);
        if (filtered.size() == snapshot.creatures.size()) {
            countView.setText("Существ: " + filtered.size());
        } else {
            countView.setText("Найдено: " + filtered.size()
                    + " из " + snapshot.creatures.size());
        }
        if (filtered.isEmpty()) {
            emptyView.setText("Ничего не найдено");
        }
    }

    private static int searchRank(String name, String query) {
        if (query == null || query.isEmpty()) {
            return 0;
        }
        String normalized = BestiaryApi.normalizeName(name);
        if (normalized.equals(query)) {
            return 0;
        }
        if (normalized.startsWith(query)) {
            return 1;
        }
        if (normalized.contains(query)) {
            return 2;
        }
        return 3;
    }

    private boolean allowed(BestiaryApi.Creature creature) {
        if (allowedLinks == null) {
            return true;
        }
        if (allowedLinks.contains(creature.link)) {
            return true;
        }
        return allowedNames.contains(BestiaryApi.normalizeName(creature.name));
    }

    private static boolean containsAny(List<String> values, Set<String> selected) {
        for (String value : values) {
            if (selected.contains(value)) {
                return true;
            }
        }
        return false;
    }

    private void resetFilters() {
        if (snapshot == null) {
            return;
        }
        letterFilter.clear(false);
        crFilter.clear(false);
        typeFilter.clear(false);
        sizeFilter.clear(false);
        allowedLinks = null;
        allowedNames = new HashSet<>();
        noticeView.setText("");
        noticeView.setVisibility(View.GONE);
        searchQuery = "";
        searchInput.setText("");
        applyFilters();
    }

    // ---------- Переходы по ссылкам dnd.su ----------

    public void openExternalLink(String href) {
        String value = href == null ? "" : href.trim();
        if (value.isEmpty()) {
            return;
        }
        pendingLink = value;
        pendingCreature = "";
        if (snapshot == null) {
            if (!loading) {
                load(false);
            }
        } else {
            processPending();
        }
    }

    public void openExternalCreature(String path) {
        String value = path == null ? "" : path.trim();
        if (value.isEmpty()) {
            return;
        }
        pendingCreature = value;
        pendingLink = "";
        if (snapshot == null) {
            if (!loading) {
                load(false);
            }
        } else {
            processPending();
        }
    }

    private void processPending() {
        String link = pendingLink;
        String creature = pendingCreature;
        pendingLink = "";
        pendingCreature = "";
        if (!creature.isEmpty()) {
            openCreature("Существо", creature);
            return;
        }
        if (link.isEmpty() || snapshot == null) {
            return;
        }
        BestiaryLinks.Target target = BestiaryLinks.parse(link, snapshot);
        if (!target.creature.isEmpty() && target.filters.isEmpty()
                && !target.hasExtra()) {
            openCreature("Существо", target.creature);
            return;
        }
        letterFilter.setSelected(target.filters.get("letter"));
        crFilter.setSelected(target.filters.get("cr"));
        typeFilter.setSelected(target.filters.get("type"));
        sizeFilter.setSelected(target.filters.get("size"));
        allowedLinks = null;
        allowedNames = new HashSet<>();
        noticeView.setText("");
        noticeView.setVisibility(View.GONE);
        searchQuery = "";
        searchInput.setText("");
        applyFilters();
        if (!target.creature.isEmpty()) {
            openCreature("Существо", target.creature);
        }
        if (target.hasExtra()) {
            String extra = BestiaryLinks.describeUnsupported(target.unsupported);
            noticeView.setText("Дополнительные условия сайта: " + extra
                    + ". Применяем их через исходную страницу dnd.su…");
            noticeView.setVisibility(View.VISIBLE);
            resolveExtra(link);
        }
    }

    private void resolveExtra(final String href) {
        executor.execute(new Runnable() {
            @Override
            public void run() {
                BestiaryApi.FilteredLinks result = null;
                try {
                    result = BestiaryApi.fetchFilteredLinks(
                            BestiaryLinks.filteredPageUrl(href));
                } catch (Exception e) {
                    result = null;
                }
                final BestiaryApi.FilteredLinks loaded = result;
                main.post(new Runnable() {
                    @Override
                    public void run() {
                        if (loaded != null) {
                            allowedLinks = new HashSet<>(loaded.links);
                            allowedNames = new HashSet<>(loaded.names);
                            noticeView.setText("Учтены дополнительные условия сайта. "
                                    + "Показаны существа, подходящие под ссылку.");
                        } else {
                            allowedLinks = null;
                            allowedNames = new HashSet<>();
                            noticeView.setText("Не удалось применить дополнительные "
                                    + "условия сайта; показаны результаты только "
                                    + "по нашим фильтрам.");
                        }
                        noticeView.setVisibility(View.VISIBLE);
                        applyFilters();
                    }
                });
            }
        });
    }

    private void setStatus(String text, boolean error) {
        String value = text == null ? "" : text;
        if (value.startsWith("● ")) {
            value = value.substring(2);
        }
        statusView.setText(value);
        statusView.setTextColor(error ? Ui.DANGER : Ui.INK_SOFT);
        Ui.setIcon(statusView, "dot", 10.0f,
                error ? Ui.DANGER : Ui.MOSS);
    }

    private void openCreature(String title, String path) {
        String key = path == null ? "" : path.trim();
        if (key.isEmpty()) {
            return;
        }
        if (sheet != null && sheet.isShowing()) {
            sheet.setTitle(title == null || title.isEmpty() ? "Существо" : title);
            sheet.setBody("Загрузка характеристик…");
            sheetPath = key;
            fetchDetails(key, sheet);
            return;
        }
        final SpellSheet dialog = new SpellSheet(
                activity,
                title == null || title.isEmpty() ? "Существо" : title,
                DescriptionBlock.plainBlocks("Загрузка характеристик…"));
        sheet = dialog;
        sheetPath = key;
        dialog.setOnCreature(new SpellSheet.CreatureListener() {
            @Override
            public void onCreature(String path) {
                openCreature("Существо", path);
            }
        });
        dialog.setOnSpell(new SpellSheet.SpellListener() {
            @Override
            public void onSpell(String path, String name) {
                openSpellFromDescription(path, name);
            }
        });
        dialog.setOnBestiary(new SpellSheet.BestiaryListener() {
            @Override
            public void onBestiary(String href) {
                dialog.dismiss();
                openExternalLink(href);
            }
        });
        dialog.addButton("Открыть в бестиарии", false, false, new Runnable() {
            @Override
            public void run() {
                dialog.dismiss();
                focusCreature(key, title);
            }
        });
        dialog.addButton("Добавить в боевую сцену", false, false, new Runnable() {
            @Override
            public void run() {
                String cardName = dialog.getTitleText();
                dialog.dismiss();
                if (sceneAdder != null) {
                    sceneAdder.add(key, cardName);
                }
            }
        });
        dialog.setOnDismiss(new Runnable() {
            @Override
            public void run() {
                if (sheet == dialog) {
                    sheet = null;
                    sheetPath = "";
                }
            }
        });
        dialog.show();
        fetchDetails(key, dialog);
    }

    /**
     * Открывает шторку заклинания поверх карточки существа. После закрытия
     * шторки карточка существа, выбранное существо и позиция списка остаются
     * нетронутыми: вложенная шторка не заменяет и не сбрасывает Бестиарий.
     */
    private void openSpellFromDescription(String path, final String name) {
        final String key = DescriptionBlock.spellPath(path);
        if (key.isEmpty()) {
            return;
        }
        final String title = name == null || name.trim().isEmpty()
                ? "Заклинание" : name.trim();
        final SpellSheet dialog = new SpellSheet(activity, title,
                DescriptionBlock.plainBlocks("Загрузка описания…"));
        nestedSpellSheet = dialog;
        dialog.setOnCreature(new SpellSheet.CreatureListener() {
            @Override
            public void onCreature(String creature) {
                dialog.dismiss();
                openCreature("Существо", creature);
            }
        });
        dialog.setOnSpell(new SpellSheet.SpellListener() {
            @Override
            public void onSpell(String spellPath, String spellName) {
                dialog.dismiss();
                openSpellFromDescription(spellPath, spellName);
            }
        });
        dialog.setOnDismiss(new Runnable() {
            @Override
            public void run() {
                if (nestedSpellSheet == dialog) {
                    nestedSpellSheet = null;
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
        executor.execute(new Runnable() {
            @Override
            public void run() {
                List<DescriptionBlock> loaded = null;
                try {
                    loaded = DndApi.fetchDescription(key);
                } catch (Exception e) {
                    loaded = null;
                }
                final List<DescriptionBlock> blocks = loaded;
                main.post(new Runnable() {
                    @Override
                    public void run() {
                        if (nestedSpellSheet != dialog) {
                            return;
                        }
                        if (blocks == null || blocks.isEmpty()) {
                            dialog.setBody(DndApi.CONNECTION_ERROR_TEXT);
                            return;
                        }
                        dialog.setBlocks(blocks);
                    }
                });
            }
        });
    }

    private void focusCreature(String path, String title) {
        String wanted = BestiaryApi.normalizeName(
                title == null ? "" : title.split("\\[", 2)[0]);
        for (int i = 0; i < filtered.size(); i++) {
            BestiaryApi.Creature creature = filtered.get(i);
            if (creature.link.equals(path)
                    || (!wanted.isEmpty()
                        && BestiaryApi.normalizeName(creature.name).equals(wanted))) {
                listView.setSelection(i);
                return;
            }
        }
    }

    private void fetchDetails(final String key, final SpellSheet dialog) {
        if (!sheetLoading.add(key)) {
            return;
        }
        executor.execute(new Runnable() {
            @Override
            public void run() {
                DndApi.Creature loaded = null;
                try {
                    loaded = BestiaryApi.fetchDetails(key);
                } catch (Exception e) {
                    loaded = null;
                }
                final DndApi.Creature result = loaded;
                main.post(new Runnable() {
                    @Override
                    public void run() {
                        sheetLoading.remove(key);
                        if (sheet != dialog || !key.equals(sheetPath)) {
                            return;
                        }
                        if (result == null) {
                            dialog.setBody(BestiaryApi.CONNECTION_ERROR_TEXT);
                            setStatus(BestiaryApi.CONNECTION_ERROR_TEXT, true);
                            return;
                        }
                        setStatus(ONLINE_TEXT, false);
                        dialog.setTitle(result.name);
                        dialog.setBlocks(result.blocks);
                    }
                });
            }
        });
    }

    /** Закрывает верхнюю открытую шторку: заклинание, затем карточку существа. */
    public boolean dismissOverlay() {
        if (nestedSpellSheet != null && nestedSpellSheet.isShowing()) {
            nestedSpellSheet.dismiss();
            return true;
        }
        if (sheet != null && sheet.isShowing()) {
            sheet.dismiss();
            return true;
        }
        return false;
    }


    private final class FilterButton extends TextView {
        private final String title;
        private final Runnable onChange;
        private final Set<String> selected = new HashSet<>();
        private List<String> values = new ArrayList<>();
        private List<String> labels = new ArrayList<>();

        FilterButton(String title, Runnable onChange) {
            super(activity);
            this.title = title;
            this.onChange = onChange;
            setText(ALL_TEXT);
            setTextSize(12.0f);
            setTypeface(Ui.serif());
            setTextColor(Ui.INK);
            setGravity(Gravity.CENTER);
            setSingleLine(true);
            setEllipsize(TextUtils.TruncateAt.END);
            setPadding(Ui.dp(activity, 4.0f), 0, Ui.dp(activity, 4.0f), 0);
            setBackground(Ui.stateBg(activity, Ui.PAGE_LIGHT, Ui.PAGE_DEEP,
                    Ui.GOLD_DARK, 5.0f));
            setCompoundDrawablesRelativeWithIntrinsicBounds(null, null,
                    Ui.icon(activity, "down", 12.0f, Ui.INK_SOFT), null);
            setCompoundDrawablePadding(Ui.dp(activity, 3.0f));
            setClickable(true);
            setFocusable(true);
            setEnabled(false);
            setOnClickListener(new OnClickListener() {
                @Override
                public void onClick(View view) {
                    showDialog();
                }
            });
        }

        void setOptions(List<String> newValues, List<String> newLabels) {
            values = new ArrayList<>(newValues);
            labels = new ArrayList<>(newLabels);
            selected.retainAll(values);
            setEnabled(!values.isEmpty());
            updateText();
        }

        void setSelected(List<String> values) {
            selected.clear();
            if (values != null) {
                for (String value : values) {
                    if (this.values.contains(value)) {
                        selected.add(value);
                    }
                }
            }
            updateText();
        }

        void clear(boolean notify) {
            selected.clear();
            updateText();
            if (notify) {
                onChange.run();
            }
        }

        private void updateText() {
            if (selected.isEmpty()) {
                setText(ALL_TEXT);
            } else if (selected.size() == 1) {
                String value = selected.iterator().next();
                String label = display(value);
                setText(label.length() > 12 ? label.substring(0, 11) + "…" : label);
            } else {
                setText("Выбрано: " + selected.size());
            }
        }

        private String display(String value) {
            int index = values.indexOf(value);
            return index >= 0 ? labels.get(index) : value;
        }

        private void showDialog() {
            if (values.isEmpty()) {
                return;
            }
            final boolean[] checked = new boolean[values.size()];
            for (int i = 0; i < values.size(); i++) {
                checked[i] = selected.contains(values.get(i));
            }
            final List<CheckBox> boxes = new ArrayList<>();
            final boolean[] updating = new boolean[]{false};
            FrameLayout content = new FrameLayout(activity);
            int height = Math.min(Ui.dp(activity, 320.0f),
                    Math.max(Ui.dp(activity, 80.0f),
                            values.size() * Ui.dp(activity, 44.0f)));
            content.setLayoutParams(new LinearLayout.LayoutParams(-1, height));
            ScrollView scroll = new ScrollView(activity);
            scroll.setFillViewport(false);
            LinearLayout list = new LinearLayout(activity);
            list.setOrientation(LinearLayout.VERTICAL);
            scroll.addView(list, new FrameLayout.LayoutParams(-1, -2));
            content.addView(scroll, new FrameLayout.LayoutParams(-1, -1));
            for (int i = 0; i < values.size(); i++) {
                final String value = values.get(i);
                CheckBox box = new CheckBox(activity);
                box.setText(labels.get(i));
                box.setTextSize(14.0f);
                box.setTypeface(Ui.serif());
                box.setTextColor(Ui.INK);
                box.setButtonTintList(new ColorStateList(
                        new int[][]{new int[]{android.R.attr.state_checked},
                                new int[0]},
                        new int[]{Ui.ACCENT, Ui.GOLD_DARK}));
                box.setChecked(checked[i]);
                box.setPadding(Ui.dp(activity, 4.0f), 0,
                        Ui.dp(activity, 4.0f), 0);
                box.setOnCheckedChangeListener(
                        new android.widget.CompoundButton.OnCheckedChangeListener() {
                            @Override
                            public void onCheckedChanged(
                                    android.widget.CompoundButton button,
                                    boolean isChecked) {
                                if (updating[0]) {
                                    return;
                                }
                                if (isChecked) {
                                    selected.add(value);
                                } else {
                                    selected.remove(value);
                                }
                                updateText();
                                onChange.run();
                            }
                        });
                boxes.add(box);
                list.addView(box, new LinearLayout.LayoutParams(-1,
                        Ui.dp(activity, 44.0f)));
            }

            final android.app.Dialog[] holder = new android.app.Dialog[1];
            LinearLayout footer = new LinearLayout(activity);
            footer.setOrientation(LinearLayout.HORIZONTAL);
            footer.setGravity(Gravity.END);
            TextView clear = Ui.button(activity, "Сбросить", false, true,
                    "close");
            clear.setOnClickListener(new OnClickListener() {
                @Override
                public void onClick(View view) {
                    updating[0] = true;
                    for (CheckBox box : boxes) {
                        box.setChecked(false);
                    }
                    updating[0] = false;
                    selected.clear();
                    updateText();
                    onChange.run();
                }
            });
            footer.addView(clear);
            TextView done = Ui.button(activity, "Готово", true, true, "check");
            done.setOnClickListener(new OnClickListener() {
                @Override
                public void onClick(View view) {
                    if (holder[0] != null) {
                        holder[0].dismiss();
                    }
                }
            });
            footer.addView(done, Ui.margins(activity, -2, -2,
                    8.0f, 0.0f, 0.0f, 0.0f));
            holder[0] = BookDialog.custom(activity, title, content, null,
                    footer);
        }
    }

    private final class CreatureAdapter extends BaseAdapter {
        @Override
        public int getCount() {
            return filtered.size();
        }

        @Override
        public Object getItem(int position) {
            return filtered.get(position);
        }

        @Override
        public long getItemId(int position) {
            return position;
        }

        @Override
        public View getView(int position, View convertView, ViewGroup parent) {
            LinearLayout row;
            if (convertView == null) {
                row = new LinearLayout(activity);
                row.setOrientation(HORIZONTAL);
                row.setGravity(Gravity.CENTER_VERTICAL);
                row.setClickable(true);
                row.setFocusable(true);
                row.setPadding(Ui.dp(activity, 12.0f), Ui.dp(activity, 9.0f),
                        Ui.dp(activity, 10.0f), Ui.dp(activity, 9.0f));
                TextView icon = Ui.text(activity, "", 1.0f, Color.TRANSPARENT);
                Ui.setIcon(icon, "paw", 18.0f, Ui.GOLD_DARK);
                icon.setGravity(Gravity.CENTER);
                row.addView(icon, new LayoutParams(Ui.dp(activity, 26.0f), -2));
                LinearLayout text = new LinearLayout(activity);
                text.setOrientation(VERTICAL);
                TextView name = Ui.bold(activity, "", 15.5f, Ui.INK);
                name.setSingleLine(true);
                name.setEllipsize(TextUtils.TruncateAt.END);
                TextView meta = Ui.text(activity, "", 11.5f, Ui.INK_SOFT);
                meta.setSingleLine(true);
                meta.setEllipsize(TextUtils.TruncateAt.END);
                text.addView(name, new LayoutParams(-1, -2));
                text.addView(meta, Ui.margins(activity, -1, -2, 0.0f, 2.0f, 0.0f, 0.0f));
                row.addView(text, new LayoutParams(0, -2, 1.0f));
                TextView plus = Ui.iconButton(activity,
                        "Добавить в боевую сцену", "plus", Ui.ACCENT,
                        18.0f, 38.0f);
                plus.setContentDescription("Добавить в боевую сцену");
                row.addView(plus, new LayoutParams(Ui.dp(activity, 42.0f),
                        Ui.dp(activity, 40.0f)));
                row.setTag(new CreatureHolder(name, meta, plus));
            } else {
                row = (LinearLayout) convertView;
            }
            BestiaryApi.Creature creature = filtered.get(position);
            CreatureHolder holder = (CreatureHolder) row.getTag();
            row.setBackgroundColor(position % 2 == 0
                    ? Ui.PAGE_LIGHT : Ui.PAGE_ALT);
            holder.name.setText(creature.name);
            StringBuilder meta = new StringBuilder("CR ").append(creature.cr);
            if (!creature.sizeText.isEmpty()) {
                meta.append(" · ").append(creature.sizeText);
            }
            holder.meta.setText(meta.toString());
            boolean showPlus = pickListener == null && sceneAdder != null;
            holder.plus.setVisibility(showPlus ? View.VISIBLE : View.GONE);
            holder.plus.setOnClickListener(new OnClickListener() {
                @Override
                public void onClick(View view) {
                    if (sceneAdder != null) {
                        sceneAdder.add(creature.link, creature.name);
                    }
                }
            });
            final BestiaryApi.Creature item = creature;
            row.setOnClickListener(new OnClickListener() {
                @Override
                public void onClick(View view) {
                    activateCreature(item);
                }
            });
            return row;
        }
    }

    private static final class CreatureHolder {
        final TextView name;
        final TextView meta;
        final TextView plus;

        CreatureHolder(TextView name, TextView meta, TextView plus) {
            this.name = name;
            this.meta = meta;
            this.plus = plus;
        }
    }
}
