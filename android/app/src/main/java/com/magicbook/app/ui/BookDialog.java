package com.magicbook.app.ui;

import com.magicbook.app.R;

import android.app.Activity;
import android.app.Dialog;
import android.graphics.Color;
import android.graphics.drawable.ColorDrawable;
import android.text.InputFilter;
import android.view.View;
import android.view.Window;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.TextView;

/* loaded from: classes2.dex */
public final class BookDialog {

    public interface InputHandler {
        void onInput(String str);
    }

    public interface FormHandler {
        boolean onConfirm(Dialog dialog);
    }

    private BookDialog() {
    }

    public static void confirm(Activity activity, String title, String message, String positive, final Runnable onConfirm) {
        final Dialog dialog = new Dialog(activity);
        dialog.requestWindowFeature(1);
        LinearLayout buildCard = buildCard(activity);
        buildCard.addView(Ui.eyebrow(activity, "MagicBook", Ui.GOLD_DARK));
        buildCard.addView(Ui.title(activity, title, 20.0f, Ui.ACCENT_DARK));
        TextView messageView = Ui.text(activity, message, 15.0f, Ui.INK);
        messageView.setLineSpacing(Ui.dp(activity, 4.0f), 1.0f);
        buildCard.addView(messageView, Ui.margins(activity, -1, -2, 0.0f, 10.0f, 0.0f, 0.0f));
        LinearLayout buttons = new LinearLayout(activity);
        buttons.setOrientation(0);
        buttons.setGravity(8388629);
        TextView cancel = Ui.button(activity, "Отмена", false, true, "close");
        cancel.setOnClickListener(new View.OnClickListener() { // from class: com.magicbook.app.BookDialog$$ExternalSyntheticLambda2
            @Override // android.view.View.OnClickListener
            public final void onClick(View view) {
                dialog.dismiss();
            }
        });
        buttons.addView(cancel);
        TextView confirm = Ui.button(activity, positive, true, true, "check");
        confirm.setOnClickListener(new View.OnClickListener() { // from class: com.magicbook.app.BookDialog$$ExternalSyntheticLambda3
            @Override // android.view.View.OnClickListener
            public final void onClick(View view) {
                BookDialog.lambda$confirm$1(dialog, onConfirm, view);
            }
        });
        buttons.addView(confirm, Ui.margins(activity, -2, -2, 8.0f, 0.0f, 0.0f, 0.0f));
        buildCard.addView(buttons, Ui.margins(activity, -1, -2, 0.0f, 18.0f, 0.0f, 0.0f));
        showSized(activity, dialog, buildCard, null);
    }

