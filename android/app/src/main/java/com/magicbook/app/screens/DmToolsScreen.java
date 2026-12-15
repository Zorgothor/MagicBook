package com.magicbook.app.screens;

import com.magicbook.app.MainActivity;

import com.magicbook.app.ui.Ui;
import com.magicbook.app.ui.Motion;
import com.magicbook.app.ui.BookDialog;
import com.magicbook.app.data.Store;

import android.app.AlertDialog;
import android.content.DialogInterface;
import android.graphics.Paint;
import android.graphics.Rect;
import android.text.InputFilter;
import android.text.InputType;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.WindowManager;
import android.view.KeyEvent;
import android.view.inputmethod.EditorInfo;
import android.widget.EditText;
import android.widget.HorizontalScrollView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;
import java.util.List;

/** Раздел «Инструменты Мастера»: список боевых сцен и экран сцены. */
public final class DmToolsScreen extends LinearLayout {
    private final MainActivity activity;
    private final Store store;
    private final LinearLayout body;
    private String currentSceneId = "";
    private boolean scenesOpened = false;
    private boolean initiativeOpen = false;
    private String lastBodyKey = "";
    private boolean animateInitiative = false;
    private boolean initiativeClosing = false;
    private boolean suppressBodyAnimation = false;
    private String initiativeSceneId = "";
    private View initiativePanel;
    private LinearLayout participantList;
    private ScrollView participantScroll;
    private final java.util.Map<String, View> participantRows = new java.util.LinkedHashMap<>();
    private final java.util.Map<String, TextView> participantNames = new java.util.LinkedHashMap<>();
    private LinearLayout initiativeBlocks;
    private HorizontalScrollView initiativeScroll;
    private TextView initiativeEmptyView;
    private final java.util.Map<String, View> initiativeBlockViews = new java.util.LinkedHashMap<>();
    private final java.util.Map<String, TextView> initiativeNumberViews = new java.util.LinkedHashMap<>();
    private final java.util.Map<String, TextView> initiativeNameViews = new java.util.LinkedHashMap<>();

    public DmToolsScreen(MainActivity activity, Store store) {
        super(activity);
        this.activity = activity;
        this.store = store;
        setOrientation(VERTICAL);
        setBackground(Ui.pageBackground());
        setPadding(Ui.dp(activity, 16.0f), Ui.dp(activity, 8.0f),
                Ui.dp(activity, 16.0f), Ui.dp(activity, 8.0f));

        LinearLayout head = new LinearLayout(activity);
        head.setOrientation(VERTICAL);
        addView(head, Ui.margins(activity, -1, -2, 0.0f, 0.0f, 0.0f, 4.0f));
        head.addView(Ui.eyebrow(activity, "Инструменты Мастера — D&D 5E",
                Ui.INK_SOFT));
        head.addView(Ui.title(activity, "Инструменты Мастера", 20.0f,
                Ui.ACCENT_DARK));

        this.body = new LinearLayout(activity);
        this.body.setOrientation(VERTICAL);
        addView(this.body, new LayoutParams(-1, 0, 1.0f));
        showTools();
    }

    public void onShown() {
        suppressBodyAnimation = true;
        try {
            if (!currentSceneId.isEmpty() && store.getScene(currentSceneId) != null) {
                openScene(currentSceneId);
            } else if (scenesOpened) {
                showMain();
            } else {
                showTools();
            }
        } finally {
            suppressBodyAnimation = false;
        }
    }

    private static String people(int count) {
        int mod100 = count % 100;
        int mod10 = count % 10;
        if (mod100 >= 11 && mod100 <= 14) {
            return "участников";
        }
        if (mod10 == 1) {
            return "участник";
        }
        if (mod10 >= 2 && mod10 <= 4) {
            return "участника";
        }
        return "участников";
    }

    private void animateBody(String key) {
        if (!key.equals(lastBodyKey)) {
            lastBodyKey = key;
            if (!suppressBodyAnimation) {
                Motion.sectionIn(body);
            }
        }
    }

    private void clearBody() {
        this.body.removeAllViews();
    }

    public void showTools() {
        currentSceneId = "";
        scenesOpened = false;
        initiativeOpen = false;
        initiativeSceneId = "";
        clearBody();
        body.addView(Ui.eyebrow(activity, "Доступные инструменты",
                Ui.INK_SOFT), Ui.margins(activity, -1, -2,
                0.0f, 2.0f, 0.0f, 6.0f));

        LinearLayout card = Ui.card(activity);
        card.setOrientation(HORIZONTAL);
        card.setGravity(Gravity.CENTER_VERTICAL);
        body.addView(card, new LayoutParams(-1, -2));

        TextView icon = Ui.text(activity, "", 1.0f,
                android.graphics.Color.TRANSPARENT);
        Ui.setIcon(icon, "map", 30.0f, Ui.GOLD_DARK);
        icon.setGravity(Gravity.CENTER);
        card.addView(icon, new LayoutParams(Ui.dp(activity, 42.0f), -2));
        LinearLayout text = new LinearLayout(activity);
        text.setOrientation(VERTICAL);
        text.setPadding(Ui.dp(activity, 12.0f), 0, 0, 0);
        card.addView(text, new LayoutParams(0, -2, 1.0f));
        text.addView(Ui.title(activity, "Боевые сцены", 18.0f, Ui.INK));
        TextView desc = Ui.text(activity,
                "Участники, здоровье и порядок инициативы в одном месте.",
                12.0f, Ui.INK_SOFT);
        desc.setPadding(0, Ui.dp(activity, 2.0f), 0, 0);
        text.addView(desc);
        View.OnClickListener openScenes = new View.OnClickListener() {
            @Override
            public void onClick(View view) {
                showMain();
            }
        };
        card.setOnClickListener(openScenes);
        icon.setOnClickListener(openScenes);
        text.setOnClickListener(openScenes);

        TextView scenes = Ui.button(activity, "Боевые сцены", true, false,
                "map");
        scenes.setOnClickListener(new OnClickListener() {
            @Override
            public void onClick(View view) {
                showMain();
            }
        });
        body.addView(scenes, Ui.margins(activity, -1, Ui.dp(activity, 48.0f),
                0.0f, 10.0f, 0.0f, 0.0f));
        body.addView(Ui.italic(activity,
                "Сцен: " + store.listScenes().size()
                        + " · создание сцен и добавление существ из Бестиария.",
                12.5f, Ui.INK_SOFT), Ui.margins(activity, -1, -2,
                2.0f, 8.0f, 2.0f, 10.0f));
        animateBody("tools");

        LinearLayout tip = Ui.card(activity);
        body.addView(tip, new LayoutParams(-1, -2));
        tip.addView(Ui.eyebrow(activity, "Подсказка Мастера", Ui.INK_SOFT));
        tip.addView(Ui.title(activity, "Всё под рукой", 17.0f, Ui.INK),
                Ui.margins(activity, -1, -2, 0.0f, 2.0f, 0.0f, 6.0f));
        String[][] rows = new String[][]{
                {"map", "Сцены и участники"},
                {"users", "Игроки и их здоровье"},
                {"d20", "Порядок инициативы"},
                {"shield", "Урон и лечение"}};
        for (String[] rowData : rows) {
            LinearLayout row = new LinearLayout(activity);
            row.setOrientation(HORIZONTAL);
            row.setGravity(Gravity.CENTER_VERTICAL);
            row.setPadding(0, Ui.dp(activity, 3.0f), 0, Ui.dp(activity, 3.0f));
            TextView rowIcon = Ui.text(activity, "", 1.0f,
                    android.graphics.Color.TRANSPARENT);
            Ui.setIcon(rowIcon, rowData[0], 16.0f, Ui.GOLD_DARK);
            rowIcon.setGravity(Gravity.CENTER);
            row.addView(rowIcon, new LayoutParams(Ui.dp(activity, 24.0f), -2));
            row.addView(Ui.text(activity, rowData[1], 12.5f, Ui.INK),
                    new LayoutParams(0, -2, 1.0f));
            tip.addView(row);
        }
    }

