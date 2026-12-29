package com.magicbook.app.ui;

import com.magicbook.app.Dice;

import com.magicbook.app.Run;

import com.magicbook.app.MainActivity$$ExternalSyntheticLambda33;
import com.magicbook.app.MainActivity;

import com.magicbook.app.data.Store;

import android.app.Activity;
import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.DashPathEffect;
import android.graphics.Paint;
import android.graphics.drawable.GradientDrawable;
import android.text.SpannableStringBuilder;
import android.text.Spanned;
import android.text.TextPaint;
import android.text.method.LinkMovementMethod;
import android.text.style.ClickableSpan;
import android.text.style.ReplacementSpan;
import android.text.style.RelativeSizeSpan;
import android.text.style.StyleSpan;
import android.text.style.SuperscriptSpan;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewConfiguration;
import android.view.ViewGroup;
import android.view.animation.DecelerateInterpolator;
import android.widget.FrameLayout;
import android.widget.HorizontalScrollView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import com.magicbook.app.DescriptionBlock;
import java.util.ArrayList;
import java.util.Collection;
import java.util.Collections;
import java.util.List;

/* loaded from: classes2.dex */
public class SpellSheet {
    private final Activity activity;
    private final LinearLayout bodyView;
    private final View dim;
    private final LinearLayout footer;
    private CreatureListener onCreature;
    private BestiaryListener onBestiary;
    private SpellListener onSpell;
    private ItemListener onItem;
    private Runnable onDismiss;
    private final FrameLayout overlay;
    private final DragSheet panel;
    private final ScrollView scroll;
    private final int sheetHeight;
    private final TextView titleView;
    private boolean showing = true;
    private boolean removed = false;
    private List<DescriptionBlock> blocks = Collections.emptyList();

    public interface CreatureListener {
        void onCreature(String str);
    }

    public interface BestiaryListener {
        void onBestiary(String href);
    }

    public interface SpellListener {
        void onSpell(String path, String name);
    }

    public interface ItemListener {
        void onItem(String path);
    }

