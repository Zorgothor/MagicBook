package com.magicbook.app.ui;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.drawable.Drawable;
import android.widget.TextView;

/**
 * TextView с иконкой, которая рисуется строго по центру кнопки.
 *
 * Compound drawable в TextView привязывается к тексту и уезжает влево,
 * если у кнопки есть скрытая подпись. Здесь иконка не участвует в
 * текстовой раскладке и центрируется по фактическому размеру view.
 */
public final class CenteredIconTextView extends TextView {

    private Drawable centeredIcon;

    public CenteredIconTextView(Context context) {
        super(context);
    }

    public void setCenteredIcon(Drawable icon) {
        this.centeredIcon = icon;
        invalidate();
    }

    @Override
    protected void onDraw(Canvas canvas) {
        super.onDraw(canvas);
        Drawable icon = this.centeredIcon;
        if (icon == null) {
            return;
        }
        int width = icon.getIntrinsicWidth();
        int height = icon.getIntrinsicHeight();
        if (width <= 0 || height <= 0) {
            return;
        }
        int left = (getWidth() - width) / 2;
        int top = (getHeight() - height) / 2;
        icon.setBounds(left, top, left + width, top + height);
        icon.draw(canvas);
    }
}