    public void showMain() {
        currentSceneId = "";
        scenesOpened = true;
        initiativeOpen = false;
        initiativeSceneId = "";
        clearBody();
        TextView back = Ui.button(activity, "К инструментам", false, true,
                "back");
        back.setOnClickListener(new OnClickListener() {
            @Override
            public void onClick(View view) {
                showTools();
            }
        });
        body.addView(back, Ui.margins(activity, -2, -2,
                0.0f, 2.0f, 0.0f, 6.0f));
        body.addView(Ui.eyebrow(activity, "Боевые сцены", Ui.INK_SOFT),
                Ui.margins(activity, -1, -2, 0.0f, 2.0f, 0.0f, 6.0f));

        ScrollView scroll = new ScrollView(activity);
        scroll.setFillViewport(true);
        LinearLayout list = new LinearLayout(activity);
        list.setOrientation(VERTICAL);
        scroll.addView(list, new ScrollView.LayoutParams(-1, -2));
        body.addView(scroll, new LayoutParams(-1, 0, 1.0f));

        List<Store.Scene> scenes = store.listScenes();
        if (scenes.isEmpty()) {
            LinearLayout empty = Ui.card(activity);
            empty.setGravity(Gravity.CENTER);
            android.widget.ImageView icon = Ui.imageIcon(activity, "map",
                    32.0f, Ui.GOLD_DARK);
            empty.addView(icon, new LinearLayout.LayoutParams(-1,
                    Ui.dp(activity, 42.0f)));
            TextView emptyText = Ui.italic(activity,
                    "Сцен пока нет. Создайте первую боевую сцену.",
                    14.0f, Ui.INK_SOFT);
            emptyText.setGravity(Gravity.CENTER);
            empty.addView(emptyText, Ui.margins(activity, -1, -2,
                    8.0f, 6.0f, 8.0f, 12.0f));
            list.addView(empty, Ui.margins(activity, -1, -2,
                    0.0f, 4.0f, 0.0f, 10.0f));
        } else {
            for (Store.Scene scene : scenes) {
                addSceneCard(list, scene);
            }
        }

        TextView create = Ui.button(activity, "Создать боевую сцену",
                true, false, "plus");
        create.setOnClickListener(new OnClickListener() {
            @Override
            public void onClick(View view) {
                promptCreateScene();
            }
        });
        body.addView(create, Ui.margins(activity, -1, -2,
                0.0f, 8.0f, 0.0f, 0.0f));
        animateBody("main");
    }

    private void promptCreateScene() {
        String defaultName = "Боевая сцена " + (store.listScenes().size() + 1);
        BookDialog.input(activity, "Новая боевая сцена",
                "Название сцены", defaultName, "Создать", true,
                new BookDialog.InputHandler() {
                    @Override
                    public void onInput(String value) {
                        Store.Scene scene = store.createScene(value);
                        openScene(scene.id);
                    }
                });
    }

    private void promptRenameScene(final String sceneId) {
        Store.Scene scene = store.getScene(sceneId);
        if (scene == null) {
            return;
        }
        BookDialog.input(activity, "Изменить название",
                "Название сцены", scene.name, "Сохранить", false,
                new BookDialog.InputHandler() {
                    @Override
                    public void onInput(String value) {
                        if (!store.renameScene(sceneId, value)) {
                            Toast.makeText(activity, "Введите название сцены",
                                    Toast.LENGTH_SHORT).show();
                            return;
                        }
                        openScene(sceneId);
                    }
                });
    }

    private void confirmDeleteScene(final String sceneId) {
        Store.Scene scene = store.getScene(sceneId);
        if (scene == null) {
            return;
        }
        BookDialog.confirm(activity, "Удалить боевую сцену",
                "Удалить сцену «" + scene.name + "»?\n\n"
                        + "Её участники и сохранённое здоровье будут удалены.",
                "Удалить", new Runnable() {
                    @Override
                    public void run() {
                        store.deleteScene(sceneId);
                        if (sceneId.equals(currentSceneId)) {
                            currentSceneId = "";
                        }
                        showMain();
                    }
                });
    }

