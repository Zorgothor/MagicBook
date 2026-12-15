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

/* loaded from: classes2.dex */
public class MainActivity extends Activity {
    static final String ALL_FILTER = "Все";
    volatile List<Spell> catalog;
    SpellSheet creatureSheet;
    SpellSheet nestedSpellSheet;
    String currentCharacter;
    LinearLayout pageHost;
    FrameLayout screenHost;
    FrameLayout bookContainer;
    FrameLayout bestiaryContainer;
    BestiaryScreen bestiaryScreen;
    FrameLayout dmToolsContainer;
    DmToolsScreen dmToolsScreen;
    String pendingSceneId = "";
    final Map<String, TextView> sectionChips = new HashMap();
    String currentSection = "magic-book";
    SpellRowsAdapter rowsAdapter;
    SpellSheet sheet;
    TextView statusView;
    Store store;
    private BookScreen book;
    private SearchScreen search;
    private SceneIntegration scenes;
    private SettingsScreen settings;
    private DescriptionController descriptions;
    final ExecutorService executor = Executors.newCachedThreadPool();
    final Handler main = new Handler(Looper.getMainLooper());
    final Map<String, String> linkByName = new HashMap();
    final List<Runnable> catalogWaiters = new ArrayList();
    boolean fetchingCatalog = false;
    String currentScreen = "main";
    boolean online = false;
    String statusText = "Проверка связи…";
    String sheetLink = "";
    boolean descriptionsRefreshed = false;
    String creaturePath = "";
    boolean updateChecked;
    final Set<String> creatureLoading = new LinkedHashSet();
    final Set<String> sceneHpLoading = new LinkedHashSet();
    final Map<String, Integer> creatureHpCache = new HashMap();
    boolean allSelected = true;
    final Set<String> selectedSections = new LinkedHashSet();
    final Map<String, TextView> chipViews = new HashMap();
    boolean spellFiltersCollapsed = false;
    final Set<String> collapsedSpellSections = new LinkedHashSet();
    boolean searchAllSelected = true;
    final Set<String> searchSelectedSections = new LinkedHashSet<>();
    boolean searchFiltersCollapsed = true;
    final Map<String, TextView> searchChipViews = new HashMap<>();


    @Override // android.app.Activity
    protected void onCreate(Bundle savedInstanceState) {
        String path;
        super.onCreate(savedInstanceState);
        Ui.init(this);
        Window window = getWindow();
        window.setStatusBarColor(Ui.COVER_DARK);
        window.setNavigationBarColor(Ui.COVER_DARK);
        window.setSoftInputMode(16);
        this.store = new Store(new File(getFilesDir(), "characters.json"));
        this.book = new BookScreen(this);
        this.search = new SearchScreen(this);
        this.scenes = new SceneIntegration(this);
        this.settings = new SettingsScreen(this);
        this.descriptions = new DescriptionController(this);
        buildRoot();
        showMain();
        loadCatalog(null);
        this.main.postDelayed(new Runnable() {
            @Override
            public void run() {
                checkForUpdates();
            }
        }, 1200L);
        if (getIntent() != null && getIntent().hasExtra("creature") && (path = getIntent().getStringExtra("creature")) != null && !path.isEmpty()) {
            openCreature(path);
        }
    }

