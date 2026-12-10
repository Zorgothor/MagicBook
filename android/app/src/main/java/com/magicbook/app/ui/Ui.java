package com.magicbook.app.ui;

import android.content.Context;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.Drawable;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.StateListDrawable;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.TextView;

/* loaded from: classes2.dex */
public final class Ui {
    public static final int COVER = Color.parseColor("#201811");
    public static final int COVER_DARK = Color.parseColor("#120d08");
    public static final int COVER_MID = Color.parseColor("#2b2118");
    public static final int COVER_LIGHT = Color.parseColor("#3a2c20");
    public static final int GOLD = Color.parseColor("#c9a45c");
    public static final int GOLD_LIGHT = Color.parseColor("#e7d09a");
    public static final int GOLD_DARK = Color.parseColor("#8c6b3a");
    public static final int PAGE = Color.parseColor("#efe2c6");
    public static final int PAGE_LIGHT = Color.parseColor("#f9f1de");
    public static final int PAGE_ALT = Color.parseColor("#f3e7cd");
    public static final int PAGE_DEEP = Color.parseColor("#e3cfa7");
    public static final int PAGE_EDGE = Color.parseColor("#d3ba8b");
    public static final int INK = Color.parseColor("#2b2016");
    public static final int INK_SOFT = Color.parseColor("#6f5a40");
    public static final int INK_FAINT = Color.parseColor("#937d60");
    public static final int ACCENT = Color.parseColor("#7c2a24");
    public static final int ACCENT_DARK = Color.parseColor("#521814");
    public static final int ACCENT_LIGHT = Color.parseColor("#a64a3b");
    public static final int SELECT_BG = Color.parseColor("#6d241f");
    public static final int SELECT_FG = Color.parseColor("#fbf1dc");
    public static final int MOSS = Color.parseColor("#516b45");
    public static final int DANGER = Color.parseColor("#8f2f26");
    public static final int WARNING = Color.parseColor("#a06a24");

    private static Typeface displayType;
    private static Typeface displayBoldType;
    private static Typeface displayItalicType;
    private static Typeface bodyType;
    private static Typeface bodyBoldType;
    private static Typeface bodyItalicType;

    private Ui() {
    }

    public static void init(Context context) {
        displayType = load(context, "fonts/Philosopher-Regular.ttf",
                Typeface.SERIF, Typeface.NORMAL);
        displayBoldType = load(context, "fonts/Philosopher-Bold.ttf",
                Typeface.SERIF, Typeface.BOLD);
        displayItalicType = load(context, "fonts/Philosopher-Italic.ttf",
                Typeface.SERIF, Typeface.ITALIC);
        bodyType = load(context, "fonts/PT_Serif-Web-Regular.ttf",
                Typeface.SERIF, Typeface.NORMAL);
        bodyBoldType = load(context, "fonts/PT_Serif-Web-Bold.ttf",
                Typeface.SERIF, Typeface.BOLD);
        bodyItalicType = load(context, "fonts/PT_Serif-Web-Italic.ttf",
                Typeface.SERIF, Typeface.ITALIC);
    }

    private static Typeface load(Context context, String asset,
                                 Typeface fallback, int style) {
        try {
            return Typeface.createFromAsset(context.getAssets(), asset);
        } catch (Exception e) {
            return Typeface.create(fallback, style);
        }
    }

    public static int dp(Context context, float value) {
        return Math.round(TypedValue.applyDimension(1, value,
                context.getResources().getDisplayMetrics()));
    }

    public static Typeface serif() {
        return bodyType != null ? bodyType : Typeface.create("serif", 0);
    }

    public static Typeface serifBold() {
        return bodyBoldType != null ? bodyBoldType
                : Typeface.create("serif", 1);
    }

    public static Typeface serifItalic() {
        return bodyItalicType != null ? bodyItalicType
                : Typeface.create("serif", 2);
    }

    public static Typeface display() {
        return displayType != null ? displayType
                : Typeface.create("serif", 0);
    }

    public static Typeface displayBold() {
        return displayBoldType != null ? displayBoldType
                : Typeface.create("serif", 1);
    }

    public static Typeface displayItalic() {
        return displayItalicType != null ? displayItalicType
                : Typeface.create("serif", 2);
    }

    public static TextView text(Context context, CharSequence value,
                                float sizeSp, int color) {
        TextView view = new TextView(context);
        view.setText(value);
        view.setTextSize(2, sizeSp);
        view.setTextColor(color);
        view.setTypeface(serif());
        view.setIncludeFontPadding(false);
        return view;
    }

    public static TextView bold(Context context, CharSequence value,
                                float sizeSp, int color) {
        TextView view = text(context, value, sizeSp, color);
        view.setTypeface(sizeSp >= 15.0f ? displayBold() : serifBold());
        return view;
    }

    public static TextView italic(Context context, CharSequence value,
                                  float sizeSp, int color) {
        TextView view = text(context, value, sizeSp, color);
        view.setTypeface(serifItalic());
        return view;
    }