    private void addSceneCard(LinearLayout parent, final Store.Scene scene) {
        LinearLayout card = new LinearLayout(activity);
        card.setOrientation(HORIZONTAL);
        card.setGravity(Gravity.CENTER_VERTICAL);
        card.setPadding(Ui.dp(activity, 12.0f), Ui.dp(activity, 10.0f),
                Ui.dp(activity, 8.0f), Ui.dp(activity, 10.0f));
        card.setBackground(Ui.stateBg(activity, Ui.PAGE_LIGHT, Ui.PAGE_ALT,
                Ui.GOLD_DARK, 8.0f));
        card.setClickable(true);
        card.setFocusable(true);
        card.setOnClickListener(new OnClickListener() {
            @Override
            public void onClick(View view) {
                openScene(scene.id);
            }
        });
        TextView icon = Ui.text(activity, "", 1.0f,
                android.graphics.Color.TRANSPARENT);
        Ui.setIcon(icon, "map", 23.0f, Ui.GOLD_DARK);
        icon.setGravity(Gravity.CENTER);
        card.addView(icon, new LayoutParams(Ui.dp(activity, 32.0f), -2));

        LinearLayout textBox = new LinearLayout(activity);
        textBox.setOrientation(VERTICAL);
        textBox.setPadding(Ui.dp(activity, 8.0f), 0, 0, 0);
        TextView title = Ui.title(activity, scene.name, 17.0f, Ui.INK);
        title.setSingleLine(true);
        title.setEllipsize(android.text.TextUtils.TruncateAt.END);
        textBox.addView(title, new LayoutParams(-1, -2));
        TextView count = Ui.text(activity,
                scene.creatures.size() + " " + people(scene.creatures.size())
                        + " · открыть сцену",
                11.0f, Ui.INK_SOFT);
        textBox.addView(count, new LayoutParams(-1, -2));
        card.addView(textBox, new LayoutParams(0, -2, 1.0f));

        TextView delete = Ui.iconButton(activity, "Удалить боевую сцену",
                "trash", Ui.DANGER, 17.0f, 38.0f);
        delete.setContentDescription("Удалить боевую сцену");
        delete.setOnClickListener(new OnClickListener() {
            @Override
            public void onClick(View view) {
                confirmDeleteScene(scene.id);
            }
        });
        card.addView(delete, Ui.margins(activity, -2, -2,
                8.0f, 0.0f, 0.0f, 0.0f));
        parent.addView(card, Ui.margins(activity, -1, -2,
                0.0f, 0.0f, 0.0f, 8.0f));
    }