    public SpellSheet(Activity activity, String title, List<DescriptionBlock> blocks) {
        this.activity = activity;
        int screenHeight = activity.getResources().getDisplayMetrics().heightPixels;
        this.sheetHeight = Math.max(Ui.dp(activity, 340.0f), Math.round(screenHeight * 0.8f));
        this.overlay = new FrameLayout(activity);
        this.overlay.setLayoutParams(new FrameLayout.LayoutParams(-1, -1));
        this.dim = new View(activity);
        this.dim.setBackgroundColor(Color.parseColor("#a6000000"));
        this.dim.setOnClickListener(new View.OnClickListener() { // from class: com.magicbook.app.SpellSheet$$ExternalSyntheticLambda3
            @Override // android.view.View.OnClickListener
            public final void onClick(View view) {
                SpellSheet.this.lambda$new$0(view);
            }
        });
        this.overlay.addView(this.dim, new FrameLayout.LayoutParams(-1, -1));
        this.panel = new DragSheet(activity);
        this.panel.setOrientation(1);
        this.panel.setClickable(true);
        this.panel.setDismissRequest(new MainActivity$$ExternalSyntheticLambda33(this));
        GradientDrawable background = new GradientDrawable(
                GradientDrawable.Orientation.TOP_BOTTOM,
                new int[]{Ui.PAGE_LIGHT, Ui.PAGE});
        float radius = Ui.dp(activity, 18.0f);
        background.setCornerRadii(new float[]{radius, radius, radius, radius, 0.0f, 0.0f, 0.0f, 0.0f});
        background.setStroke(Ui.dp(activity, 1.0f), Ui.GOLD_DARK);
        this.panel.setBackground(background);
        this.panel.setElevation(Ui.dp(activity, 16.0f));
        FrameLayout.LayoutParams panelParams = new FrameLayout.LayoutParams(-1, this.sheetHeight, 80);
        this.panel.setLayoutParams(panelParams);
        FrameLayout handleBox = new FrameLayout(activity);
        this.panel.addView(handleBox, new LinearLayout.LayoutParams(-1, Ui.dp(activity, 24.0f)));
        View handle = new View(activity);
        handle.setBackground(Ui.rounded(Ui.GOLD_DARK, 0, 0, Ui.dp(activity, 2.0f)));
        FrameLayout.LayoutParams handleParams = new FrameLayout.LayoutParams(Ui.dp(activity, 42.0f), Ui.dp(activity, 4.0f), 17);
        handleBox.addView(handle, handleParams);
        LinearLayout titleRow = new LinearLayout(activity);
        titleRow.setOrientation(0);
        titleRow.setGravity(16);
        titleRow.setPadding(Ui.dp(activity, 18.0f), 0, Ui.dp(activity, 8.0f), Ui.dp(activity, 4.0f));
        this.titleView = Ui.title(activity, title, 22.0f, Ui.ACCENT_DARK);
        this.titleView.setMaxLines(2);
        titleRow.addView(this.titleView, new LinearLayout.LayoutParams(0, -2, 1.0f));
        TextView close = Ui.iconButton(activity, "×", "close", Ui.ACCENT,
                20.0f, 44.0f, Ui.PAGE_ALT, Ui.PAGE_DEEP, Ui.GOLD_DARK);
        close.setContentDescription("Закрыть");
        close.setOnClickListener(new View.OnClickListener() { // from class: com.magicbook.app.SpellSheet$$ExternalSyntheticLambda4
            @Override // android.view.View.OnClickListener
            public final void onClick(View view) {
                SpellSheet.this.lambda$new$1(view);
            }
        });
        titleRow.addView(close, new LinearLayout.LayoutParams(-2, -2));
        this.panel.addView(titleRow, new LinearLayout.LayoutParams(-1, -2));
        this.panel.addView(Ui.divider(activity), new LinearLayout.LayoutParams(-1, Math.max(1, Ui.dp(activity, 1.0f))));
        this.scroll = new ScrollView(activity);
        this.scroll.setFillViewport(true);
        this.scroll.setVerticalScrollBarEnabled(false);
        this.panel.addView(this.scroll, new LinearLayout.LayoutParams(-1, 0, 1.0f));
        this.bodyView = new LinearLayout(activity);
        this.bodyView.setOrientation(1);
        this.bodyView.setPadding(Ui.dp(activity, 18.0f), Ui.dp(activity, 10.0f), Ui.dp(activity, 18.0f), Ui.dp(activity, 14.0f));
        this.scroll.addView(this.bodyView, new FrameLayout.LayoutParams(-1, -2));
        setBlocks(blocks);
        this.footer = new LinearLayout(activity);
        this.footer.setOrientation(0);
        this.footer.setGravity(8388629);
        this.footer.setPadding(Ui.dp(activity, 14.0f), Ui.dp(activity, 10.0f), Ui.dp(activity, 14.0f), Ui.dp(activity, 14.0f));
        this.panel.addView(Ui.divider(activity), new LinearLayout.LayoutParams(-1, Math.max(1, Ui.dp(activity, 1.0f))));
        this.panel.addView(this.footer, new LinearLayout.LayoutParams(-1, -2));
        this.panel.attachScroll(this.scroll, this.dim);
        this.overlay.addView(this.panel, panelParams);
        activity.getWindow().setSoftInputMode(16);
    }

    /* JADX INFO: Access modifiers changed from: private */
    public /* synthetic */ void lambda$new$0(View v) {
        dismiss();
    }

    /* JADX INFO: Access modifiers changed from: private */
    public /* synthetic */ void lambda$new$1(View v) {
        dismiss();
    }

    public TextView addButton(String label, boolean primary, boolean danger,
                              final Runnable action) {
        TextView button = danger
                ? Ui.dangerButton(this.activity, label, true,
                        label.startsWith("Удалить") ? "trash" : null)
                : Ui.button(this.activity, label, primary, true,
                        primary && label.startsWith("Добавить") ? "plus" : null);
        LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(-2, -2);
        params.setMargins(Ui.dp(this.activity, 8.0f), 0, 0, 0);
        button.setLayoutParams(params);
        button.setOnClickListener(new View.OnClickListener() { // from class: com.magicbook.app.SpellSheet$$ExternalSyntheticLambda0
            @Override // android.view.View.OnClickListener
            public final void onClick(View view) {
                action.run();
            }
        });
        this.footer.addView(button);
        return button;
    }

    public void clearButtons() {
        this.footer.removeAllViews();
    }