    public static TextView title(Context context, CharSequence value,
                                 float sizeSp, int color) {
        TextView view = text(context, value, sizeSp, color);
        view.setTypeface(displayBold());
        return view;
    }

    public static TextView eyebrow(Context context, CharSequence value,
                                   int color) {
        TextView view = text(context, value, 9.5f, color);
        view.setTypeface(serifBold());
        view.setLetterSpacing(0.10f);
        view.setAllCaps(true);
        return view;
    }

    public static TextView pill(Context context, CharSequence value,
                                int textColor, int fill, int stroke) {
        TextView view = text(context, value, 11.0f, textColor);
        view.setTypeface(serifBold());
        view.setGravity(Gravity.CENTER);
        view.setPadding(dp(context, 9.0f), dp(context, 3.0f),
                dp(context, 9.0f), dp(context, 3.0f));
        view.setBackground(rounded(fill, stroke, dp(context, 1.0f),
                dp(context, 20.0f)));
        return view;
    }

    public static GradientDrawable rounded(int fill, int stroke,
                                           int strokeWidthPx, float radiusPx) {
        GradientDrawable drawable = new GradientDrawable();
        drawable.setShape(0);
        drawable.setColor(fill);
        if (strokeWidthPx > 0) {
            drawable.setStroke(strokeWidthPx, stroke);
        }
        drawable.setCornerRadius(radiusPx);
        return drawable;
    }

    public static GradientDrawable pageBackground() {
        return new GradientDrawable(
                GradientDrawable.Orientation.TOP_BOTTOM,
                new int[]{PAGE_LIGHT, PAGE});
    }

    public static StateListDrawable stateBg(Context context, int normal,
                                            int pressed, int stroke,
                                            float radiusDp) {
        StateListDrawable drawable = new StateListDrawable();
        drawable.addState(new int[]{android.R.attr.state_pressed},
                rounded(pressed, stroke, dp(context, 1.0f),
                        dp(context, radiusDp)));
        drawable.addState(new int[]{android.R.attr.state_focused},
                rounded(pressed, stroke, dp(context, 1.0f),
                        dp(context, radiusDp)));
        drawable.addState(new int[0],
                rounded(normal, stroke, dp(context, 1.0f),
                        dp(context, radiusDp)));
        return drawable;
    }

    public static Drawable icon(Context context, String name, float sizeDp,
                                int color) {
        return new IconDrawable(name, dp(context, sizeDp), color);
    }

    public static void setIcon(TextView view, String name, float sizeDp,
                               int color) {
        Drawable drawable = icon(view.getContext(), name, sizeDp, color);
        view.setCompoundDrawablesRelativeWithIntrinsicBounds(
                drawable, null, null, null);
        view.setCompoundDrawablePadding(dp(view.getContext(), 6.0f));
    }

    public static ImageView imageIcon(Context context, String name,
                                      float sizeDp, int color) {
        ImageView view = new ImageView(context);
        view.setImageDrawable(icon(context, name, sizeDp, color));
        view.setScaleType(ImageView.ScaleType.CENTER);
        return view;
    }

    public static TextView button(Context context, String label,
                                  boolean primary, boolean small) {
        return button(context, label, primary, small, null);
    }

    public static TextView button(Context context, String label,
                                  boolean primary, boolean small,
                                  String iconName) {
        TextView view = bold(context, label, small ? 12.5f : 14.0f,
                primary ? SELECT_FG : INK);
        view.setGravity(17);
        view.setPadding(dp(context, small ? 12.0f : 18.0f),
                dp(context, small ? 8.0f : 11.0f),
                dp(context, small ? 12.0f : 18.0f),
                dp(context, small ? 8.0f : 11.0f));
        view.setBackground(stateBg(context,
                primary ? ACCENT : PAGE_ALT,
                primary ? ACCENT_DARK : PAGE_DEEP,
                primary ? GOLD : GOLD_DARK, 7.0f));
        view.setClickable(true);
        view.setFocusable(true);
        view.setMinHeight(dp(context, 42.0f));
        if (iconName != null) {
            setIcon(view, iconName, small ? 15.0f : 17.0f,
                    primary ? SELECT_FG : ACCENT);
        }
        return view;
    }

    public static TextView dangerButton(Context context, String label,
                                        boolean small) {
        return dangerButton(context, label, small, null);
    }

    public static TextView dangerButton(Context context, String label,
                                        boolean small, String iconName) {
        TextView view = bold(context, label, small ? 12.5f : 14.0f,
                DANGER);
        view.setGravity(17);
        view.setPadding(dp(context, small ? 12.0f : 18.0f),
                dp(context, small ? 8.0f : 11.0f),
                dp(context, small ? 12.0f : 18.0f),
                dp(context, small ? 8.0f : 11.0f));
        view.setBackground(stateBg(context, PAGE_ALT, PAGE_DEEP,
                GOLD_DARK, 7.0f));
        view.setClickable(true);
        view.setFocusable(true);
        view.setMinHeight(dp(context, 42.0f));
        if (iconName != null) {
            setIcon(view, iconName, small ? 15.0f : 17.0f, DANGER);
        }
        return view;
    }