    public void openScene(String sceneId) {
        boolean sameScene = sceneId.equals(currentSceneId);
        int previousScroll = sameScene && participantScroll != null
                ? participantScroll.getScrollY() : 0;
        Store.Scene scene = store.getScene(sceneId);
        if (scene == null) {
            showMain();
            return;
        }
        currentSceneId = sceneId;
        scenesOpened = true;
        if (!sceneId.equals(initiativeSceneId)) {
            initiativeOpen = false;
            initiativeSceneId = sceneId;
        }
        clearBody();
        participantRows.clear();
        participantNames.clear();
        participantList = null;
        participantScroll = null;
        initiativeBlocks = null;
        initiativeScroll = null;
        initiativeEmptyView = null;
        initiativeBlockViews.clear();
        initiativeNumberViews.clear();
        initiativeNameViews.clear();

        LinearLayout nav = new LinearLayout(activity);
        nav.setOrientation(HORIZONTAL);
        nav.setGravity(Gravity.CENTER_VERTICAL);
        body.addView(nav, Ui.margins(activity, -1, -2,
                0.0f, 2.0f, 0.0f, 4.0f));
        TextView home = Ui.button(activity, "К сценам", false, true, "back");
        home.setOnClickListener(new OnClickListener() {
            @Override
            public void onClick(View view) {
                showMain();
            }
        });
        nav.addView(home);
        View navSpacer = new View(activity);
        nav.addView(navSpacer, new LayoutParams(0, 1, 1.0f));
        TextView deleteScene = Ui.dangerButton(activity, "Удалить сцену",
                true, "trash");
        deleteScene.setContentDescription("Удалить боевую сцену");
        deleteScene.setOnClickListener(new OnClickListener() {
            @Override
            public void onClick(View view) {
                confirmDeleteScene(sceneId);
            }
        });
        nav.addView(deleteScene);

        LinearLayout head = new LinearLayout(activity);
        head.setOrientation(VERTICAL);
        body.addView(head, new LayoutParams(-1, -2));
        head.addView(Ui.eyebrow(activity, "Боевая сцена", Ui.INK_SOFT));
        LinearLayout titleRow = new LinearLayout(activity);
        titleRow.setOrientation(HORIZONTAL);
        titleRow.setGravity(Gravity.CENTER_VERTICAL);
        head.addView(titleRow, new LayoutParams(-1, -2));
        TextView title = Ui.title(activity, scene.name, 21.0f,
                Ui.ACCENT_DARK);
        title.setSingleLine(true);
        title.setEllipsize(android.text.TextUtils.TruncateAt.END);
        titleRow.addView(title, new LayoutParams(0, -2, 1.0f));
        TextView rename = Ui.iconButton(activity, "Изменить название сцены",
                "pencil", Ui.ACCENT, 16.0f, 38.0f);
        rename.setContentDescription("Изменить название сцены");
        rename.setOnClickListener(new OnClickListener() {
            @Override
            public void onClick(View view) {
                promptRenameScene(sceneId);
            }
        });
        titleRow.addView(rename, Ui.margins(activity, -2, -2,
                6.0f, 0.0f, 8.0f, 0.0f));
        titleRow.addView(Ui.pill(activity,
                scene.creatures.size() + " " + people(scene.creatures.size()),
                Ui.INK_SOFT,
                Ui.PAGE_ALT, Ui.GOLD_DARK));

        LinearLayout actions = new LinearLayout(activity);
        actions.setOrientation(LinearLayout.VERTICAL);
        body.addView(actions, Ui.margins(activity, -1, -2,
                0.0f, 6.0f, 0.0f, 4.0f));
        TextView initiativeToggle = Ui.button(activity,
                initiativeOpen ? "Скрыть порядок инициативы"
                        : "Показать порядок инициативы",
                false, true, "d20");
        initiativeToggle.setOnClickListener(new OnClickListener() {
            @Override
            public void onClick(View view) {
                if (initiativeOpen) {
                    if (initiativeClosing || initiativePanel == null) {
                        initiativeOpen = false;
                        openScene(sceneId);
                        return;
                    }
                    initiativeClosing = true;
                    final String id = sceneId;
                    Motion.panelOut(initiativePanel, new Runnable() {
                        @Override
                        public void run() {
                            initiativeClosing = false;
                            initiativeOpen = false;
                            openScene(id);
                        }
                    });
                    return;
                }
                initiativeOpen = true;
                animateInitiative = true;
                initiativeSceneId = sceneId;
                openScene(sceneId);
            }
        });
        actions.addView(initiativeToggle);
        LinearLayout addRow = new LinearLayout(activity);
        addRow.setOrientation(LinearLayout.HORIZONTAL);
        addRow.setGravity(Gravity.CENTER_VERTICAL);
        actions.addView(addRow, Ui.margins(activity, -1, -2,
                0.0f, 5.0f, 0.0f, 0.0f));
        TextView add = Ui.button(activity, "Добавить существо", true,
                true, "plus");
        add.setOnClickListener(new OnClickListener() {
            @Override
            public void onClick(View view) {
                activity.pickCreatureForScene(currentSceneId);
            }
        });
        add.setTextSize(2, 11.0f);
        add.setSingleLine(true);
        addRow.addView(add, new LayoutParams(0, -2, 1.0f));
        TextView addPlayer = Ui.button(activity, "Добавить игрока",
                false, true, "users");
        addPlayer.setOnClickListener(new OnClickListener() {
            @Override
            public void onClick(View view) {
                promptAddPlayer(sceneId);
            }
        });
        addPlayer.setTextSize(2, 11.0f);
        addPlayer.setSingleLine(true);
        addRow.addView(addPlayer, Ui.margins(activity, 0, -2,
                6.0f, 0.0f, 0.0f, 0.0f));
        ((LinearLayout.LayoutParams) addPlayer.getLayoutParams()).weight = 1.0f;

        body.addView(Ui.italic(activity,
                "Нажмите на имя, чтобы открыть описание; на HP — изменить здоровье.",
                10.5f, Ui.INK_SOFT), Ui.margins(activity, -1, -2,
                0.0f, 0.0f, 0.0f, 4.0f));
        if (initiativeOpen) {
            buildInitiativePanel(scene);
        }

        LinearLayout header = new LinearLayout(activity);
        header.setOrientation(HORIZONTAL);
        header.setGravity(Gravity.CENTER_VERTICAL);
        body.addView(header, Ui.margins(activity, -1, -2,
                2.0f, 2.0f, 2.0f, 3.0f));
        header.addView(Ui.eyebrow(activity, "Инициатива", Ui.INK_SOFT));
        header.addView(Ui.eyebrow(activity, "Участник", Ui.INK_SOFT),
                Ui.margins(activity, -2, -2, 16.0f, 0.0f, 0.0f, 0.0f));
        View headerSpacer = new View(activity);
        header.addView(headerSpacer, new LayoutParams(0, 1, 1.0f));

        ScrollView scroll = new ScrollView(activity);
        scroll.setFillViewport(true);
        LinearLayout list = new LinearLayout(activity);
        list.setOrientation(VERTICAL);
        scroll.addView(list, new ScrollView.LayoutParams(-1, -2));
        body.addView(scroll, new LayoutParams(-1, 0, 1.0f));
        this.participantList = list;
        this.participantScroll = scroll;

        if (scene.creatures.isEmpty()) {
            LinearLayout empty = Ui.card(activity);
            empty.setGravity(Gravity.CENTER);
            android.widget.ImageView icon = Ui.imageIcon(activity, "users",
                    30.0f, Ui.GOLD_DARK);
            empty.addView(icon, new LinearLayout.LayoutParams(-1,
                    Ui.dp(activity, 40.0f)));
            TextView emptyText = Ui.italic(activity,
                    "В сцене пока нет участников.", 14.0f, Ui.INK_SOFT);
            emptyText.setGravity(Gravity.CENTER);
            empty.addView(emptyText, Ui.margins(activity, -1, -2,
                    8.0f, 4.0f, 8.0f, 12.0f));
            list.addView(empty, Ui.margins(activity, -1, -2,
                    0.0f, 4.0f, 0.0f, 8.0f));
        } else {
            List<String> labels = Store.sceneCreatureLabels(scene);
            for (int index = 0; index < labels.size(); index++) {
                final int position = index;
                Store.SceneCreature creature = scene.creatures.get(index);
                boolean dead = creature.maxHp > 0 && creature.hp <= 0;
                int color = dead ? Ui.INK_SOFT : Ui.INK;
                boolean player = Store.isPlayer(creature);

                LinearLayout shell = new LinearLayout(activity);
                shell.setOrientation(HORIZONTAL);
                shell.setBackground(Ui.rounded(Ui.PAGE_LIGHT, Ui.GOLD_DARK,
                        Ui.dp(activity, 1.0f), Ui.dp(activity, 7.0f)));
                View bar = new View(activity);
                bar.setBackgroundColor(player ? Ui.MOSS : Ui.ACCENT);
                shell.addView(bar, new LinearLayout.LayoutParams(
                        Ui.dp(activity, 3.0f), -1));

                LinearLayout row = new LinearLayout(activity);
                row.setOrientation(HORIZONTAL);
                row.setGravity(Gravity.CENTER_VERTICAL);
                row.setPadding(Ui.dp(activity, 7.0f), Ui.dp(activity, 6.0f),
                        Ui.dp(activity, 6.0f), Ui.dp(activity, 6.0f));
                shell.addView(row, new LayoutParams(0, -2, 1.0f));
                if (!player) {
                    row.setClickable(true);
                    row.setFocusable(true);
                    row.setOnClickListener(new OnClickListener() {
                        @Override
                        public void onClick(View view) {
                            activity.openCreature(creature.link);
                        }
                    });
                }

                final EditText initiative = new EditText(activity);
                initiative.setInputType(InputType.TYPE_CLASS_NUMBER);
                initiative.setFilters(new InputFilter[]{
                        new InputFilter.LengthFilter(2)});
                initiative.setText(String.valueOf(creature.initiative));
                initiative.setTextSize(15.0f);
                initiative.setGravity(Gravity.CENTER);
                initiative.setTypeface(Ui.serifBold());
                initiative.setTextColor(Ui.INK);
                initiative.setSelectAllOnFocus(true);
                initiative.setImeOptions(EditorInfo.IME_ACTION_DONE);
                initiative.setBackground(Ui.rounded(Ui.PAGE_ALT, Ui.GOLD_DARK,
                        Ui.dp(activity, 1.0f), Ui.dp(activity, 5.0f)));
                initiative.setPadding(Ui.dp(activity, 2.0f), 0,
                        Ui.dp(activity, 2.0f), 0);
                row.addView(initiative, new LinearLayout.LayoutParams(
                        Ui.dp(activity, 44.0f), -2));
                final int currentInitiative = creature.initiative;
                final String participantId = creature.id;
                initiative.setOnFocusChangeListener(new OnFocusChangeListener() {
                    @Override
                    public void onFocusChange(View view, boolean hasFocus) {
                        if (hasFocus) {
                            if (initiativePanel != null) {
                                initiativePanel.setVisibility(GONE);
                            }
                            row.post(new Runnable() {
                                @Override
                                public void run() {
                                    row.requestRectangleOnScreen(new Rect(
                                            0, 0, row.getWidth(),
                                            row.getHeight()), true);
                                }
                            });
                            row.postDelayed(new Runnable() {
                                @Override
                                public void run() {
                                    row.requestRectangleOnScreen(new Rect(
                                            0, 0, row.getWidth(),
                                            row.getHeight()), true);
                                }
                            }, 350L);
                        } else {
                            applyInitiative(initiative, sceneId,
                                    participantId, currentInitiative);
                        }
                    }
                });
                initiative.setOnKeyListener(new OnKeyListener() {
                    @Override
                    public boolean onKey(View view, int keyCode, KeyEvent event) {
                        if (event.getAction() == KeyEvent.ACTION_DOWN
                                && (keyCode == KeyEvent.KEYCODE_ENTER
                                || keyCode == KeyEvent.KEYCODE_NUMPAD_ENTER)) {
                            applyInitiative(initiative, sceneId,
                                    participantId, currentInitiative);
                            return true;
                        }
                        return false;
                    }
                });
                initiative.setOnEditorActionListener(
                        new TextView.OnEditorActionListener() {
                            @Override
                            public boolean onEditorAction(TextView view,
                                                          int actionId,
                                                          KeyEvent event) {
                                if (actionId == EditorInfo.IME_ACTION_DONE) {
                                    applyInitiative(initiative, sceneId,
                                            participantId, currentInitiative);
                                    return true;
                                }
                                return false;
                            }
                        });

                TextView name = Ui.text(activity, labels.get(index), 15.0f, color);
                name.setSingleLine(true);
                name.setEllipsize(android.text.TextUtils.TruncateAt.END);
                name.setPadding(Ui.dp(activity, 8.0f), 0, 0, 0);
                if (dead) {
                    name.setPaintFlags(name.getPaintFlags()
                            | android.graphics.Paint.STRIKE_THRU_TEXT_FLAG);
                }
                row.addView(name, new LinearLayout.LayoutParams(0, -2, 1.0f));
                if (player) {
                    TextView playerIcon = Ui.text(activity, "", 1.0f,
                            android.graphics.Color.TRANSPARENT);
                    Ui.setIcon(playerIcon, "users", 14.0f, Ui.MOSS);
                    playerIcon.setGravity(Gravity.CENTER);
                    row.addView(playerIcon, new LinearLayout.LayoutParams(
                            Ui.dp(activity, 22.0f), -2));
                }
                TextView hp = Ui.button(activity, hpText(creature),
                        false, true, "shield");
                hp.setContentDescription("Изменить здоровье");
                if (dead) {
                    hp.setTextColor(Ui.INK_SOFT);
                }
                hp.setOnClickListener(new OnClickListener() {
                    @Override
                    public void onClick(View view) {
                        showHpDialogById(sceneId, creature.id);
                    }
                });
                row.addView(hp, Ui.margins(activity, -2, -2,
                        5.0f, 0.0f, 3.0f, 0.0f));
                if (!player) {
                    TextView duplicate = Ui.iconButton(activity,
                            "Дублировать существо", "copy", Ui.ACCENT,
                            16.0f, 36.0f);
                    duplicate.setContentDescription("Дублировать существо");
                    duplicate.setOnClickListener(new OnClickListener() {
                        @Override
                        public void onClick(View view) {
                            activity.addCreatureToScene(sceneId,
                                    creature.link,
                                    Store.baseCreatureName(creature.name),
                                    new Runnable() {
                                        @Override
                                        public void run() {
                                            openScene(sceneId);
                                        }
                                    });
                        }
                    });
                    row.addView(duplicate, Ui.margins(activity, -2, -2,
                            0.0f, 0.0f, 2.0f, 0.0f));
                }
                TextView delete = Ui.iconButton(activity,
                        "Удалить участника из сцены", "trash", Ui.DANGER,
                        16.0f, 36.0f);
                delete.setContentDescription("Удалить участника из сцены");
                delete.setOnClickListener(new OnClickListener() {
                    @Override
                    public void onClick(View view) {
                        deleteParticipantById(sceneId, creature.id);
                    }
                });
                row.addView(delete);
                list.addView(shell, Ui.margins(activity, -1, -2,
                        0.0f, 0.0f, 0.0f, 5.0f));
                participantRows.put(creature.id, shell);
                participantNames.put(creature.id, name);
            }
        }
        animateBody("scene:" + sceneId);
        if (sameScene && previousScroll > 0) {
            final int restore = previousScroll;
            scroll.post(new Runnable() {
                @Override
                public void run() {
                    scroll.scrollTo(0, restore);
                }
            });
        }
        activity.ensureSceneHealth(sceneId);
    }

