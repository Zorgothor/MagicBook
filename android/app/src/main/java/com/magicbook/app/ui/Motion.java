package com.magicbook.app.ui;

import android.animation.ValueAnimator;
import android.content.Context;
import android.os.Build;
import android.provider.Settings;
import android.view.View;
import android.view.animation.DecelerateInterpolator;

/**
 * Единые параметры и короткие переходы MagicBook.
 *
 * Анимируются только alpha и translationY: они не меняют layout и
 * дёшево отрисовываются. При системном уменьшении движения переходы
 * выполняются мгновенно.
 */
public final class Motion {

    public static final int SECTION_DURATION = 120;
    public static final int PANEL_DURATION = 160;
    public static final int PANEL_CLOSE_DURATION = 130;
    public static final int MODAL_DURATION = 180;

    private static final float SECTION_OFFSET_DP = 5.0f;
    private static final float PANEL_OFFSET_DP = 6.0f;

    private Motion() {
    }

    /** Учитывает системную настройку «Удалить анимации». */
    public static boolean enabled(Context context) {
        if (context == null) {
            return true;
        }
        try {
            if (Build.VERSION.SDK_INT >= 26) {
                return ValueAnimator.areAnimatorsEnabled();
            }
            float scale = Settings.Global.getFloat(
                    context.getContentResolver(),
                    Settings.Global.ANIMATOR_DURATION_SCALE, 1.0f);
            return scale > 0.0f;
        } catch (Exception ignored) {
            return true;
        }
    }

    /** Появление нового раздела: очень короткий fade + подъём. */
    public static void sectionIn(View view) {
        if (view == null) {
            return;
        }
        view.animate().cancel();
        if (!enabled(view.getContext())) {
            view.setAlpha(1.0f);
            view.setTranslationY(0.0f);
            return;
        }
        view.setAlpha(1.0f);
        view.setTranslationY(Ui.dp(view.getContext(), SECTION_OFFSET_DP));
        view.animate()
                .translationY(0.0f)
                .setDuration(SECTION_DURATION)
                .setInterpolator(new DecelerateInterpolator())
                .start();
    }

    /** Появление панели: фильтры, инициатива, вспомогательные блоки. */
    public static void panelIn(View view) {
        if (view == null) {
            return;
        }
        view.animate().cancel();
        view.setVisibility(View.VISIBLE);
        if (!enabled(view.getContext())) {
            view.setAlpha(1.0f);
            view.setTranslationY(0.0f);
            return;
        }
        view.setAlpha(0.0f);
        view.setTranslationY(Ui.dp(view.getContext(), PANEL_OFFSET_DP));
        view.animate()
                .alpha(1.0f)
                .translationY(0.0f)
                .setDuration(PANEL_DURATION)
                .setInterpolator(new DecelerateInterpolator())
                .start();
    }

    /** Закрытие панели; после анимации вызывает end и прячет view. */
    public static void panelOut(final View view, final Runnable end) {
        if (view == null) {
            if (end != null) {
                end.run();
            }
            return;
        }
        view.animate().cancel();
        if (!enabled(view.getContext())) {
            view.setVisibility(View.GONE);
            view.setAlpha(1.0f);
            view.setTranslationY(0.0f);
            if (end != null) {
                end.run();
            }
            return;
        }
        view.animate()
                .alpha(0.0f)
                .translationY(-Ui.dp(view.getContext(), 4.0f))
                .setDuration(PANEL_CLOSE_DURATION)
                .setInterpolator(new DecelerateInterpolator())
                .withEndAction(new Runnable() {
                    @Override
                    public void run() {
                        view.setVisibility(View.GONE);
                        view.setAlpha(1.0f);
                        view.setTranslationY(0.0f);
                        if (end != null) {
                            end.run();
                        }
                    }
                })
                .start();
    }
}