    public void addStatus(String label) {
        TextView view = Ui.text(this.activity, label, 12.5f, Ui.INK_SOFT);
        view.setGravity(16);
        view.setPadding(Ui.dp(this.activity, 8.0f), Ui.dp(this.activity, 8.0f), Ui.dp(this.activity, 8.0f), Ui.dp(this.activity, 8.0f));
        LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(-2, -2);
        params.setMargins(Ui.dp(this.activity, 8.0f), 0, 0, 0);
        this.footer.addView(view, params);
    }

    public void setBlocks(List<DescriptionBlock> blocks) {
        this.blocks = blocks == null ? Collections.emptyList() : blocks;
        this.bodyView.removeAllViews();
        String previous = null;
        for (DescriptionBlock block : this.blocks) {
            if (block != null) {
                if (DescriptionBlock.PARAM.equals(previous) && !DescriptionBlock.PARAM.equals(block.type)) {
                    addSpacer(14);
                }
                addBlock(block);
                previous = block.type;
            }
        }
        this.scroll.scrollTo(0, 0);
    }

    public void setBody(String text) {
        setBlocks(DescriptionBlock.plainBlocks(text));
    }

    public String getBody() {
        return DescriptionBlock.toPlainText(this.blocks);
    }

    public List<DescriptionBlock> getBlocks() {
        return new ArrayList(this.blocks);
    }

    public boolean isShowing() {
        return this.showing && !this.removed;
    }

    public void setOnDismiss(Runnable callback) {
        this.onDismiss = callback;
    }

    public void setTitle(String title) {
        this.titleView.setText(title == null ? "" : title);
    }

    public String getTitleText() {
        return this.titleView.getText().toString();
    }

    public void setOnCreature(CreatureListener listener) {
        this.onCreature = listener;
    }

    public void setOnBestiary(BestiaryListener listener) {
        this.onBestiary = listener;
    }

    public void setOnSpell(SpellListener listener) {
        this.onSpell = listener;
    }

    public void setOnItem(ItemListener listener) {
        this.onItem = listener;
    }

    public void show() {
        if (this.footer.getChildCount() == 0) {
            this.footer.setVisibility(8);
        }
        FrameLayout content = (FrameLayout) this.activity.findViewById(android.R.id.content);
        content.addView(this.overlay);
        this.dim.setAlpha(0.0f);
        this.panel.setTranslationY(this.sheetHeight);
        this.overlay.post(new Runnable() { // from class: com.magicbook.app.SpellSheet$$ExternalSyntheticLambda1
            @Override // java.lang.Runnable
            public final void run() {
                SpellSheet.this.lambda$show$3();
            }
        });
    }

    /* JADX INFO: Access modifiers changed from: private */
    public /* synthetic */ void lambda$show$3() {
        if (!this.showing) {
            return;
        }
        if (!Motion.enabled(this.activity)) {
            this.dim.setAlpha(1.0f);
            this.panel.setTranslationY(0.0f);
            return;
        }
        this.dim.animate().alpha(1.0f).setDuration(Motion.MODAL_DURATION).start();
        this.panel.animate().translationY(0.0f)
                .setDuration(Motion.MODAL_DURATION + 10)
                .setInterpolator(new DecelerateInterpolator()).start();
    }

    public void dismiss() {
        if (!this.showing || this.removed) {
            return;
        }
        this.showing = false;
        if (!Motion.enabled(this.activity)) {
            remove();
            return;
        }
        this.panel.animate().translationY(this.sheetHeight)
                .setDuration(Motion.PANEL_DURATION + 10)
                .setInterpolator(new DecelerateInterpolator()).start();
        this.dim.animate().alpha(0.0f).setDuration(Motion.PANEL_DURATION)
                .withEndAction(new Runnable() { // from class: com.magicbook.app.SpellSheet$$ExternalSyntheticLambda2
            @Override // java.lang.Runnable
            public final void run() {
                SpellSheet.this.remove();
            }
        }).start();
    }

    /* JADX INFO: Access modifiers changed from: private */
    public void remove() {
        if (this.removed) {
            return;
        }
        this.removed = true;
        ViewGroup parent = (ViewGroup) this.overlay.getParent();
        if (parent != null) {
            parent.removeView(this.overlay);
        }
        if (this.onDismiss != null) {
            this.onDismiss.run();
        }
    }