    private void applyInitiative(EditText input, String sceneId,
                                 String participantId, int current) {
        if (initiativePanel != null) {
            initiativePanel.setVisibility(VISIBLE);
        }
        String raw = input.getText().toString().trim();
        int value = -1;
        if (raw.matches("\\d+")) {
            try {
                value = Integer.parseInt(raw);
            } catch (NumberFormatException e) {
                value = -1;
            }
        }
        if (value < 0 || value > Store.MAX_INITIATIVE) {
            input.setText(String.valueOf(current));
            input.setSelection(input.getText().length());
            Toast.makeText(activity, "Инициатива: целое число от 0 до 99",
                    Toast.LENGTH_SHORT).show();
            return;
        }
        if (value == current) {
            return;
        }
        if (store.setSceneCreatureInitiativeById(sceneId, participantId,
                value)) {
            post(new Runnable() {
                @Override
                public void run() {
                    refreshSceneOrder(sceneId);
                }
            });
        }
    }

    private static java.util.Map<String, String> initiativeLabelMap(
            Store.Scene scene) {
        java.util.Map<String, String> result =
                new java.util.LinkedHashMap<>();
        List<String> labels = Store.sceneCreatureLabels(scene);
        for (int index = 0; index < scene.creatures.size()
                && index < labels.size(); index++) {
            result.put(scene.creatures.get(index).id, labels.get(index));
        }
        return result;
    }

    private int[] initiativeSize(List<Store.SceneCreature> order,
                                 java.util.Map<String, String> labels) {
        Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
        paint.setTypeface(Ui.serif());
        paint.setTextSize(activity.getResources().getDisplayMetrics()
                .scaledDensity * 11.0f);
        int maxWidth = Ui.dp(activity, 82.0f);
        for (Store.SceneCreature creature : order) {
            String name = labels.get(creature.id);
            if (name == null || name.isEmpty()) {
                name = creature.name == null ? "Участник" : creature.name;
            }
            int measured = (int) Math.ceil(paint.measureText(name));
            int width = Math.max(Ui.dp(activity, 82.0f),
                    Math.min(Ui.dp(activity, 170.0f),
                            measured + Ui.dp(activity, 24.0f)));
            maxWidth = Math.max(maxWidth, width);
        }
        int textWidth = maxWidth - Ui.dp(activity, 16.0f);
        int maxLines = 1;
        for (Store.SceneCreature creature : order) {
            String name = labels.get(creature.id);
            if (name == null || name.isEmpty()) {
                name = creature.name == null ? "Участник" : creature.name;
            }
            maxLines = Math.max(maxLines,
                    countTextLines(paint, name, textWidth));
        }
        int lineHeight = Math.max(1, (int) Math.ceil(paint.getFontSpacing()));
        int height = Math.max(Ui.dp(activity, 88.0f),
                Ui.dp(activity, 26.0f) + maxLines * lineHeight
                        + Ui.dp(activity, 22.0f));
        return new int[]{maxWidth, height, maxLines};
    }

