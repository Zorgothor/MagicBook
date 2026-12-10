package com.magicbook.app;

import com.magicbook.app.ui.Ui;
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

final class SettingsScreen {
    private final MainActivity host;

    SettingsScreen(MainActivity host) {
        this.host = host;
    }

    private String appVersionName() {
        try {
            return host.getPackageManager()
                    .getPackageInfo(host.getPackageName(), 0).versionName;
        } catch (Exception e) {
            return "";
        }
    }
    void checkForUpdates() {
        checkForUpdates(false);
    }
    private void checkForUpdates(boolean force) {
        if (host.updateChecked && !force) {
            return;
        }
        host.updateChecked = true;
        final String current;
        try {
            current = host.getPackageManager()
                    .getPackageInfo(host.getPackageName(), 0).versionName;
        } catch (Exception e) {
            return;
        }
        host.executor.execute(new Runnable() {
            @Override
            public void run() {
                final UpdateService.Release release = UpdateService.fetchLatest();
                if (release == null
                        || !UpdateService.isNewer(current, release.tag)) {
                    return;
                }
                final UpdateService.Asset asset =
                        UpdateService.pickAsset(release, "android");
                host.main.post(new Runnable() {
                    @Override
                    public void run() {
                        showUpdateDialog(current, release, asset);
                    }
                });
            }
        });
    }
    void showSettings() {
        final android.app.Dialog dialog = new android.app.Dialog(host);
        dialog.requestWindowFeature(1);
        LinearLayout card = new LinearLayout(host);
        card.setOrientation(LinearLayout.VERTICAL);
        card.setPadding(Ui.dp(host, 22.0f), Ui.dp(host, 20.0f),
                Ui.dp(host, 22.0f), Ui.dp(host, 18.0f));
        card.setBackground(Ui.rounded(Ui.PAGE_LIGHT, Ui.GOLD,
                Ui.dp(host, 2.0f), Ui.dp(host, 16.0f)));
        card.addView(Ui.eyebrow(host, "Параметры гримуара", Ui.INK_SOFT));
        card.addView(Ui.title(host, "Настройки", 24.0f, Ui.ACCENT_DARK));
        card.addView(Ui.ornament(host, Ui.GOLD_DARK),
                Ui.margins(host, -1, Ui.dp(host, 12.0f),
                        0.0f, 6.0f, 0.0f, 8.0f));

        LinearLayout info = new LinearLayout(host);
        info.setOrientation(LinearLayout.VERTICAL);
        info.setBackground(Ui.rounded(Ui.PAGE_ALT, Ui.GOLD_DARK,
                Ui.dp(host, 1.0f), Ui.dp(host, 8.0f)));
        info.setPadding(Ui.dp(host, 14.0f), Ui.dp(host, 12.0f),
                Ui.dp(host, 14.0f), Ui.dp(host, 12.0f));
        card.addView(info, new LinearLayout.LayoutParams(-1, -2));
        info.addView(Ui.title(host, "MagicBook", 18.0f, Ui.INK));
        info.addView(Ui.text(host, "Версия " + appVersionName(),
                12.0f, Ui.INK_SOFT), Ui.margins(host, -1, -2,
                0.0f, 2.0f, 0.0f, 0.0f));
        info.addView(Ui.text(host,
                "Книга заклинаний, бестиарий и боевые сцены.",
                11.0f, Ui.INK_FAINT), Ui.margins(host, -1, -2,
                0.0f, 6.0f, 0.0f, 0.0f));

        TextView check = Ui.button(host, "Проверить обновления", true,
                true, "refresh");
        check.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View view) {
                dialog.dismiss();
                checkForUpdates(true);
            }
        });
        card.addView(check, Ui.margins(host, -1, Ui.dp(host, 44.0f),
                0.0f, 12.0f, 0.0f, 0.0f));
        TextView close = Ui.button(host, "Закрыть", false, true, "close");
        close.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View view) {
                dialog.dismiss();
            }
        });
        card.addView(close, Ui.margins(host, -1, Ui.dp(host, 44.0f),
                0.0f, 8.0f, 0.0f, 0.0f));

        dialog.setContentView(card);
        dialog.setCanceledOnTouchOutside(true);
        Window window = dialog.getWindow();
        if (window != null) {
            window.setBackgroundDrawable(new ColorDrawable(0));
            window.setWindowAnimations(R.style.BookDialogAnimation);
        }
        dialog.show();
        Window shown = dialog.getWindow();
        if (shown != null) {
            int width = Math.round(host.getResources().getDisplayMetrics().widthPixels * 0.88f);
            shown.setLayout(width, -2);
        }
    }
    private void showUpdateDialog(String current,
                                  final UpdateService.Release release,
                                  UpdateService.Asset asset) {
        if (host.isFinishing()) {
            return;
        }
        LinearLayout content = new LinearLayout(host);
        content.setOrientation(LinearLayout.VERTICAL);
        content.addView(Ui.text(host,
                "Установлена версия " + current, 12.5f, Ui.INK_SOFT));
        content.addView(Ui.title(host,
                "Доступна версия " + release.version, 19.0f, Ui.ACCENT_DARK),
                Ui.margins(host, -1, -2, 0.0f, 2.0f, 0.0f, 4.0f));
        if (asset == null) {
            content.addView(Ui.italic(host,
                    "В этом релизе нет файла для Android. Откройте страницу "
                            + "релиза, чтобы проверить файлы.",
                    11.5f, Ui.DANGER),
                    Ui.margins(host, -1, -2, 0.0f, 2.0f, 0.0f, 6.0f));
        }
        String notes = release.body == null ? "" : release.body.trim();
        if (!notes.isEmpty()) {
            content.addView(Ui.eyebrow(host, "Что нового", Ui.INK_SOFT));
            TextView notesView = Ui.text(host, notes, 13.0f, Ui.INK);
            notesView.setLineSpacing(Ui.dp(host, 3.0f), 1.0f);
            ScrollView scroll = new ScrollView(host);
            scroll.addView(notesView, new ScrollView.LayoutParams(-1, -2));
            FrameLayout box = new FrameLayout(host);
            box.setBackground(Ui.rounded(Ui.PAGE_ALT, Ui.GOLD_DARK,
                    Ui.dp(host, 1.0f), Ui.dp(host, 8.0f)));
            box.setPadding(Ui.dp(host, 10.0f), Ui.dp(host, 8.0f),
                    Ui.dp(host, 10.0f), Ui.dp(host, 8.0f));
            box.addView(scroll, new FrameLayout.LayoutParams(-1, -1));
            content.addView(box, Ui.margins(host, -1, Ui.dp(host, 220.0f),
                    0.0f, 4.0f, 0.0f, 0.0f));
        }

        final android.app.Dialog[] holder = new android.app.Dialog[1];
        LinearLayout footer = new LinearLayout(host);
        footer.setOrientation(LinearLayout.HORIZONTAL);
        footer.setGravity(android.view.Gravity.END);
        TextView later = Ui.button(host, "Позже", false, true, "close");
        later.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View view) {
                if (holder[0] != null) {
                    holder[0].dismiss();
                }
            }
        });
        footer.addView(later);
        String positive = asset == null
                ? "Страница релиза" : "К обновлению";
        TextView open = Ui.button(host, positive, true, true, "forward");
        open.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View view) {
                if (holder[0] != null) {
                    holder[0].dismiss();
                }
                try {
                    host.startActivity(new Intent(Intent.ACTION_VIEW,
                            Uri.parse(release.htmlUrl)));
                } catch (Exception e) {
                    Toast.makeText(host,
                            "Не удалось открыть браузер",
                            Toast.LENGTH_SHORT).show();
                }
            }
        });
        footer.addView(open, Ui.margins(host, -2, -2,
                8.0f, 0.0f, 0.0f, 0.0f));
        holder[0] = BookDialog.custom(host, "Доступно обновление",
                content, null, footer);
    }
}