    /* JADX WARN: Can't fix incorrect switch cases order, some code will duplicate */
    private void addBlock(DescriptionBlock block) {
        char c;
        String str = block.type;
        switch (str.hashCode()) {
            case 104:
                if (str.equals(DescriptionBlock.HEADING)) {
                    c = 3;
                    break;
                }
                c = 65535;
                break;
            case 112:
                if (str.equals(DescriptionBlock.PARAGRAPH)) {
                    c = 2;
                    break;
                }
                c = 65535;
                break;
            case 3198432:
                if (str.equals(DescriptionBlock.HEAD)) {
                    c = 0;
                    break;
                }
                c = 65535;
                break;
            case 3322014:
                if (str.equals(DescriptionBlock.LIST)) {
                    c = 4;
                    break;
                }
                c = 65535;
                break;
            case 106436749:
                if (str.equals(DescriptionBlock.PARAM)) {
                    c = 1;
                    break;
                }
                c = 65535;
                break;
            case 110115790:
                if (str.equals(DescriptionBlock.TABLE)) {
                    c = 5;
                    break;
                }
                c = 65535;
                break;
            default:
                c = 65535;
                break;
        }
        switch (c) {
            case 0:
                TextView view = styledText(block.runs, 13.0f, Ui.INK_SOFT, 2);
                addView(view, 0, 0, 0, 8);
                break;
            case 1:
                List<Run> runs = new ArrayList<>();
                if (block.label != null) {
                    runs.addAll(block.label);
                }
                if (block.label != null && !block.label.isEmpty() && block.value != null && !block.value.isEmpty()) {
                    runs.add(new Run(" "));
                }
                if (block.value != null) {
                    runs.addAll(block.value);
                }
                TextView view2 = styledText(runs, 15.0f, Ui.INK, 0);
                addView(view2, 0, 0, 0, 2);
                break;
            case Store.SAVE_VERSION /* 2 */:
                TextView view3 = styledText(block.runs, 15.0f, Ui.INK, 0);
                addView(view3, 0, 0, 0, 10);
                break;
            case 3:
                TextView view4 = Ui.bold(this.activity, block.text == null ? "" : block.text, 18.0f, Ui.ACCENT_DARK);
                view4.setLineSpacing(Ui.dp(this.activity, 3.0f), 1.0f);
                addView(view4, 0, 12, 0, 2);
                View headingRule = new View(this.activity);
                headingRule.setBackgroundColor(Ui.GOLD);
                LinearLayout.LayoutParams ruleParams =
                        new LinearLayout.LayoutParams(-1,
                                Math.max(1, Ui.dp(this.activity, 1.0f)));
                ruleParams.bottomMargin = Ui.dp(this.activity, 7.0f);
                this.bodyView.addView(headingRule, ruleParams);
                break;
            case 4:
                if (block.items != null) {
                    for (Collection<? extends Run> item : block.items) {
                        List<Run> runs2 = new ArrayList<>();
                        runs2.add(new Run("•   "));
                        if (item != null) {
                            runs2.addAll(item);
                        }
                        TextView view5 = styledText(runs2, 15.0f, Ui.INK, 0);
                        addView(view5, 12, 0, 0, 5);
                    }
                    break;
                }
                break;
            case 5:
                addTable(block);
                break;
        }
    }

    private TextView styledText(List<Run> runs, float size, int color, int baseStyle) {
        TextView view = Ui.text(this.activity, "", size, color);
        view.setTypeface(Ui.serif(), baseStyle);
        view.setLineSpacing(Ui.dp(this.activity, 4.0f), 1.0f);
        CharSequence text = buildSpans(runs, baseStyle);
        view.setText(text);
        if ((text instanceof Spanned) && ((ClickableSpan[]) ((Spanned) text).getSpans(0, text.length(), ClickableSpan.class)).length > 0) {
            view.setMovementMethod(LinkMovementMethod.getInstance());
            view.setHighlightColor(0);
        }
        return view;
    }