    private static int countTextLines(Paint paint, String text, int width) {
        if (text == null || text.isEmpty()) {
            return 1;
        }
        int lines = 1;
        int start = 0;
        while (start < text.length()) {
            int count = paint.breakText(text, start, text.length(), true,
                    Math.max(1, width), null);
            if (count <= 0) {
                count = 1;
            }
            start += count;
            while (start < text.length() && text.charAt(start) == ' ') {
                start++;
            }
            if (start < text.length()) {
                lines++;
            }
        }
        return lines;
    }

    private View addInitiativeBlock(LinearLayout parent,
                                    final String sceneId,
                                    final Store.SceneCreature creature,
                                    String label,
                                    int position, int width, int height,
                                    int maxLines) {
        LinearLayout block = new LinearLayout(activity);
        block.setOrientation(LinearLayout.VERTICAL);
        block.setGravity(Gravity.CENTER);
        block.setPadding(Ui.dp(activity, 4.0f), Ui.dp(activity, 4.0f),
                Ui.dp(activity, 4.0f), Ui.dp(activity, 4.0f));
        block.setBackground(Ui.rounded(Ui.PAGE, Ui.GOLD_DARK,
                Ui.dp(activity, 1.0f), Ui.dp(activity, 5.0f)));
        TextView number = Ui.eyebrow(activity, String.valueOf(position),
                Ui.ACCENT_DARK);
        number.setBackgroundColor(Ui.PAGE_DEEP);
        number.setPadding(Ui.dp(activity, 5.0f), Ui.dp(activity, 1.0f),
                Ui.dp(activity, 5.0f), Ui.dp(activity, 1.0f));
        block.addView(number, new LinearLayout.LayoutParams(-1, -2));
        String displayName = (label == null || label.isEmpty())
                ? (creature.name == null ? "Участник" : creature.name)
                : label;
        TextView name = Ui.text(activity, displayName, 11.0f, Ui.INK);
        name.setGravity(Gravity.CENTER);
        name.setMaxLines(maxLines);
        name.setLineSpacing(0, 1.0f);
        block.addView(name, new LinearLayout.LayoutParams(-1, 0, 1.0f));
        TextView hp = Ui.text(activity, hpText(creature),
                10.0f, Ui.INK_SOFT);
        hp.setGravity(Gravity.CENTER);
        block.addView(hp, new LinearLayout.LayoutParams(-1, -2));
        LinearLayout.LayoutParams params =
                new LinearLayout.LayoutParams(width, height);
        params.rightMargin = Ui.dp(activity, 6.0f);
        parent.addView(block, params);
        initiativeBlockViews.put(creature.id, block);
        initiativeNumberViews.put(creature.id, number);
        initiativeNameViews.put(creature.id, name);
        block.setClickable(true);
        block.setFocusable(true);
        block.setOnClickListener(new OnClickListener() {
            @Override
            public void onClick(View view) {
                showHpDialogById(sceneId, creature.id, true);
            }
        });
        return block;
    }

    private void buildInitiativePanel(Store.Scene scene) {
        List<Store.SceneCreature> order = Store.initiativeOrder(scene);
        java.util.Map<String, String> labelById = initiativeLabelMap(scene);
        LinearLayout panel = new LinearLayout(activity);
        panel.setOrientation(LinearLayout.VERTICAL);
        panel.setPadding(Ui.dp(activity, 8.0f), Ui.dp(activity, 6.0f),
                Ui.dp(activity, 8.0f), Ui.dp(activity, 6.0f));
        panel.setBackground(Ui.rounded(Ui.PAGE_LIGHT, Ui.GOLD_DARK,
                Ui.dp(activity, 1.0f), Ui.dp(activity, 8.0f)));
        body.addView(panel, Ui.margins(activity, -1, -2,
                0.0f, 2.0f, 0.0f, 4.0f));
        this.initiativePanel = panel;
        if (animateInitiative) {
            animateInitiative = false;
            Motion.panelIn(panel);
        }

        panel.addView(Ui.eyebrow(activity, "Порядок инициативы",
                Ui.INK_SOFT));

        HorizontalScrollView scroller = new HorizontalScrollView(activity);
        scroller.setHorizontalScrollBarEnabled(true);
        LinearLayout blocks = new LinearLayout(activity);
        blocks.setOrientation(HORIZONTAL);
        scroller.addView(blocks,
                new HorizontalScrollView.LayoutParams(-2, -2));
        panel.addView(scroller, Ui.margins(activity, -1, -2,
                0.0f, 4.0f, 0.0f, 0.0f));
        this.initiativeBlocks = blocks;
        this.initiativeScroll = scroller;
        TextView empty = Ui.italic(activity,
                "Нет участников с инициативой.", 12.0f, Ui.INK_SOFT);
        panel.addView(empty, Ui.margins(activity, -1, -2,
                2.0f, 4.0f, 2.0f, 2.0f));
        this.initiativeEmptyView = empty;
        if (order.isEmpty()) {
            scroller.setVisibility(GONE);
            empty.setVisibility(VISIBLE);
        } else {
            empty.setVisibility(GONE);
            scroller.setVisibility(VISIBLE);
            int[] size = initiativeSize(order, labelById);
            for (int index = 0; index < order.size(); index++) {
                Store.SceneCreature item = order.get(index);
                addInitiativeBlock(blocks, scene.id, item,
                        labelById.get(item.id), index + 1,
                        size[0], size[1], size[2]);
            }
        }

        TextView clear = Ui.button(activity, "Очистить", false, true,
                "refresh");
        clear.setOnClickListener(new OnClickListener() {
            @Override
            public void onClick(View view) {
                confirmClearInitiative(scene.id);
            }
        });
        panel.addView(clear, Ui.margins(activity, -2, -2,
                2.0f, 5.0f, 0.0f, 0.0f));
    }

