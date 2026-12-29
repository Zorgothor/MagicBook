package com.magicbook.app.ui;

import android.app.Activity;
import android.content.res.ColorStateList;
import android.text.TextUtils;
import android.view.Gravity;
import android.view.View;
import android.widget.CheckBox;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

/** Кнопка выпадающего фильтра с множественным выбором. */
public final class FilterButton extends TextView {
    private static final String ALL_TEXT = "Все";

    private final Activity activity;
    private final String title;
    private final Runnable onChange;
    private final Set<String> selected = new HashSet<>();
    private List<String> values = new ArrayList<>();
    private List<String> labels = new ArrayList<>();

    public FilterButton(Activity activity, String title, Runnable onChange) {
        super(activity);
        this.activity = activity;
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

    public Set<String> selectedValues() {
        return selected;
    }

    public void setOptions(List<String> newValues, List<String> newLabels) {
        values = new ArrayList<>(newValues);
        labels = new ArrayList<>(newLabels);
        selected.retainAll(values);
        setEnabled(!values.isEmpty());
        updateText();
    }

    public void setSelected(List<String> newValues) {
        selected.clear();
        if (newValues != null) {
            for (String value : newValues) {
                if (values.contains(value)) {
                    selected.add(value);
                }
            }
        }
        updateText();
    }

    public void clear(boolean notify) {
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
            setText(label.length() > 12
                    ? label.substring(0, 11) + "…" : label);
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
        holder[0] = BookDialog.custom(activity, title, content, null, footer);
    }
}