    private CharSequence buildSpans(List<Run> runs, int baseStyle) {
        SpannableStringBuilder builder = new SpannableStringBuilder();
        if (runs != null) {
            for (Run run : Dice.diceRuns(runs)) {
                if (run != null && run.text != null && !run.text.isEmpty()) {
                    int start = builder.length();
                    builder.append((CharSequence) run.text);
                    int end = builder.length();
                    if (end > start) {
                        if (run.bold) {
                            builder.setSpan(new StyleSpan(1), start, end, 33);
                        }
                        if (run.italic) {
                            builder.setSpan(new StyleSpan(2), start, end, 33);
                        }
                        if (run.sup) {
                            builder.setSpan(new SuperscriptSpan(), start, end, 33);
                            builder.setSpan(new RelativeSizeSpan(0.75f), start, end, 33);
                        }
                        if (run.creature != null && !run.creature.isEmpty()) {
                            final String path = run.creature;
                            builder.setSpan(new ClickableSpan() { // from class: com.magicbook.app.SpellSheet.1
                                @Override // android.text.style.ClickableSpan
                                public void onClick(View widget) {
                                    if (SpellSheet.this.onCreature != null) {
                                        SpellSheet.this.onCreature.onCreature(path);
                                    }
                                }

                                @Override // android.text.style.ClickableSpan, android.text.style.CharacterStyle
                                public void updateDrawState(TextPaint ds) {
                                    super.updateDrawState(ds);
                                    ds.setColor(Ui.ACCENT);
                                    ds.setUnderlineText(true);
                                }
                            }, start, end, 33);
                        }
                        if (run.spell != null && !run.spell.isEmpty()) {
                            final String path = run.spell;
                            final String name = run.text;
                            builder.setSpan(new ClickableSpan() {
                                @Override
                                public void onClick(View widget) {
                                    if (SpellSheet.this.onSpell != null) {
                                        SpellSheet.this.onSpell.onSpell(path, name);
                                    }
                                }

                                @Override
                                public void updateDrawState(TextPaint ds) {
                                    super.updateDrawState(ds);
                                    ds.setColor(Ui.ACCENT);
                                    ds.setUnderlineText(true);
                                }
                            }, start, end, 33);
                        }
                        if (run.item != null && !run.item.isEmpty()
                                && SpellSheet.this.onItem != null) {
                            final String path = run.item;
                            builder.setSpan(new ClickableSpan() {
                                @Override
                                public void onClick(View widget) {
                                    if (SpellSheet.this.onItem != null) {
                                        SpellSheet.this.onItem.onItem(path);
                                    }
                                }

                                @Override
                                public void updateDrawState(TextPaint ds) {
                                    super.updateDrawState(ds);
                                    ds.setColor(Ui.ACCENT);
                                    ds.setUnderlineText(true);
                                }
                            }, start, end, 33);
                        }
                        if (run.bestiary != null && !run.bestiary.isEmpty()) {
                            final String href = run.bestiary;
                            builder.setSpan(new ClickableSpan() {
                                @Override
                                public void onClick(View widget) {
                                    if (SpellSheet.this.onBestiary != null) {
                                        SpellSheet.this.onBestiary.onBestiary(href);
                                    }
                                }

                                @Override
                                public void updateDrawState(TextPaint ds) {
                                    super.updateDrawState(ds);
                                    ds.setColor(Ui.ACCENT);
                                    ds.setUnderlineText(true);
                                }
                            }, start, end, 33);
                        }
                        if (run.dice != null) {
                            builder.setSpan(new DiceClickSpan(builder,
                                    run.dice), start, end, 33);
                            builder.setSpan(new DottedUnderlineSpan(
                                    activity.getResources().getDisplayMetrics()
                                            .density), start, end, 33);
                        }
                    }
                }
            }
        }
        if (baseStyle != 0 && builder.length() > 0) {
            builder.setSpan(new StyleSpan(baseStyle), 0, builder.length(), 33);
        }
        return builder;
    }

    private void addView(View view, int leftDp, int topDp, int rightDp, int bottomDp) {
        LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(-1, -2);
        params.setMargins(Ui.dp(this.activity, leftDp), Ui.dp(this.activity, topDp), Ui.dp(this.activity, rightDp), Ui.dp(this.activity, bottomDp));
        this.bodyView.addView(view, params);
    }

    private void addSpacer(int dp) {
        View spacer = new View(this.activity);
        this.bodyView.addView(spacer, new LinearLayout.LayoutParams(-1, Ui.dp(this.activity, dp)));
    }

