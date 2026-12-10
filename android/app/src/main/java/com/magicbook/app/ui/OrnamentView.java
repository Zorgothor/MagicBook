package com.magicbook.app.ui;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Path;
import android.view.View;

/** Тонкая книжная линейка с ромбом посередине. */
public final class OrnamentView extends View {
    private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final int color;

    public OrnamentView(Context context, int color) {
        super(context);
        this.color = color;
        paint.setColor(color);
        paint.setStyle(Paint.Style.STROKE);
        paint.setStrokeWidth(Math.max(1.0f, Ui.dp(context, 1.0f)));
        setLayerType(View.LAYER_TYPE_SOFTWARE, null);
    }

    @Override
    protected void onDraw(Canvas canvas) {
        super.onDraw(canvas);
        float width = getWidth();
        float mid = getHeight() / 2.0f;
        float center = width / 2.0f;
        float gap = Ui.dp(getContext(), 16.0f);
        float d = Ui.dp(getContext(), 4.0f);
        float inset = Ui.dp(getContext(), 6.0f);
        canvas.drawLine(inset, mid, center - gap, mid, paint);
        canvas.drawLine(center + gap, mid, width - inset, mid, paint);
        Path diamond = new Path();
        diamond.moveTo(center, mid - d);
        diamond.lineTo(center + d, mid);
        diamond.lineTo(center, mid + d);
        diamond.lineTo(center - d, mid);
        diamond.close();
        canvas.drawPath(diamond, paint);
        paint.setStyle(Paint.Style.FILL);
        canvas.drawCircle(center - gap - Ui.dp(getContext(), 4.0f), mid,
                Math.max(1.0f, Ui.dp(getContext(), 1.0f)), paint);
        canvas.drawCircle(center + gap + Ui.dp(getContext(), 4.0f), mid,
                Math.max(1.0f, Ui.dp(getContext(), 1.0f)), paint);
        paint.setStyle(Paint.Style.STROKE);
    }
}