    private void refreshSceneOrder(String sceneId) {
        Store.Scene scene = store.getScene(sceneId);
        if (scene == null) {
            return;
        }
        int scrollY = participantScroll == null ? 0
                : participantScroll.getScrollY();
        int scrollX = initiativeScroll == null ? 0
                : initiativeScroll.getScrollX();
        if (participantList != null) {
            List<String> labels = Store.sceneCreatureLabels(scene);
            participantList.removeAllViews();
            for (int index = 0; index < scene.creatures.size(); index++) {
                Store.SceneCreature creature = scene.creatures.get(index);
                View row = participantRows.get(creature.id);
                if (row == null) {
                    continue;
                }
                ViewGroup parent = (ViewGroup) row.getParent();
                if (parent != null) {
                    parent.removeView(row);
                }
                participantList.addView(row, Ui.margins(activity, -1, -2,
                        0.0f, 0.0f, 0.0f, 5.0f));
                TextView name = participantNames.get(creature.id);
                if (name != null && index < labels.size()) {
                    name.setText(labels.get(index));
                }
            }
        }
        if (initiativeOpen && initiativeBlocks != null) {
            List<Store.SceneCreature> order = Store.initiativeOrder(scene);
            initiativeBlocks.removeAllViews();
            if (order.isEmpty()) {
                if (initiativeScroll != null) {
                    initiativeScroll.setVisibility(GONE);
                }
                if (initiativeEmptyView != null) {
                    initiativeEmptyView.setVisibility(VISIBLE);
                }
                return;
            }
            if (initiativeScroll != null) {
                initiativeScroll.setVisibility(VISIBLE);
            }
            if (initiativeEmptyView != null) {
                initiativeEmptyView.setVisibility(GONE);
            }
            java.util.Map<String, String> labelById = initiativeLabelMap(scene);
            int[] size = initiativeSize(order, labelById);
            for (int index = 0; index < order.size(); index++) {
                Store.SceneCreature creature = order.get(index);
                String label = labelById.get(creature.id);
                View block = initiativeBlockViews.get(creature.id);
                if (block == null) {
                    block = addInitiativeBlock(initiativeBlocks, sceneId,
                            creature, label, index + 1,
                            size[0], size[1], size[2]);
                } else {
                    ViewGroup parent = (ViewGroup) block.getParent();
                    if (parent != null) {
                        parent.removeView(block);
                    }
                    block.setLayoutParams(new LinearLayout.LayoutParams(
                            size[0], size[1]));
                    initiativeBlocks.addView(block);
                    TextView number = initiativeNumberViews.get(creature.id);
                    if (number != null) {
                        number.setText(String.valueOf(index + 1));
                    }
                    TextView nameView = initiativeNameViews.get(creature.id);
                    if (nameView != null && label != null) {
                        nameView.setText(label);
                    }
                }
            }
        }
        final int finalY = scrollY;
        final int finalX = scrollX;
        post(new Runnable() {
            @Override
            public void run() {
                if (participantScroll != null) {
                    participantScroll.scrollTo(0, finalY);
                }
                if (initiativeScroll != null) {
                    initiativeScroll.scrollTo(finalX, 0);
                }
            }
        });
    }

    private int findSceneIndex(String sceneId, String creatureId) {
        Store.Scene scene = store.getScene(sceneId);
        if (scene == null) {
            return -1;
        }
        for (int index = 0; index < scene.creatures.size(); index++) {
            if (creatureId.equals(scene.creatures.get(index).id)) {
                return index;
            }
        }
        return -1;
    }

    private void showHpDialogById(String sceneId, String creatureId) {
        showHpDialogById(sceneId, creatureId, false);
    }

    private void showHpDialogById(String sceneId, String creatureId,
                                  boolean includeInitiative) {
        int index = findSceneIndex(sceneId, creatureId);
        if (index >= 0) {
            showHpDialog(sceneId, index, includeInitiative);
        }
    }

    private void deleteParticipantById(String sceneId, String creatureId) {
        int index = findSceneIndex(sceneId, creatureId);
        if (index >= 0) {
            deleteParticipant(sceneId, index);
        }
    }

    private void confirmClearInitiative(final String sceneId) {
        BookDialog.confirmWith(activity, "Очистить порядок инициативы",
                "Вы уверены, что хотите очистить порядок инициативы?",
                "Нет", "Да", new Runnable() {
                    @Override
                    public void run() {
                        if (store.clearSceneInitiative(sceneId)) {
                            openScene(sceneId);
                        }
                    }
                });
    }

    private EditText dialogInput(String hint, boolean numeric) {
        EditText input = new EditText(activity);
        input.setInputType(numeric ? InputType.TYPE_CLASS_NUMBER
                : InputType.TYPE_CLASS_TEXT);
        input.setHint(hint);
        input.setSingleLine(true);
        input.setFilters(new InputFilter[]{
                new InputFilter.LengthFilter(64)});
        input.setTextSize(16.0f);
        input.setTypeface(Ui.serif());
        input.setTextColor(Ui.INK);
        input.setHintTextColor(Ui.INK_SOFT);
        input.setBackground(Ui.rounded(Ui.PAGE_LIGHT, Ui.GOLD_DARK,
                Ui.dp(activity, 1.0f), Ui.dp(activity, 6.0f)));
        input.setPadding(Ui.dp(activity, 10.0f), Ui.dp(activity, 6.0f),
                Ui.dp(activity, 10.0f), Ui.dp(activity, 6.0f));
        return input;
    }

    private void promptAddPlayer(final String sceneId) {
        LinearLayout form = new LinearLayout(activity);
        form.setOrientation(LinearLayout.VERTICAL);
        form.addView(Ui.eyebrow(activity, "Новый участник", Ui.INK_SOFT));
        form.addView(Ui.text(activity, "Имя игрока", 12.5f, Ui.INK_SOFT),
                Ui.margins(activity, -1, -2, 0.0f, 4.0f, 0.0f, 4.0f));
        final EditText nameInput = dialogInput("Имя игрока", false);
        form.addView(nameInput, Ui.margins(activity, -1, -2,
                0.0f, 0.0f, 0.0f, 10.0f));
        form.addView(Ui.text(activity, "Максимальное HP", 12.5f, Ui.INK_SOFT),
                Ui.margins(activity, -1, -2, 0.0f, 0.0f, 0.0f, 4.0f));
        final EditText hpInput = dialogInput("Максимальное HP", true);
        hpInput.setText("10");
        form.addView(hpInput, new LayoutParams(-1, -2));
        nameInput.requestFocus();

        BookDialog.form(activity, "Добавить игрока", form, "Добавить",
                nameInput, new BookDialog.FormHandler() {
                    @Override
                    public boolean onConfirm(android.app.Dialog dialog) {
                        String name = nameInput.getText().toString().trim();
                        String rawHp = hpInput.getText().toString().trim();
                        boolean validHp = rawHp.matches("\\d+");
                        int maxHp = -1;
                        if (validHp) {
                            try {
                                maxHp = Integer.parseInt(rawHp);
                            } catch (NumberFormatException e) {
                                maxHp = -1;
                            }
                        }
                        if (name.isEmpty()) {
                            nameInput.setError("Введите имя игрока");
                            return false;
                        }
                        if (maxHp <= 0) {
                            hpInput.setError("Введите положительное целое HP");
                            return false;
                        }
                        if (store.addPlayerToScene(sceneId, name, maxHp)) {
                            openScene(sceneId);
                            return true;
                        }
                        return false;
                    }
                });
    }