    private void addTable(DescriptionBlock block) {
        if (block.rows == null || block.rows.isEmpty()) {
            return;
        }
        int columns = 0;
        for (List<String> row : block.rows) {
            if (row != null) {
                columns = Math.max(columns, row.size());
            }
        }
        if (columns == 0) {
            return;
        }
        int minCellWidth = Ui.dp(this.activity, 44.0f);
        int maxCellWidth = Ui.dp(this.activity, 240.0f);
        int dividerWidth = Math.max(1, Ui.dp(this.activity, 1.0f));
        int[] widths = new int[columns];
        for (int column = 0; column < columns; column++) {
            widths[column] = minCellWidth;
        }
        List<List<TextView>> cellRows = new ArrayList<>();
        for (int rowIndex = 0; rowIndex < block.rows.size(); rowIndex++) {
            List<String> source = block.rows.get(rowIndex);
            boolean headerRow = block.header && rowIndex == 0;
            List<TextView> rowViews = new ArrayList<>();
            for (int column = 0; column < columns; column++) {
                String value = source != null && column < source.size()
                        ? source.get(column) : "";
                TextView cell = Ui.text(this.activity, "", 13.5f,
                        headerRow ? Ui.SELECT_FG : Ui.INK);
                cell.setTypeface(headerRow ? Ui.serifBold() : Ui.serif(), 0);
                cell.setGravity(16);
                List<Run> cellRuns = new ArrayList<>();
                cellRuns.add(new Run(value));
                CharSequence cellText = buildSpans(cellRuns,
                        headerRow ? 1 : 0);
                cell.setText(cellText);
                if (cellText instanceof Spanned) {
                    cell.setMovementMethod(LinkMovementMethod.getInstance());
                    cell.setHighlightColor(0);
                }
                cell.setPadding(Ui.dp(this.activity, 8.0f),
                        Ui.dp(this.activity, 7.0f),
                        Ui.dp(this.activity, 8.0f),
                        Ui.dp(this.activity, 7.0f));
                cell.setMaxWidth(maxCellWidth);
                cell.measure(View.MeasureSpec.makeMeasureSpec(maxCellWidth,
                                View.MeasureSpec.AT_MOST),
                        View.MeasureSpec.makeMeasureSpec(0,
                                View.MeasureSpec.UNSPECIFIED));
                int desired = Math.max(minCellWidth,
                        Math.min(maxCellWidth, cell.getMeasuredWidth()));
                if (desired > widths[column]) {
                    widths[column] = desired;
                }
                rowViews.add(cell);
            }
            cellRows.add(rowViews);
        }
        int totalWidth = dividerWidth * Math.max(0, columns - 1);
        for (int width : widths) {
            totalWidth += width;
        }
        LinearLayout table = new LinearLayout(this.activity);
        table.setOrientation(LinearLayout.VERTICAL);
        GradientDrawable background = new GradientDrawable();
        background.setColor(Ui.PAGE_LIGHT);
        background.setCornerRadius(Ui.dp(this.activity, 3.0f));
        background.setStroke(Math.max(1, Ui.dp(this.activity, 1.0f)),
                Ui.GOLD_DARK);
        table.setBackground(background);
        table.setClipToOutline(true);
        for (int rowIndex = 0; rowIndex < block.rows.size(); rowIndex++) {
            boolean headerRow = block.header && rowIndex == 0;
            TableRowLayout tableRow = new TableRowLayout(this.activity);
            tableRow.setBackgroundColor(headerRow ? Ui.ACCENT_DARK
                    : (rowIndex % 2 == 0 ? Ui.PAGE_LIGHT : Ui.PAGE_ALT));
            List<TextView> rowViews = cellRows.get(rowIndex);
            for (int column = 0; column < columns; column++) {
                tableRow.addView(rowViews.get(column),
                        new LinearLayout.LayoutParams(widths[column], -2));
                if (column < columns - 1) {
                    View divider = new View(this.activity);
                    divider.setBackgroundColor(Ui.GOLD_DARK);
                    tableRow.addView(divider, new LinearLayout.LayoutParams(
                            dividerWidth, dividerWidth));
                }
            }
            table.addView(tableRow, new LinearLayout.LayoutParams(
                    totalWidth, -2));
            if (rowIndex < block.rows.size() - 1) {
                View divider = new View(this.activity);
                divider.setBackgroundColor(Ui.GOLD_DARK);
                table.addView(divider, new LinearLayout.LayoutParams(
                        totalWidth, Math.max(1,
                                Ui.dp(this.activity, 1.0f))));
            }
        }
        HorizontalScrollView scroller = new HorizontalScrollView(this.activity);
        scroller.setFillViewport(false);
        scroller.setHorizontalScrollBarEnabled(true);
        scroller.setScrollbarFadingEnabled(false);
        scroller.setOverScrollMode(View.OVER_SCROLL_IF_CONTENT_SCROLLS);
        scroller.addView(table, new FrameLayout.LayoutParams(totalWidth, -2));
        LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(-1, -2);
        params.setMargins(0, Ui.dp(this.activity, 2.0f), 0,
                Ui.dp(this.activity, 12.0f));
        this.bodyView.addView(scroller, params);
    }

