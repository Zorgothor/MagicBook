package com.magicbook.app.screens;

import com.magicbook.app.DescriptionBlock;
import com.magicbook.app.MainActivity;
import com.magicbook.app.SearchUtils;

import com.magicbook.app.ui.FilterButton;
import com.magicbook.app.ui.Ui;
import com.magicbook.app.ui.Motion;
import com.magicbook.app.ui.SpellSheet;
import com.magicbook.app.api.MagicItemsApi;
import com.magicbook.app.data.Store;

import android.app.Activity;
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
import android.widget.EditText;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.ListView;
import android.widget.TextView;
import android.widget.Toast;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;
import java.util.concurrent.ExecutorService;

/** Экран раздела «Магические предметы». */
public final class MagicItemsScreen extends LinearLayout {
    private static final String ONLINE_TEXT = "● Онлайн";
    private static final String LOADING_TEXT =
            "Загрузка магических предметов с dnd.su…";

    private final Activity activity;
    private final ExecutorService executor;
    private final android.os.Handler main;
    private final List<MagicItemsApi.Item> filtered = new ArrayList<>();
    private final Set<String> sheetLoading = new HashSet<>();
    private final ItemAdapter adapter;
    private final ListView listView;
    private final TextView emptyView;
    private final TextView statusView;
    private final TextView countView;
    private final FilterButton typeFilter;
    private final FilterButton rarityFilter;
    private final FilterButton attunementFilter;
    private final LinearLayout filterPanel;
    private final EditText searchInput;
    private String searchQuery = "";
    private MagicItemsApi.Snapshot snapshot;
    private boolean loading;
    private boolean loaded;
    private SpellSheet sheet;
    private MagicItemsApi.Item sheetItem;
    private String sheetPath = "";
    private LinearLayout assignBar;
    private TextView assignLabel;
    private String assignCharacter = "";
    private Runnable assignReturn;
    private boolean assigning;
    private String chargeCharacter = "";
    private String chargeInstanceId = "";
    private TextView sheetChargeButton;
    private boolean sheetChargesEnabled;