    private void buildRoot() {
        FrameLayout root = new FrameLayout(this);
        root.setBackgroundColor(Ui.COVER_DARK);
        int outerPadding = Ui.dp(this, 7.0f);
        root.setPadding(outerPadding, outerPadding, outerPadding, outerPadding);
        FrameLayout goldFrame = new FrameLayout(this);
        goldFrame.setBackground(Ui.rounded(Ui.COVER, 0, 0, Ui.dp(this, 14.0f)));
        int framePadding = Ui.dp(this, 2.0f);
        goldFrame.setPadding(framePadding, framePadding, framePadding, framePadding);
        this.pageHost = new LinearLayout(this);
        this.pageHost.setOrientation(1);
        android.graphics.drawable.GradientDrawable pageBg = Ui.pageBackground();
        pageBg.setStroke(Ui.dp(this, 1.0f), Ui.GOLD);
        pageBg.setCornerRadius(Ui.dp(this, 11.0f));
        this.pageHost.setBackground(pageBg);
        this.pageHost.setClipToOutline(true);
        goldFrame.addView(this.pageHost, new FrameLayout.LayoutParams(-1, -1));
        root.addView(goldFrame, new FrameLayout.LayoutParams(-1, -1));
        setContentView(root);

        LinearLayout header = column();
        header.setBackgroundColor(Ui.COVER);
        header.setPadding(Ui.dp(this, 14.0f), Ui.dp(this, 10.0f),
                Ui.dp(this, 14.0f), Ui.dp(this, 2.0f));

        FrameLayout titleLayer = new FrameLayout(this);
        LinearLayout titleColumn = column();
        titleColumn.setGravity(Gravity.CENTER);
        TextView appTitle = Ui.title(this, "MagicBook", 28.0f, Ui.GOLD_LIGHT);
        appTitle.setGravity(Gravity.CENTER);
        titleColumn.addView(appTitle, new LinearLayout.LayoutParams(-1, -2));
        TextView subtitle = Ui.eyebrow(this, "Гримуар мастера — D&D 5E",
                Ui.GOLD_DARK);
        subtitle.setGravity(Gravity.CENTER);
        titleColumn.addView(subtitle);
        titleColumn.addView(Ui.ornament(this, Ui.GOLD_DARK),
                Ui.margins(this, Ui.dp(this, 180.0f), Ui.dp(this, 12.0f),
                        0.0f, 3.0f, 0.0f, 2.0f));
        titleLayer.addView(titleColumn, new FrameLayout.LayoutParams(-1, -2));

        TextView settings = Ui.iconButton(this, "⚙", "gear",
                Ui.GOLD_LIGHT, 24.0f, 46.0f, Ui.COVER_MID, Ui.COVER_LIGHT,
                Ui.GOLD_DARK);
        settings.setContentDescription("Настройки");
        settings.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View view) {
                showSettings();
            }
        });
        FrameLayout.LayoutParams settingsParams = new FrameLayout.LayoutParams(
                -2, -2, Gravity.TOP | Gravity.END);
        settingsParams.topMargin = Ui.dp(this, 8.0f);
        titleLayer.addView(settings, settingsParams);
        header.addView(titleLayer, new LinearLayout.LayoutParams(-1, -2));

        FlowLayout tabs = new FlowLayout(this, Ui.dp(this, 6.0f),
                Ui.dp(this, 5.0f), true);
        tabs.setPadding(Ui.dp(this, 4.0f), Ui.dp(this, 8.0f),
                Ui.dp(this, 4.0f), Ui.dp(this, 2.0f));
        addSectionChip(tabs, "magic-book", "Книга заклинаний");
        addSectionChip(tabs, "bestiary", "Бестиарий");
        addSectionChip(tabs, "dm-tools", "Инструменты Мастера");
        header.addView(tabs, new LinearLayout.LayoutParams(-1, -2));

        View line = new View(this);
        line.setBackgroundColor(Ui.GOLD_DARK);
        header.addView(line, Ui.margins(this, -1, Math.max(1, Ui.dp(this, 2.0f)),
                8.0f, 2.0f, 8.0f, 0.0f));
        View line2 = new View(this);
        line2.setBackgroundColor(Ui.GOLD);
        header.addView(line2, Ui.margins(this, -1, Math.max(1, Ui.dp(this, 1.0f)),
                8.0f, 1.0f, 8.0f, 0.0f));
        this.pageHost.addView(header, new LinearLayout.LayoutParams(-1, -2));

        this.screenHost = new FrameLayout(this);
        this.pageHost.addView(this.screenHost, new LinearLayout.LayoutParams(-1, 0, 1.0f));
        this.bookContainer = new FrameLayout(this);
        this.bestiaryContainer = new FrameLayout(this);
        this.dmToolsContainer = new FrameLayout(this);
        this.screenHost.addView(this.bookContainer, new FrameLayout.LayoutParams(-1, -1));
        this.screenHost.addView(this.bestiaryContainer, new FrameLayout.LayoutParams(-1, -1));
        this.screenHost.addView(this.dmToolsContainer, new FrameLayout.LayoutParams(-1, -1));
        this.bestiaryScreen = new BestiaryScreen(this, this.executor, this.main);
        this.bestiaryScreen.setSceneAdder(new BestiaryScreen.SceneAdder() {
            @Override
            public void add(String link, String name) {
                showSceneChooser(link, name, null);
            }
        });
        this.bestiaryContainer.addView(this.bestiaryScreen, new FrameLayout.LayoutParams(-1, -1));
        this.dmToolsScreen = new DmToolsScreen(this, this.store);
        this.dmToolsContainer.addView(this.dmToolsScreen, new FrameLayout.LayoutParams(-1, -1));
        this.bestiaryContainer.setVisibility(8);
        this.dmToolsContainer.setVisibility(8);
        this.bookContainer.setVisibility(0);
    }

    private void addSectionChip(ViewGroup parent, final String key, String label) {
        String icon = "magic-book".equals(key) ? "book"
                : ("bestiary".equals(key) ? "paw" : "map");
        TextView chip = Ui.navChip(this, label, "magic-book".equals(key), icon);
        chip.setTextSize(2, 11.5f);
        chip.setOnClickListener(new View.OnClickListener() { // from class: com.magicbook.app.MainActivity.1
            @Override // android.view.View.OnClickListener
            public void onClick(View view) {
                MainActivity.this.showSection(key);
            }
        });
        this.sectionChips.put(key, chip);
        parent.addView(chip, new ViewGroup.LayoutParams(-2, -2));
    }

    void showSection(String key) {
        String previous = this.currentSection;
        if (!"bestiary".equals(key) && this.bestiaryScreen != null
                && this.bestiaryScreen.pickActive()) {
            this.bestiaryScreen.cancelPick();
            this.pendingSceneId = "";
        }
        this.currentSection = key;
        this.bookContainer.setVisibility("magic-book".equals(key) ? 0 : 8);
        this.bestiaryContainer.setVisibility("bestiary".equals(key) ? 0 : 8);
        this.dmToolsContainer.setVisibility("dm-tools".equals(key) ? 0 : 8);
        for (Map.Entry<String, TextView> entry : this.sectionChips.entrySet()) {
            Ui.applyNavChip(entry.getValue(), entry.getKey().equals(key));
        }
        if ("bestiary".equals(key) && this.bestiaryScreen != null) {
            this.bestiaryScreen.onShown();
        }
        if ("dm-tools".equals(key) && this.dmToolsScreen != null) {
            this.dmToolsScreen.onShown();
        }
        if (previous != null && !previous.equals(key)) {
            Motion.sectionIn("magic-book".equals(key) ? this.bookContainer
                    : ("bestiary".equals(key) ? this.bestiaryContainer
                    : this.dmToolsContainer));
        }
        hideKeyboard();
    }

    private View emptySection(String title) {
        LinearLayout page = column();
        page.setGravity(1);
        page.setPadding(Ui.dp(this, 20.0f), Ui.dp(this, 26.0f), Ui.dp(this, 20.0f), Ui.dp(this, 20.0f));
        page.addView(Ui.bold(this, title, 22.0f, Ui.ACCENT_DARK));
        page.addView(Ui.text(this, "◆   ◆   ◆", 11.0f, Ui.GOLD_DARK), Ui.margins(this, -2, -2, 0.0f, 6.0f, 0.0f, 6.0f));
        page.addView(Ui.divider(this), Ui.margins(this, -1, Math.max(1, Ui.dp(this, 1.0f)), 16.0f, 0.0f, 16.0f, 0.0f));
        TextView hint = Ui.italic(this, "Раздел пока пуст.", 15.0f, Ui.INK_SOFT);
        hint.setGravity(17);
        page.addView(hint, new LinearLayout.LayoutParams(-1, 0, 1.0f));
        return page;
    }


    /* JADX INFO: Access modifiers changed from: private */



    /* JADX INFO: Access modifiers changed from: private */


    /* JADX INFO: Access modifiers changed from: private */



    /* JADX INFO: Access modifiers changed from: private */

    /* JADX INFO: Access modifiers changed from: private */

    /* JADX INFO: Access modifiers changed from: private */

    /* JADX INFO: Access modifiers changed from: private */

    /* JADX INFO: Access modifiers changed from: private */



    /* JADX INFO: Access modifiers changed from: private */

    /* JADX INFO: Access modifiers changed from: private */

    /* JADX INFO: Access modifiers changed from: private */
    /* renamed from: toggleSection, reason: merged with bridge method [inline-methods] */






    /* JADX INFO: Access modifiers changed from: private */


    /* JADX INFO: Access modifiers changed from: private */

    /* JADX INFO: Access modifiers changed from: private */

    /* JADX INFO: Access modifiers changed from: private */

    /* JADX INFO: Access modifiers changed from: private */

    /* JADX INFO: Access modifiers changed from: private */

    /* JADX INFO: Access modifiers changed from: private */



    /* JADX INFO: Access modifiers changed from: private */

    /* JADX INFO: Access modifiers changed from: private */



    /* JADX INFO: Access modifiers changed from: private */

    /* JADX INFO: Access modifiers changed from: private */



    /* JADX INFO: Access modifiers changed from: private */

    /* JADX INFO: Access modifiers changed from: private */

    /* JADX INFO: Access modifiers changed from: private */

    /* JADX INFO: Access modifiers changed from: private */

    /* JADX INFO: Access modifiers changed from: private */

    /* JADX INFO: Access modifiers changed from: private */



    /* JADX INFO: Access modifiers changed from: private */

    /* JADX INFO: Access modifiers changed from: private */

    /* JADX INFO: Access modifiers changed from: private */


    /* JADX INFO: Access modifiers changed from: private */

    /* JADX INFO: Access modifiers changed from: private */






    /* JADX INFO: Access modifiers changed from: private */

    /* JADX INFO: Access modifiers changed from: private */


    /* JADX INFO: Access modifiers changed from: private */
    /* JADX WARN: Code restructure failed: missing block: B:40:0x005b, code lost:
    
        r0 = r3.link;
     */
    /*
        Code decompiled incorrectly, please refer to instructions dump.
        To view partially-correct add '--show-bad-code' argument
    */

    /* JADX INFO: Access modifiers changed from: private */

    /* JADX INFO: Access modifiers changed from: private */

    /* JADX INFO: Access modifiers changed from: private */


    void renderStatus() {
        if (this.statusView == null) {
            return;
        }
        if ("search".equals(this.currentScreen) && !DndApi.CONNECTION_ERROR_TEXT.equals(this.statusText)) {
            return;
        }
        String value = this.statusText == null ? "" : this.statusText;
        if (value.startsWith("● ")) {
            value = value.substring(2);
        }
        this.statusView.setText(value);
        boolean error = DndApi.CONNECTION_ERROR_TEXT.equals(this.statusText);
        this.statusView.setTextColor(error ? Ui.DANGER : Ui.INK_SOFT);
        Ui.setIcon(this.statusView, "dot", 10.0f,
                error ? Ui.DANGER : Ui.MOSS);
    }

    void hideKeyboard() {
        View focus = getCurrentFocus();
        if (focus != null) {
            InputMethodManager keyboard = (InputMethodManager) getSystemService("input_method");
            if (keyboard != null) {
                keyboard.hideSoftInputFromWindow(focus.getWindowToken(), 0);
            }
            focus.clearFocus();
        }
    }

    LinearLayout column() {
        LinearLayout layout = new LinearLayout(this);
        layout.setOrientation(1);
        return layout;
    }








    /** Версия Android-сборки из манифеста. */

    /** Один раз за запуск проверяет последний стабильный релиз GitHub. */



    /** Показывает окно с текущей/новой версией и Release Notes. */

    private void showMain() {
        this.book.showMain();
    }

    void showCharacter(String name) {
        this.book.showCharacter(name);
    }

    void showSearch() {
        this.search.showSearch();
    }

    public void addCreatureToScene(final String sceneId, final String link,
                            final String name, final Runnable afterAdd) {
        this.scenes.addCreatureToSceneWithHealth(sceneId, link, name, afterAdd);
    }

    void runBackground(Runnable task) {
        if (task == null || this.executor.isShutdown()) {
            return;
        }
        try {
            this.executor.execute(task);
        } catch (java.util.concurrent.RejectedExecutionException ignored) {
        }
    }

    public void ensureSceneHealth(final String sceneId) {
        this.scenes.ensureSceneHealth(sceneId);
    }

    public void pickCreatureForScene(String sceneId) {
        this.scenes.pickCreatureForScene(sceneId);
    }

    void showSceneChooser(final String link, final String name, final Runnable onNavigate) {
        this.scenes.showSceneChooser(link, name, onNavigate);
    }

    private void checkForUpdates() {
        this.settings.checkForUpdates();
    }

    private void showSettings() {
        this.settings.showSettings();
    }

    public void openCreature(String path) {
        this.descriptions.openCreature(path);
    }

    void loadCatalog(final Runnable onDone) {
        this.descriptions.loadCatalog(onDone);
    }

    void ensureCreatures(Collection<String> paths) {
        this.descriptions.ensureCreatures(paths);
    }

    void ensureCreatures(Collection<String> paths, boolean refresh) {
        this.descriptions.ensureCreatures(paths, refresh);
    }

    void fetchDescription(final Spell spell, final TextCallback callback) {
        this.descriptions.fetchDescription(spell, callback);
    }

    String linkFor(String name) {
        return this.descriptions.linkFor(name);
    }

    static String linkOf(Spell spell) {
        return DescriptionController.linkOf(spell);
    }

    void showBestiaryLink(String href) {
        this.descriptions.showBestiaryLink(href);
    }

    @Override // android.app.Activity
    public void onBackPressed() {
        if (this.bestiaryScreen != null && this.bestiaryScreen.pickActive()) {
            this.bestiaryScreen.cancelPick();
            String scene = this.pendingSceneId;
            this.pendingSceneId = "";
            if (!scene.isEmpty()) {
                showSection("dm-tools");
                if (this.dmToolsScreen != null) {
                    this.dmToolsScreen.openScene(scene);
                }
            }
            return;
        }
        if (this.bestiaryScreen != null && this.bestiaryScreen.dismissOverlay()) {
            return;
        }
        if (this.nestedSpellSheet != null && this.nestedSpellSheet.isShowing()) {
            this.nestedSpellSheet.dismiss();
            return;
        }
        if (this.creatureSheet != null) {
            this.creatureSheet.dismiss();
            return;
        }
        if (this.sheet != null) {
            this.sheet.dismiss();
            return;
        }
        if ("dm-tools".equals(this.currentSection) && this.dmToolsScreen != null
                && this.dmToolsScreen.handleBack()) {
            return;
        }
        if (!"magic-book".equals(this.currentSection)) {
            showSection("magic-book");
            return;
        }
        if ("search".equals(this.currentScreen)) {
            showCharacter(this.currentCharacter);
        } else if ("character".equals(this.currentScreen)) {
            showMain();
        } else {
            super.onBackPressed();
        }
    }

    @Override // android.app.Activity
    protected void onDestroy() {
        this.executor.shutdownNow();
        super.onDestroy();
    }
}