    public static TextView iconButton(Context context, String label,
                                      String iconName, int color,
                                      float sizeDp, float buttonDp) {
        return iconButton(context, label, iconName, color, sizeDp, buttonDp,
                PAGE_ALT, PAGE_DEEP, GOLD_DARK);
    }

    public static TextView iconButton(Context context, String label,
                                      String iconName, int color,
                                      float sizeDp, float buttonDp,
                                      int normal, int pressed, int stroke) {
        CenteredIconTextView view = new CenteredIconTextView(context);
        view.setTextSize(2, 1.5f);
        view.setTextColor(Color.TRANSPARENT);
        view.setTypeface(serif());
        view.setIncludeFontPadding(false);
        view.setContentDescription(label == null ? "" : label);
        view.setGravity(Gravity.CENTER);
        view.setPadding(dp(context, 3.0f), dp(context, 3.0f),
                dp(context, 3.0f), dp(context, 3.0f));
        view.setCenteredIcon(icon(context, iconName, sizeDp, color));
        view.setMinWidth(dp(context, buttonDp));
        view.setMinHeight(dp(context, buttonDp));
        view.setBackground(stateBg(context, normal, pressed, stroke, 7.0f));
        view.setClickable(true);
        view.setFocusable(true);
        return view;
    }

    public static TextView chip(Context context, String label,
                                boolean selected) {
        TextView view = text(context, label, 12.5f, INK);
        view.setGravity(17);
        view.setPadding(dp(context, 11.0f), dp(context, 6.0f),
                dp(context, 11.0f), dp(context, 6.0f));
        view.setClickable(true);
        view.setFocusable(true);
        applyChip(view, selected);
        return view;
    }

    public static void applyChip(TextView view, boolean selected) {
        Context context = view.getContext();
        if (selected) {
            view.setBackground(rounded(ACCENT, GOLD, dp(context, 1.0f),
                    dp(context, 6.0f)));
            view.setTextColor(SELECT_FG);
            view.setTypeface(serifBold());
        } else {
            view.setBackground(stateBg(context, PAGE_DEEP, PAGE_LIGHT,
                    GOLD_DARK, 6.0f));
            view.setTextColor(INK);
            view.setTypeface(serif());
        }
        applyTagIcon(view, selected);
    }

    public static TextView navChip(Context context, String label,
                                   boolean selected, String iconName) {
        TextView view = text(context, label, 11.0f,
                selected ? SELECT_FG : GOLD_LIGHT);
        view.setTypeface(serifBold());
        view.setGravity(17);
        view.setPadding(dp(context, 12.0f), dp(context, 7.0f),
                dp(context, 12.0f), dp(context, 7.0f));
        view.setTag("icon:" + iconName);
        view.setClickable(true);
        view.setFocusable(true);
        applyNavChip(view, selected);
        return view;
    }

    public static void applyNavChip(TextView view, boolean selected) {
        Context context = view.getContext();
        if (selected) {
            view.setBackground(rounded(ACCENT, GOLD, dp(context, 1.0f),
                    dp(context, 7.0f)));
            view.setTextColor(SELECT_FG);
        } else {
            view.setBackground(stateBg(context, COVER, COVER_MID,
                    GOLD_DARK, 7.0f));
            view.setTextColor(GOLD_LIGHT);
        }
        applyTagIcon(view, selected);
    }

    private static void applyTagIcon(TextView view, boolean selected) {
        Object tag = view.getTag();
        if (!(tag instanceof String) || !((String) tag).startsWith("icon:")) {
            return;
        }
        String name = ((String) tag).substring(5);
        boolean nav = view.getCurrentTextColor() == GOLD_LIGHT
                || view.getCurrentTextColor() == SELECT_FG;
        int color = selected ? SELECT_FG : (nav ? GOLD : ACCENT);
        setIcon(view, name, 16.0f, color);
    }

    public static View divider(Context context) {
        View view = new View(context);
        view.setBackgroundColor(GOLD_DARK);
        view.setLayoutParams(new LinearLayout.LayoutParams(-1,
                Math.max(1, dp(context, 1.0f))));
        return view;
    }

    public static View ornament(Context context, int color) {
        return new OrnamentView(context, color);
    }

    public static LinearLayout card(Context context) {
        LinearLayout card = new LinearLayout(context);
        card.setOrientation(LinearLayout.VERTICAL);
        card.setBackground(rounded(PAGE_LIGHT, GOLD_DARK,
                dp(context, 1.0f), dp(context, 8.0f)));
        int pad = dp(context, 14.0f);
        card.setPadding(pad, pad, pad, pad);
        return card;
    }

    public static LinearLayout.LayoutParams lp(int width, int height) {
        return new LinearLayout.LayoutParams(width, height);
    }

    public static LinearLayout.LayoutParams margins(Context context,
                                                    int width, int height,
                                                    float left, float top,
                                                    float right,
                                                    float bottom) {
        LinearLayout.LayoutParams params =
                new LinearLayout.LayoutParams(width, height);
        params.setMargins(dp(context, left), dp(context, top),
                dp(context, right), dp(context, bottom));
        return params;
    }
}