    private final class DiceClickSpan extends ClickableSpan {
        private final SpannableStringBuilder builder;
        private final Dice dice;
        private Object resultSpan;

        DiceClickSpan(SpannableStringBuilder builder,
                      Dice dice) {
            this.builder = builder;
            this.dice = dice;
        }

        @Override
        public void onClick(View widget) {
            if (resultSpan != null) {
                int previousStart = builder.getSpanStart(resultSpan);
                if (previousStart >= 0) {
                    builder.delete(previousStart,
                            builder.getSpanEnd(resultSpan));
                }
            }
            int end = builder.getSpanEnd(this);
            Dice.DiceRoll rolled =
                    Dice.rollDiceResult(dice);
            String result = " (=" + rolled.total
                    + (rolled.critical ? " крит!" : "") + ")";
            builder.insert(end, result);
            Object marker = new Object();
            builder.setSpan(marker, end, end + result.length(), 33);
            resultSpan = marker;
            if (widget instanceof TextView) {
                TextView view = (TextView) widget;
                view.setText(builder);
                view.setMovementMethod(LinkMovementMethod.getInstance());
                view.setHighlightColor(0);
            }
        }

        @Override
        public void updateDrawState(TextPaint ds) {
            ds.setColor(Ui.ACCENT);
            ds.setUnderlineText(false);
        }
    }

    private static final class DottedUnderlineSpan extends ReplacementSpan {
        private final float density;

        DottedUnderlineSpan(float density) {
            this.density = density;
        }

        @Override
        public int getSize(Paint paint, CharSequence text, int start,
                           int end, Paint.FontMetricsInt metrics) {
            return (int) Math.ceil(paint.measureText(text, start, end));
        }

        @Override
        public void draw(Canvas canvas, CharSequence text, int start,
                         int end, float x, int top, int y, int bottom,
                         Paint paint) {
            canvas.drawText(text, start, end, x, y, paint);
            Paint line = new Paint(paint);
            line.setColor(Ui.ACCENT);
            line.setStyle(Paint.Style.STROKE);
            line.setStrokeWidth(Math.max(1.0f, density));
            line.setPathEffect(new DashPathEffect(new float[]{
                    density * 1.5f, density * 1.5f}, 0.0f));
            float baseline = y + density * 2.0f;
            canvas.drawLine(x, baseline,
                    x + paint.measureText(text, start, end), baseline, line);
        }
    }

    static class TableRowLayout extends LinearLayout {
        TableRowLayout(Context context) {
            super(context);
            setOrientation(0);
        }

        @Override // android.widget.LinearLayout, android.view.View
        protected void onMeasure(int widthMeasureSpec, int heightMeasureSpec) {
            super.onMeasure(widthMeasureSpec, heightMeasureSpec);
            int maxHeight = 0;
            for (int i = 0; i < getChildCount(); i++) {
                View child = getChildAt(i);
                if (child.getVisibility() != 8) {
                    maxHeight = Math.max(maxHeight, child.getMeasuredHeight());
                }
            }
            if (maxHeight <= 0) {
                return;
            }
            boolean changed = false;
            for (int i2 = 0; i2 < getChildCount(); i2++) {
                View child2 = getChildAt(i2);
                if (child2.getVisibility() != 8 && child2.getMeasuredHeight() != maxHeight) {
                    child2.measure(View.MeasureSpec.makeMeasureSpec(child2.getMeasuredWidth(), 1073741824), View.MeasureSpec.makeMeasureSpec(maxHeight, 1073741824));
                    changed = true;
                }
            }
            if (changed) {
                setMeasuredDimension(getMeasuredWidth(), maxHeight);
            }
        }

        @Override // android.widget.LinearLayout, android.view.ViewGroup, android.view.View
        protected void onLayout(boolean changed, int left, int top, int right, int bottom) {
            int innerTop = getPaddingTop();
            int height = ((bottom - top) - getPaddingTop()) - getPaddingBottom();
            if (height < 0) {
                height = 0;
            }
            int x = getPaddingLeft();
            for (int i = 0; i < getChildCount(); i++) {
                View child = getChildAt(i);
                if (child.getVisibility() != 8) {
                    int width = child.getMeasuredWidth();
                    child.layout(x, innerTop, x + width, innerTop + height);
                    x += width;
                }
            }
        }
    }