    private static String hpText(Store.SceneCreature creature) {
        if (creature.maxHp <= 0) {
            return "—/— HP";
        }
        return creature.hp + "/" + creature.maxHp + " HP";
    }

    private void showHpDialog(final String sceneId, final int index,
                              final boolean includeInitiative) {
        Store.Scene scene = store.getScene(sceneId);
        if (scene == null || index < 0 || index >= scene.creatures.size()) {
            return;
        }
        final Store.SceneCreature creature = scene.creatures.get(index);
        if (creature.maxHp <= 0 && !includeInitiative) {
            activity.ensureSceneHealth(sceneId);
            Toast.makeText(activity, "Здоровье ещё загружается",
                    Toast.LENGTH_SHORT).show();
            return;
        }
        final int maxHp = creature.maxHp;
        final int hp = maxHp > 0 ? Math.max(0, Math.min(creature.hp, maxHp)) : 0;
        LinearLayout form = new LinearLayout(activity);
        form.setOrientation(LinearLayout.VERTICAL);
        final android.app.Dialog[] holder = new android.app.Dialog[1];
        final EditText[] hpInput = new EditText[1];
        if (maxHp > 0) {
            form.addView(Ui.text(activity,
                    "Текущее здоровье: " + hp + "/" + maxHp + " HP",
                    13.0f, Ui.INK_SOFT));
            EditText input = dialogInput("Количество HP", true);
            hpInput[0] = input;
            form.addView(input, Ui.margins(activity, -1, -2,
                    0.0f, 8.0f, 0.0f, 8.0f));
            LinearLayout actions = new LinearLayout(activity);
            actions.setOrientation(LinearLayout.HORIZONTAL);
            form.addView(actions, new LayoutParams(-1, -2));
            TextView damage = Ui.button(activity, "Урон", true, true, "swords");
            damage.setOnClickListener(new OnClickListener() {
                @Override
                public void onClick(View view) {
                    applyHp(holder[0], hpInput[0], sceneId, index, false);
                }
            });
            actions.addView(damage, new LayoutParams(0, -2, 1.0f));
            TextView heal = Ui.button(activity, "Лечение", false, true, "heart");
            heal.setOnClickListener(new OnClickListener() {
                @Override
                public void onClick(View view) {
                    applyHp(holder[0], hpInput[0], sceneId, index, true);
                }
            });
            actions.addView(heal, Ui.margins(activity, 0, -2,
                    8.0f, 0.0f, 0.0f, 0.0f));
            ((LinearLayout.LayoutParams) heal.getLayoutParams()).weight = 1.0f;
        } else {
            form.addView(Ui.text(activity, "Здоровье ещё загружается",
                    13.0f, Ui.INK_SOFT));
        }
        if (includeInitiative) {
            form.addView(Ui.text(activity, "Инициатива (0–99)",
                    12.5f, Ui.INK_SOFT), Ui.margins(activity, -1, -2,
                    0.0f, 10.0f, 0.0f, 4.0f));
            final EditText initInput = dialogInput("Инициатива", true);
            initInput.setFilters(new InputFilter[]{
                    new InputFilter.LengthFilter(2)});
            initInput.setText(String.valueOf(Math.max(0,
                    Math.min(Store.MAX_INITIATIVE, creature.initiative))));
            form.addView(initInput, new LayoutParams(-1, -2));
            TextView applyInitiative = Ui.button(activity,
                    "Применить инициативу", false, true, "check");
            applyInitiative.setOnClickListener(new OnClickListener() {
                @Override
                public void onClick(View view) {
                    String raw = initInput.getText().toString().trim();
                    int value = -1;
                    if (raw.matches("\\d+")) {
                        try {
                            value = Integer.parseInt(raw);
                        } catch (Exception ignored) {
                            value = -1;
                        }
                    }
                    if (value < 0 || value > Store.MAX_INITIATIVE) {
                        initInput.setError("Введите число от 0 до 99");
                        return;
                    }
                    if (store.setSceneCreatureInitiativeById(
                            sceneId, creature.id, value)) {
                        if (holder[0] != null) {
                            holder[0].dismiss();
                        }
                        openScene(sceneId);
                    }
                }
            });
            form.addView(applyInitiative, Ui.margins(activity, -1, -2,
                    0.0f, 6.0f, 0.0f, 0.0f));
        }
        holder[0] = BookDialog.custom(activity,
                includeInitiative ? "Здоровье и инициатива"
                        : "Изменить здоровье",
                form, null);
    }

    private void applyHp(android.app.Dialog dialog, EditText input, String sceneId,
                         int index, boolean heal) {
        String raw = input.getText().toString().trim();
        if (raw.isEmpty() || !raw.matches("\\d+")) {
            input.setError("Введите целое число");
            return;
        }
        int amount;
        try {
            amount = Integer.parseInt(raw);
        } catch (NumberFormatException e) {
            input.setError("Введите целое число");
            return;
        }
        Store.Scene scene = store.getScene(sceneId);
        if (scene == null || index < 0 || index >= scene.creatures.size()) {
            dialog.dismiss();
            return;
        }
        Store.SceneCreature creature = scene.creatures.get(index);
        if (creature.maxHp <= 0) {
            dialog.dismiss();
            return;
        }
        int value = heal
                ? Math.min(creature.maxHp, creature.hp + amount)
                : Math.max(0, creature.hp - amount);
        store.setSceneCreatureHp(sceneId, index, value);
        dialog.dismiss();
        openScene(sceneId);
    }

    private void deleteParticipant(String sceneId, int index) {
        if (store.deleteSceneCreature(sceneId, index)) {
            openScene(sceneId);
        }
    }

    public boolean isShowingScene(String sceneId) {
        return sceneId != null && sceneId.equals(currentSceneId);
    }

    public boolean handleBack() {
        if (!currentSceneId.isEmpty()) {
            showMain();
            return true;
        }
        if (scenesOpened) {
            showTools();
            return true;
        }
        return false;
    }
}