    public MagicItemsScreen(Activity activity, ExecutorService executor,
                            Handler main) {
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
        headText.addView(Ui.eyebrow(activity,
                "Магические предметы — D&D 5E", Ui.INK_SOFT));
        headText.addView(Ui.title(activity, "Магические предметы", 20.0f,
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

        this.assignBar = new LinearLayout(activity);
        this.assignBar.setOrientation(VERTICAL);
        this.assignBar.setBackground(Ui.rounded(Ui.ACCENT, Ui.GOLD_DARK,
                Ui.dp(activity, 1.0f), Ui.dp(activity, 6.0f)));
        this.assignBar.setPadding(Ui.dp(activity, 10.0f), Ui.dp(activity, 6.0f),
                Ui.dp(activity, 10.0f), Ui.dp(activity, 6.0f));
        this.assignLabel = Ui.text(activity, "", 12.5f, Ui.SELECT_FG);
        this.assignBar.addView(this.assignLabel,
                new LayoutParams(-1, -2));
        TextView assignBack = Ui.button(activity, "Вернуться к предметам персонажа",
                false, true, "back");
        assignBack.setOnClickListener(new OnClickListener() {
            @Override
            public void onClick(View view) {
                returnToCharacterItems();
            }
        });
        this.assignBar.addView(assignBack, Ui.margins(activity, -1,
                Ui.dp(activity, 38.0f), 0.0f, 5.0f, 0.0f, 0.0f));
        this.assignBar.setVisibility(View.GONE);
        addView(this.assignBar, Ui.margins(activity, -1, -2,
                0.0f, 4.0f, 0.0f, 2.0f));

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
        this.searchInput.setPadding(Ui.dp(activity, 10.0f),
                Ui.dp(activity, 6.0f), Ui.dp(activity, 10.0f),
                Ui.dp(activity, 6.0f));
        this.searchInput.addTextChangedListener(new TextWatcher() {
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
        this.typeFilter = addFilter(filtersTop, "Тип", filterChanged);
        this.rarityFilter = addFilter(filtersTop, "Редкость",
                filterChanged);
        LinearLayout filtersBottom = new LinearLayout(activity);
        filtersBottom.setOrientation(HORIZONTAL);
        filtersBottom.setGravity(Gravity.CENTER_VERTICAL);
        this.filterPanel.addView(filtersBottom, new LayoutParams(-1, -2));
        this.attunementFilter = addFilter(filtersBottom, "Настройка",
                filterChanged);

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
        android.widget.ImageView emptyIcon = Ui.imageIcon(activity,
                "diamond", 32.0f, Ui.GOLD_DARK);
        emptyBox.addView(emptyIcon, new LinearLayout.LayoutParams(-1,
                Ui.dp(activity, 42.0f)));
        this.emptyView = Ui.italic(activity,
                "Загрузка магических предметов…", 14.0f, Ui.INK_SOFT);
        this.emptyView.setGravity(Gravity.CENTER);
        emptyBox.addView(this.emptyView, Ui.margins(activity, -1, -2,
                14.0f, 4.0f, 14.0f, 8.0f));
        listHost.addView(emptyBox, new FrameLayout.LayoutParams(-1, -1));
        this.listView.setEmptyView(emptyBox);

        this.adapter = new ItemAdapter();
        this.listView.setAdapter(this.adapter);
        this.listView.setOnItemClickListener(
                new AdapterView.OnItemClickListener() {
                    @Override
                    public void onItemClick(AdapterView<?> parent, View view,
                                            int position, long id) {
                        if (position < 0 || position >= filtered.size()) {
                            return;
                        }
                        MagicItemsApi.Item item = filtered.get(position);
                        openItem(item.id);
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
        LinearLayout.LayoutParams params =
                new LinearLayout.LayoutParams(0, -2, 1.0f);
        params.setMargins(0, 0, Ui.dp(activity, 5.0f), 0);
        column.setLayoutParams(params);
        parent.addView(column);
        TextView caption = Ui.eyebrow(activity, label, Ui.INK_SOFT);
        caption.setGravity(Gravity.CENTER);
        column.addView(caption, new LayoutParams(-1, -2));
        FilterButton button = new FilterButton(activity, label, onChange);
        column.addView(button, Ui.margins(activity, -1,
                Ui.dp(activity, 42.0f), 0.0f, 2.0f, 0.0f, 0.0f));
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
            emptyView.setText("Загрузка магических предметов…");
        }
        executor.execute(new Runnable() {
            @Override
            public void run() {
                MagicItemsApi.Snapshot result;
                boolean online;
                try {
                    result = MagicItemsApi.get(force);
                    online = true;
                } catch (Exception e) {
                    result = MagicItemsApi.cached();
                    online = false;
                }
                final MagicItemsApi.Snapshot loadedResult = result;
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

    private void applyLoaded(MagicItemsApi.Snapshot result,
                             boolean online) {
        loading = false;
        if (result == null) {
            setStatus(MagicItemsApi.CONNECTION_ERROR_TEXT, true);
            if (filtered.isEmpty()) {
                emptyView.setText("Не удалось загрузить магические предметы.\n"
                        + "Проверьте соединение и нажмите «Обновить».");
            }
            return;
        }
        snapshot = result;
        loaded = true;
        updateFilterOptions(result);
        applyFilters();
        setStatus(online ? ONLINE_TEXT : MagicItemsApi.CONNECTION_ERROR_TEXT,
                !online);
    }

    private void updateFilterOptions(MagicItemsApi.Snapshot data) {
        typeFilter.setOptions(new ArrayList<>(data.typeOrder),
                new ArrayList<>(data.typeOrder));
        rarityFilter.setOptions(new ArrayList<>(data.rarityOrder),
                new ArrayList<>(data.rarityOrder));
        attunementFilter.setOptions(new ArrayList<>(data.attunementOrder),
                new ArrayList<>(data.attunementOrder));
    }

    private void applyFilters() {
        if (snapshot == null) {
            return;
        }
        Set<String> types = typeFilter.selectedValues();
        Set<String> rarities = rarityFilter.selectedValues();
        Set<String> attunements = attunementFilter.selectedValues();
        filtered.clear();
        for (MagicItemsApi.Item item : snapshot.items) {
            if (!types.isEmpty() && !containsAny(item.types, types)) {
                continue;
            }
            if (!rarities.isEmpty()
                    && !containsAny(item.rarities, rarities)) {
                continue;
            }
            if (!attunements.isEmpty()
                    && !containsAny(item.attunements, attunements)) {
                continue;
            }
            if (!SearchUtils.matchesName(item.name, searchQuery)) {
                continue;
            }
            filtered.add(item);
        }
        Collections.sort(filtered, new Comparator<MagicItemsApi.Item>() {
            @Override
            public int compare(MagicItemsApi.Item first,
                               MagicItemsApi.Item second) {
                int rankFirst = SearchUtils.searchRank(first.name,
                        searchQuery);
                int rankSecond = SearchUtils.searchRank(second.name,
                        searchQuery);
                if (rankFirst != rankSecond) {
                    return rankFirst - rankSecond;
                }
                int byName = SearchUtils.normalizeName(first.name)
                        .compareTo(SearchUtils.normalizeName(second.name));
                if (byName != 0) {
                    return byName;
                }
                return first.name.compareToIgnoreCase(second.name);
            }
        });
        adapter.notifyDataSetChanged();
        listView.setSelection(0);
        if (filtered.size() == snapshot.items.size()) {
            countView.setText("Предметов: " + filtered.size());
        } else {
            countView.setText("Найдено: " + filtered.size()
                    + " из " + snapshot.items.size());
        }
        if (filtered.isEmpty()) {
            emptyView.setText("Ничего не найдено");
        }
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

    private void resetFilters() {
        if (snapshot == null) {
            return;
        }
        typeFilter.clear(false);
        rarityFilter.clear(false);
        attunementFilter.clear(false);
        searchQuery = "";
        searchInput.setText("");
        applyFilters();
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

    private MainActivity host() {
        return activity instanceof MainActivity ? (MainActivity) activity
                : null;
    }

    /** Открывает карточку предмета по устойчивому id или ссылке. */
    public void openItem(String identifier) {
        chargeCharacter = "";
        chargeInstanceId = "";
        openItemById(identifier);
    }

    /** Открывает карточку конкретного экземпляра предмета персонажа. */
    public void openItemForInstance(String characterName, String instanceId,
                                    String identifier) {
        chargeCharacter = characterName == null ? "" : characterName.trim();
        chargeInstanceId = instanceId == null ? "" : instanceId.trim();
        openItemById(identifier);
    }

    private void openItemById(String identifier) {
        MagicItemsApi.Item item = MagicItemsApi.findItem(
                MagicItemsApi.cached(), identifier);
        String key = MagicItemsApi.normalizeItemId(identifier);
        if (key == null || key.isEmpty()) {
            key = DescriptionBlock.itemPath(identifier);
        }
        if ((key == null || key.isEmpty()) && identifier != null) {
            key = identifier.trim();
        }
        if (key == null || key.isEmpty()) {
            return;
        }
        MainActivity controller = host();
        Store.MagicItemInfo stored = controller != null
                ? controller.storedMagicItem(key) : null;
        String title = item != null ? item.name
                : (stored != null && stored.name != null
                        && !stored.name.trim().isEmpty()
                        ? stored.name.trim() : "Магический предмет");
        List<DescriptionBlock> cachedBlocks = null;
        if (stored != null && stored.blocks != null
                && !stored.blocks.isEmpty()) {
            cachedBlocks = new ArrayList<>(stored.blocks);
        }
        openItemSheet(key, title, item, cachedBlocks);
    }

    private void openItemSheet(final String key, String title,
                               final MagicItemsApi.Item item,
                               List<DescriptionBlock> cachedBlocks) {
        if (sheet != null && sheet.isShowing()) {
            sheetItem = item;
            sheet.setTitle(title);
            if (cachedBlocks != null && !cachedBlocks.isEmpty()) {
                sheet.setBlocks(cachedBlocks);
            } else {
                sheet.setBody("Загрузка описания…");
            }
            sheetPath = key;
            configureSheetButtons(sheet);
            fetchDetails(key, sheet);
            return;
        }
        final SpellSheet dialog = new SpellSheet(activity, title,
                cachedBlocks != null && !cachedBlocks.isEmpty()
                        ? cachedBlocks
                        : DescriptionBlock.plainBlocks(
                                "Загрузка описания…"));
        sheet = dialog;
        sheetItem = item;
        sheetPath = key;
        configureSheetButtons(dialog);
        dialog.setOnItem(new SpellSheet.ItemListener() {
            @Override
            public void onItem(String path) {
                openItem(path);
            }
        });
        dialog.setOnCreature(new SpellSheet.CreatureListener() {
            @Override
            public void onCreature(String path) {
                MainActivity controller = host();
                if (controller != null) {
                    controller.openCreature(path);
                }
            }
        });
        dialog.setOnSpell(new SpellSheet.SpellListener() {
            @Override
            public void onSpell(String path, String name) {
                MainActivity controller = host();
                if (controller != null) {
                    controller.openSpellDescription(path, name);
                }
            }
        });
        dialog.setOnBestiary(new SpellSheet.BestiaryListener() {
            @Override
            public void onBestiary(String href) {
                dialog.dismiss();
                MainActivity controller = host();
                if (controller != null) {
                    controller.openBestiaryLink(href);
                }
            }
        });
        dialog.setOnDismiss(new Runnable() {
            @Override
            public void run() {
                if (sheet == dialog) {
                    sheet = null;
                    sheetItem = null;
                    sheetPath = "";
                    sheetChargeButton = null;
                    chargeCharacter = "";
                    chargeInstanceId = "";
                }
            }
        });
        dialog.show();
        fetchDetails(key, dialog);
    }

    private void configureSheetButtons(final SpellSheet dialog) {
        dialog.clearButtons();
        sheetChargeButton = null;
        final String characterName = chargeCharacter;
        final String instanceId = chargeInstanceId;
        if (characterName != null && !characterName.isEmpty()
                && instanceId != null && !instanceId.isEmpty()) {
            MainActivity controller = host();
            Store.CharacterItem instance = controller != null
                    ? controller.getCharacterItem(characterName, instanceId)
                    : null;
            sheetChargesEnabled = instance != null
                    && instance.chargesEnabled;
            sheetChargeButton = dialog.addButton(
                    sheetChargesEnabled ? "Удалить заряды"
                            : "Добавить заряды",
                    false, false, new Runnable() {
                        @Override
                        public void run() {
                            toggleSheetCharges(characterName, instanceId);
                        }
                    });
            updateChargeButtonStyle(sheetChargeButton, sheetChargesEnabled);
        }
        dialog.addButton("Выдать персонажу", false, false, new Runnable() {
            @Override
            public void run() {
                if (sheetItem != null) {
                    assignItem(sheetItem);
                }
            }
        });
    }

    private void toggleSheetCharges(String characterName,
                                    String instanceId) {
        MainActivity controller = host();
        if (controller == null) {
            return;
        }
        Store.CharacterItem updated =
                controller.setCharacterItemChargesEnabled(
                        characterName, instanceId, !sheetChargesEnabled);
        if (updated == null) {
            return;
        }
        sheetChargesEnabled = updated.chargesEnabled;
        updateChargeButtonStyle(sheetChargeButton, sheetChargesEnabled);
    }

    private static void updateChargeButtonStyle(TextView button,
                                                boolean enabled) {
        if (button == null) {
            return;
        }
        button.setText(enabled ? "Удалить заряды" : "Добавить заряды");
        button.setTextColor(enabled ? Ui.DANGER : Ui.INK);
        button.setContentDescription(enabled
                ? "Удалить заряды" : "Добавить заряды");
    }

    public void refreshChargesState() {
        refreshSheetChargeButton();
    }

    private void refreshSheetChargeButton() {
        if (sheetChargeButton == null || chargeCharacter.isEmpty()
                || chargeInstanceId.isEmpty()) {
            return;
        }
        MainActivity controller = host();
        Store.CharacterItem instance = controller != null
                ? controller.getCharacterItem(
                        chargeCharacter, chargeInstanceId)
                : null;
        if (instance == null) {
            return;
        }
        sheetChargesEnabled = instance.chargesEnabled;
        updateChargeButtonStyle(sheetChargeButton, sheetChargesEnabled);
    }

    // ---------- Выдача предмета персонажу ----------

    public void startAssign(final String characterName,
                            final Runnable returnHandler) {
        String name = characterName == null ? "" : characterName.trim();
        this.assignCharacter = name;
        this.assignReturn = returnHandler;
        if (!name.isEmpty()) {
            this.assignLabel.setText(
                    "Выбор предмета для персонажа «" + name + "»");
            this.assignBar.setVisibility(View.VISIBLE);
        }
    }

    public void cancelAssign() {
        this.assignCharacter = "";
        this.assignReturn = null;
        if (this.assignBar != null) {
            this.assignBar.setVisibility(View.GONE);
        }
    }

    private void returnToCharacterItems() {
        if (this.assignReturn != null) {
            this.assignReturn.run();
            return;
        }
        MainActivity controller = host();
        if (controller != null && !this.assignCharacter.isEmpty()) {
            controller.openCharacterItems(this.assignCharacter);
        }
    }

    private String resolveRecipient() {
        if (this.assignCharacter != null
                && !this.assignCharacter.trim().isEmpty()) {
            return this.assignCharacter.trim();
        }
        MainActivity controller = host();
        if (controller != null && controller.getCurrentCharacter() != null) {
            return controller.getCurrentCharacter().trim();
        }
        return "";
    }

    private void assignItem(final MagicItemsApi.Item item) {
        if (item == null || this.assigning) {
            return;
        }
        final String recipient = resolveRecipient();
        if (recipient.isEmpty()) {
            Toast.makeText(activity,
                    "Сначала откройте лист персонажа в «Книге заклинаний»",
                    Toast.LENGTH_SHORT).show();
            return;
        }
        MainActivity controller = host();
        if (controller == null) {
            return;
        }
        this.assigning = true;
        try {
            Store.CharacterItem instance =
                    controller.assignMagicItem(recipient, item);
            if (instance == null) {
                Toast.makeText(activity,
                        "Не удалось выдать магический предмет",
                        Toast.LENGTH_SHORT).show();
                return;
            }
            Toast.makeText(activity,
                    "Предмет «" + item.name + "» выдан персонажу «"
                            + recipient + "»",
                    Toast.LENGTH_SHORT).show();
        } finally {
            this.assigning = false;
        }
    }

    private void fetchDetails(final String key, final SpellSheet dialog) {
        if (!sheetLoading.add(key)) {
            return;
        }
        executor.execute(new Runnable() {
            @Override
            public void run() {
                MagicItemsApi.Details loaded = null;
                try {
                    loaded = MagicItemsApi.getDetails(key);
                } catch (Exception e) {
                    loaded = null;
                }
                final MagicItemsApi.Details result = loaded;
                main.post(new Runnable() {
                    @Override
                    public void run() {
                        sheetLoading.remove(key);
                        if (sheet != dialog || !key.equals(sheetPath)) {
                            return;
                        }
                        MainActivity controller = host();
                        if (result == null) {
                            Store.MagicItemInfo cached = controller != null
                                    ? controller.storedMagicItem(key) : null;
                            if (cached != null && !cached.blocks.isEmpty()) {
                                if (cached.name != null
                                        && !cached.name.trim().isEmpty()) {
                                    dialog.setTitle(cached.name);
                                }
                                dialog.setBlocks(cached.blocks);
                            } else {
                                dialog.setBody(
                                        MagicItemsApi.CONNECTION_ERROR_TEXT);
                            }
                            setStatus(MagicItemsApi.CONNECTION_ERROR_TEXT,
                                    true);
                            return;
                        }
                        setStatus(ONLINE_TEXT, false);
                        if (controller != null && result.blocks != null
                                && !result.blocks.isEmpty()) {
                            controller.cacheMagicItemDetails(
                                    result.id.isEmpty() ? key : result.id,
                                    result.name, result.link, result.blocks);
                            refreshSheetChargeButton();
                        }
                        dialog.setTitle(result.name);
                        dialog.setBlocks(result.blocks);
                    }
                });
            }
        });
    }

    /** Закрывает карточку предмета, если она открыта. */
    public boolean dismissOverlay() {
        if (sheet != null && sheet.isShowing()) {
            sheet.dismiss();
            return true;
        }
        return false;
    }

    private final class ItemAdapter extends BaseAdapter {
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
                TextView icon = Ui.text(activity, "", 1.0f,
                        Color.TRANSPARENT);
                Ui.setIcon(icon, "diamond", 18.0f, Ui.GOLD_DARK);
                icon.setGravity(Gravity.CENTER);
                row.addView(icon, new LayoutParams(
                        Ui.dp(activity, 26.0f), -2));
                LinearLayout text = new LinearLayout(activity);
                text.setOrientation(VERTICAL);
                TextView name = Ui.bold(activity, "", 15.5f, Ui.INK);
                name.setSingleLine(true);
                name.setEllipsize(TextUtils.TruncateAt.END);
                TextView meta = Ui.text(activity, "", 11.5f, Ui.INK_SOFT);
                meta.setSingleLine(true);
                meta.setEllipsize(TextUtils.TruncateAt.END);
                text.addView(name, new LayoutParams(-1, -2));
                text.addView(meta, Ui.margins(activity, -1, -2,
                        0.0f, 2.0f, 0.0f, 0.0f));
                row.addView(text, new LayoutParams(0, -2, 1.0f));
                TextView plus = Ui.iconButton(activity, "Добавить предмет",
                        "plus", Ui.ACCENT, 18.0f, 38.0f);
                plus.setContentDescription("Добавить предмет");
                row.addView(plus, new LayoutParams(Ui.dp(activity, 42.0f),
                        Ui.dp(activity, 40.0f)));
                row.setTag(new ItemHolder(name, meta, plus));
            } else {
                row = (LinearLayout) convertView;
            }
            MagicItemsApi.Item item = filtered.get(position);
            ItemHolder holder = (ItemHolder) row.getTag();
            row.setBackgroundColor(position % 2 == 0
                    ? Ui.PAGE_LIGHT : Ui.PAGE_ALT);
            holder.name.setText(item.name);
            StringBuilder meta = new StringBuilder();
            if (!item.typeText.isEmpty()) {
                meta.append(item.typeText);
            }
            if (!item.rarityText.isEmpty()) {
                if (meta.length() > 0) {
                    meta.append(" · ");
                }
                meta.append(item.rarityText);
            }
            if (!item.attunementText.isEmpty()) {
                if (meta.length() > 0) {
                    meta.append(" · ");
                }
                meta.append(item.attunementText.toLowerCase(Locale.ROOT));
            }
            holder.meta.setText(meta.toString());
            final MagicItemsApi.Item value = item;
            holder.plus.setOnClickListener(new OnClickListener() {
                @Override
                public void onClick(View view) {
                    assignItem(value);
                }
            });
            row.setOnClickListener(new OnClickListener() {
                @Override
                public void onClick(View view) {
                    openItemById(value.id);
                }
            });
            return row;
        }
    }

    private static final class ItemHolder {
        final TextView name;
        final TextView meta;
        final TextView plus;

        ItemHolder(TextView name, TextView meta, TextView plus) {
            this.name = name;
            this.meta = meta;
            this.plus = plus;
        }
    }
}