    public static void form(Activity activity, String title, View content,
                            String positive, EditText focus,
                            final FormHandler handler) {
        final Dialog dialog = new Dialog(activity);
        dialog.requestWindowFeature(1);
        LinearLayout card = buildCard(activity);
        card.addView(Ui.eyebrow(activity, "MagicBook", Ui.GOLD_DARK));
        card.addView(Ui.title(activity, title, 20.0f, Ui.ACCENT_DARK));
        card.addView(content, Ui.margins(activity, -1, -2,
                0.0f, 12.0f, 0.0f, 0.0f));
        LinearLayout buttons = new LinearLayout(activity);
        buttons.setOrientation(0);
        buttons.setGravity(8388629);
        TextView cancel = Ui.button(activity, "Отмена", false, true, "close");
        cancel.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View view) {
                dialog.dismiss();
            }
        });
        buttons.addView(cancel);
        TextView confirm = Ui.button(activity, positive, true, true,
                "check");
        confirm.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View view) {
                if (handler.onConfirm(dialog)) {
                    dialog.dismiss();
                }
            }
        });
        buttons.addView(confirm, Ui.margins(activity, -2, -2,
                8.0f, 0.0f, 0.0f, 0.0f));
        card.addView(buttons, Ui.margins(activity, -1, -2,
                0.0f, 16.0f, 0.0f, 0.0f));
        showSized(activity, dialog, card, focus);
    }

    static /* synthetic */ void lambda$confirm$1(Dialog dialog, Runnable onConfirm, View v) {
        dialog.dismiss();
        onConfirm.run();
    }

    public static void input(Activity activity, String title, String hint,
                             final InputHandler handler) {
        input(activity, title, hint, "", "Добавить", false, handler);
    }

    public static void input(Activity activity, String title, String hint,
                             String initial, String positive,
                             final boolean allowEmpty, final InputHandler handler) {
        final Dialog dialog = new Dialog(activity);
        dialog.requestWindowFeature(1);
        LinearLayout buildCard = buildCard(activity);
        buildCard.addView(Ui.eyebrow(activity, "MagicBook", Ui.GOLD_DARK));
        buildCard.addView(Ui.title(activity, title, 20.0f, Ui.ACCENT_DARK));
        final EditText edit = new EditText(activity);
        edit.setSingleLine(true);
        edit.setFilters(new InputFilter[]{
                new InputFilter.LengthFilter(64)});
        edit.setTextSize(16.0f);
        edit.setTextColor(Ui.INK);
        edit.setHintTextColor(Ui.INK_SOFT);
        edit.setHint(hint);
        edit.setTypeface(Ui.serif());
        edit.setText(initial == null ? "" : initial);
        edit.setSelection(edit.length());
        edit.setBackground(Ui.rounded(Ui.PAGE_LIGHT, Ui.GOLD_DARK,
                Ui.dp(activity, 1.0f), Ui.dp(activity, 8.0f)));
        edit.setPadding(Ui.dp(activity, 14.0f), Ui.dp(activity, 11.0f),
                Ui.dp(activity, 14.0f), Ui.dp(activity, 11.0f));
        edit.setInputType(16385);
        buildCard.addView(edit, Ui.margins(activity, -1, -2,
                0.0f, 12.0f, 0.0f, 0.0f));
        LinearLayout buttons = new LinearLayout(activity);
        buttons.setOrientation(0);
        buttons.setGravity(8388629);
        TextView cancel = Ui.button(activity, "Отмена", false, true);
        cancel.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View view) {
                dialog.dismiss();
            }
        });
        buttons.addView(cancel);
        TextView confirm = Ui.button(activity, positive, true, true);
        confirm.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View view) {
                String value = edit.getText().toString().trim();
                if (value.isEmpty() && !allowEmpty) {
                    return;
                }
                dialog.dismiss();
                handler.onInput(value);
            }
        });
        buttons.addView(confirm, Ui.margins(activity, -2, -2,
                8.0f, 0.0f, 0.0f, 0.0f));
        buildCard.addView(buttons, Ui.margins(activity, -1, -2,
                0.0f, 16.0f, 0.0f, 0.0f));
        showSized(activity, dialog, buildCard, edit);
    }

    static /* synthetic */ void lambda$input$3(EditText edit, Dialog dialog, InputHandler handler, View v) {
        String value = edit.getText().toString().trim();
        if (value.isEmpty()) {
            return;
        }
        dialog.dismiss();
        handler.onInput(value);
    }

    public static void confirmWith(Activity activity, String title,
                                  String message, String negative,
                                  String positive,
                                  final Runnable onConfirm) {
        final Dialog dialog = new Dialog(activity);
        dialog.requestWindowFeature(1);
        LinearLayout card = buildCard(activity);
        card.addView(Ui.eyebrow(activity, "Подтверждение", Ui.INK_SOFT));
        card.addView(Ui.title(activity, title, 20.0f, Ui.ACCENT_DARK));
        TextView messageView = Ui.text(activity, message, 15.0f, Ui.INK);
        messageView.setLineSpacing(Ui.dp(activity, 4.0f), 1.0f);
        card.addView(messageView, Ui.margins(activity, -1, -2,
                0.0f, 10.0f, 0.0f, 0.0f));
        LinearLayout buttons = new LinearLayout(activity);
        buttons.setOrientation(0);
        buttons.setGravity(8388629);
        TextView cancel = Ui.button(activity, negative, false, true, "close");
        cancel.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View view) {
                dialog.dismiss();
            }
        });
        buttons.addView(cancel);
        TextView confirm = Ui.button(activity, positive, true, true, "check");
        confirm.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View view) {
                dialog.dismiss();
                onConfirm.run();
            }
        });
        buttons.addView(confirm, Ui.margins(activity, -2, -2,
                8.0f, 0.0f, 0.0f, 0.0f));
        card.addView(buttons, Ui.margins(activity, -1, -2,
                0.0f, 18.0f, 0.0f, 0.0f));
        showSized(activity, dialog, card, null);
    }

    public static Dialog custom(Activity activity, String title, View content,
                                EditText focus) {
        return custom(activity, title, content, focus, null);
    }

    public static Dialog custom(Activity activity, String title, View content,
                                EditText focus, View footer) {
        final Dialog dialog = new Dialog(activity);
        dialog.requestWindowFeature(1);
        LinearLayout card = buildCard(activity);
        card.addView(Ui.eyebrow(activity, "MagicBook", Ui.GOLD_DARK));
        card.addView(Ui.title(activity, title, 20.0f, Ui.ACCENT_DARK));
        LinearLayout.LayoutParams contentParams =
                new LinearLayout.LayoutParams(-1, -2);
        contentParams.setMargins(0, Ui.dp(activity, 12.0f), 0, 0);
        if (content.getLayoutParams() instanceof LinearLayout.LayoutParams) {
            LinearLayout.LayoutParams given =
                    (LinearLayout.LayoutParams) content.getLayoutParams();
            if (given.height > 0) {
                contentParams.height = given.height;
            }
        }
        card.addView(content, contentParams);
        if (footer != null) {
            card.addView(footer, Ui.margins(activity, -1, -2,
                    0.0f, 12.0f, 0.0f, 0.0f));
        } else {
            TextView close = Ui.button(activity, "Закрыть", false, true,
                    "close");
            close.setOnClickListener(new View.OnClickListener() {
                @Override
                public void onClick(View view) {
                    dialog.dismiss();
                }
            });
            card.addView(close, Ui.margins(activity, -1,
                    Ui.dp(activity, 42.0f), 0.0f, 12.0f, 0.0f, 0.0f));
        }
        showSized(activity, dialog, card, focus);
        return dialog;
    }

    private static LinearLayout buildCard(Activity activity) {
        LinearLayout card = new LinearLayout(activity);
        card.setOrientation(1);
        card.setBackground(Ui.rounded(Ui.PAGE, Ui.GOLD, Ui.dp(activity, 2.0f), Ui.dp(activity, 14.0f)));
        int padding = Ui.dp(activity, 20.0f);
        card.setPadding(padding, padding, padding, padding);
        return card;
    }

    private static void showSized(Activity activity, Dialog dialog, View card, EditText edit) {
        dialog.setContentView(card);
        dialog.setCanceledOnTouchOutside(true);
        Window window = dialog.getWindow();
        if (window != null) {
            window.setBackgroundDrawable(new ColorDrawable(0));
            window.setWindowAnimations(R.style.BookDialogAnimation);
        }
        dialog.show();
        Window window2 = dialog.getWindow();
        if (window2 != null) {
            int width = Math.round(activity.getResources().getDisplayMetrics().widthPixels * 0.9f);
            window2.setLayout(width, -2);
        }
        if (edit != null) {
            edit.requestFocus();
            if (window2 != null) {
                window2.setSoftInputMode(5);
            }
        }
    }
}