    static class DragSheet extends LinearLayout {
        private View dimView;
        private Runnable dismissRequest;
        private float downX;
        private float downY;
        private ScrollView scrollView;
        private final int touchSlop;

        DragSheet(Activity context) {
            super(context);
            this.touchSlop = ViewConfiguration.get(context).getScaledTouchSlop();
        }

        void attachScroll(ScrollView scroll, View dim) {
            this.scrollView = scroll;
            this.dimView = dim;
        }

        void setDismissRequest(Runnable request) {
            this.dismissRequest = request;
        }

        /* JADX WARN: Can't fix incorrect switch cases order, some code will duplicate */
        /* JADX WARN: Removed duplicated region for block: B:17:0x0047 A[RETURN] */
        @Override // android.view.ViewGroup
        /*
            Code decompiled incorrectly, please refer to instructions dump.
            To view partially-correct add '--show-bad-code' argument
        */
        public boolean onInterceptTouchEvent(android.view.MotionEvent r7) {
            /*
                r6 = this;
                int r0 = r7.getActionMasked()
                r1 = 0
                switch(r0) {
                    case 0: goto L3a;
                    case 1: goto L8;
                    case 2: goto L9;
                    default: goto L8;
                }
            L8:
                goto L47
            L9:
                float r0 = r7.getRawY()
                float r2 = r6.downY
                float r0 = r0 - r2
                float r2 = r7.getRawX()
                float r3 = r6.downX
                float r2 = r2 - r3
                float r2 = java.lang.Math.abs(r2)
                android.widget.ScrollView r3 = r6.scrollView
                r4 = 1
                if (r3 == 0) goto L2b
                android.widget.ScrollView r3 = r6.scrollView
                int r3 = r3.getScrollY()
                if (r3 > 0) goto L29
                goto L2b
            L29:
                r3 = r1
                goto L2c
            L2b:
                r3 = r4
            L2c:
                int r5 = r6.touchSlop
                float r5 = (float) r5
                int r5 = (r0 > r5 ? 1 : (r0 == r5 ? 0 : -1))
                if (r5 <= 0) goto L47
                int r5 = (r0 > r2 ? 1 : (r0 == r2 ? 0 : -1))
                if (r5 <= 0) goto L47
                if (r3 == 0) goto L47
                return r4
            L3a:
                float r0 = r7.getRawX()
                r6.downX = r0
                float r0 = r7.getRawY()
                r6.downY = r0
            L47:
                return r1
            */
            switch (r7.getActionMasked()) {
                case 0:
                    this.downX = r7.getRawX();
                    this.downY = r7.getRawY();
                    break;
                case 2:
                    float dy = r7.getRawY() - this.downY;
                    float dx = Math.abs(r7.getRawX() - this.downX);
                    boolean atTop = this.scrollView == null || this.scrollView.getScrollY() <= 0;
                    if (dy > this.touchSlop && dy > dx && atTop) {
                        return true;
                    }
                    break;
                default:
                    break;
            }
            return false;
        }

        @Override // android.view.View
        public boolean onTouchEvent(MotionEvent event) {
            switch (event.getActionMasked()) {
                case 1:
                case 3:
                    if (getTranslationY() > getHeight() * 0.22f) {
                        if (this.dismissRequest != null) {
                            this.dismissRequest.run();
                            break;
                        }
                    } else {
                        animate().translationY(0.0f).setDuration(180L).setInterpolator(new DecelerateInterpolator()).start();
                        if (this.dimView != null) {
                            this.dimView.animate().alpha(1.0f).setDuration(180L).start();
                            break;
                        }
                    }
                    break;
                case Store.SAVE_VERSION /* 2 */:
                    float offset = Math.max(0.0f, event.getRawY() - this.downY);
                    setTranslationY(offset);
                    if (this.dimView != null) {
                        float ratio = Math.max(0.0f, 1.0f - (offset / Math.max(1, getHeight())));
                        this.dimView.setAlpha(Math.max(0.12f, ratio));
                        break;
                    }
                    break;
            }
            return true;
        }
    }
}
