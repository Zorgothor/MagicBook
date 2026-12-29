package com.magicbook.app.ui;

import android.graphics.Canvas;
import android.graphics.ColorFilter;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.PixelFormat;
import android.graphics.Rect;
import android.graphics.RectF;
import android.graphics.drawable.Drawable;

/** Векторные иконки MagicBook в единой сетке 24x24. */
public final class IconDrawable extends Drawable {
    private final String name;
    private final int color;
    private final int sizePx;
    private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);

    public IconDrawable(String name, int sizePx, int color) {
        this.name = name == null ? "diamond" : name;
        this.sizePx = Math.max(8, sizePx);
        this.color = color;
        this.paint.setStyle(Paint.Style.STROKE);
        this.paint.setStrokeCap(Paint.Cap.ROUND);
        this.paint.setStrokeJoin(Paint.Join.ROUND);
        this.paint.setColor(color);
        this.paint.setStrokeWidth(1.65f);
    }

    @Override
    public void draw(Canvas canvas) {
        Rect bounds = getBounds();
        float scale = Math.min(bounds.width(), bounds.height()) / 24.0f;
        if (scale <= 0.0f) {
            return;
        }
        int save = canvas.save();
        canvas.translate(bounds.left, bounds.top);
        canvas.scale(scale, scale);
        paint.setColor(color);
        paint.setStrokeWidth(1.65f);
        drawIcon(canvas, paint, name);
        canvas.restoreToCount(save);
    }

    @Override
    public void setAlpha(int alpha) {
        paint.setAlpha(alpha);
        invalidateSelf();
    }

    @Override
    public void setColorFilter(ColorFilter filter) {
        paint.setColorFilter(filter);
        invalidateSelf();
    }

    @Override
    public int getOpacity() {
        return PixelFormat.TRANSLUCENT;
    }

    @Override
    public int getIntrinsicWidth() {
        return sizePx;
    }

    @Override
    public int getIntrinsicHeight() {
        return sizePx;
    }

    private static void line(Canvas canvas, Paint paint, float... points) {
        Path path = new Path();
        path.moveTo(points[0], points[1]);
        for (int i = 2; i + 1 < points.length; i += 2) {
            path.lineTo(points[i], points[i + 1]);
        }
        canvas.drawPath(path, paint);
    }

    private static void poly(Canvas canvas, Paint paint, float... points) {
        Path path = new Path();
        path.moveTo(points[0], points[1]);
        for (int i = 2; i + 1 < points.length; i += 2) {
            path.lineTo(points[i], points[i + 1]);
        }
        path.close();
        canvas.drawPath(path, paint);
    }

    private static void circle(Canvas canvas, Paint paint, float x, float y,
                               float radius) {
        canvas.drawCircle(x, y, radius, paint);
    }

    private static void fillCircle(Canvas canvas, Paint paint, float x,
                                   float y, float radius) {
        Paint.Style old = paint.getStyle();
        paint.setStyle(Paint.Style.FILL);
        canvas.drawCircle(x, y, radius, paint);
        paint.setStyle(old);
    }

    private static void arc(Canvas canvas, Paint paint, float left, float top,
                            float right, float bottom, float start,
                            float sweep) {
        canvas.drawArc(new RectF(left, top, right, bottom), start, sweep,
                false, paint);
    }

    private static void head(Canvas canvas, Paint paint, float x, float y,
                             float angle, float size) {
        double a = Math.toRadians(angle);
        float x1 = x - (float) (size * Math.cos(a + 0.55));
        float y1 = y - (float) (size * Math.sin(a + 0.55));
        float x2 = x - (float) (size * Math.cos(a - 0.55));
        float y2 = y - (float) (size * Math.sin(a - 0.55));
        line(canvas, paint, x1, y1, x, y, x2, y2);
    }

    private static void drawIcon(Canvas canvas, Paint paint, String name) {
        if ("gear".equals(name)) {
            circle(canvas, paint, 12, 12, 6.6f);
            circle(canvas, paint, 12, 12, 2.8f);
            paint.setStrokeWidth(2.1f);
            for (int i = 0; i < 8; i++) {
                double a = Math.PI * 2 * i / 8;
                line(canvas, paint,
                        12 + (float) (6.4 * Math.cos(a)),
                        12 + (float) (6.4 * Math.sin(a)),
                        12 + (float) (8.7 * Math.cos(a)),
                        12 + (float) (8.7 * Math.sin(a)));
            }
        } else if ("menu".equals(name)) {
            paint.setStrokeWidth(2.0f);
            line(canvas, paint, 5, 7, 19, 7);
            line(canvas, paint, 5, 12, 19, 12);
            line(canvas, paint, 5, 17, 19, 17);
        } else if ("book".equals(name)) {
            line(canvas, paint, 4.2f, 5, 4.2f, 19);
            line(canvas, paint, 19.8f, 5, 19.8f, 19);
            line(canvas, paint, 4.2f, 5, 11, 5.8f, 12, 6.6f, 13, 5.8f,
                    19.8f, 5);
            line(canvas, paint, 4.2f, 19, 11, 19.8f, 12, 20.6f, 13, 19.8f,
                    19.8f, 19);
            line(canvas, paint, 12, 6.6f, 12, 20.6f);
            paint.setStrokeWidth(1.2f);
            line(canvas, paint, 6.6f, 9.2f, 9.8f, 9.55f);
            line(canvas, paint, 14.2f, 9.55f, 17.4f, 9.2f);
            line(canvas, paint, 6.6f, 12.2f, 9.8f, 12.55f);
            line(canvas, paint, 14.2f, 12.55f, 17.4f, 12.2f);
            line(canvas, paint, 6.6f, 15.2f, 9.8f, 15.55f);
            line(canvas, paint, 14.2f, 15.55f, 17.4f, 15.2f);
        } else if ("scroll".equals(name)) {
            line(canvas, paint, 6, 5.5f, 18, 5.5f);
            line(canvas, paint, 6, 18.5f, 18, 18.5f);
            line(canvas, paint, 6, 5.5f, 6, 18.5f);
            line(canvas, paint, 18, 5.5f, 18, 18.5f);
            arc(canvas, paint, 3.6f, 4, 8.4f, 8.8f, 90, 180);
            arc(canvas, paint, 15.6f, 15.2f, 20.4f, 20, 270, 180);
            paint.setStrokeWidth(1.2f);
            line(canvas, paint, 9, 9, 15, 9);
            line(canvas, paint, 9, 12, 15, 12);
            line(canvas, paint, 9, 15, 13, 15);
        } else if ("map".equals(name)) {
            poly(canvas, paint, 3.8f, 6, 9.2f, 4.4f, 14.8f, 6, 20.2f,
                    4.4f, 20.2f, 18, 14.8f, 19.6f, 9.2f, 18, 3.8f, 19.6f);
            paint.setStrokeWidth(1.2f);
            line(canvas, paint, 9.2f, 4.4f, 9.2f, 18);
            line(canvas, paint, 14.8f, 6, 14.8f, 19.6f);
            fillCircle(canvas, paint, 16.6f, 11, 0.9f);
            line(canvas, paint, 6.2f, 9.4f, 7.4f, 9.4f);
            line(canvas, paint, 11.4f, 13, 12.8f, 13);
        } else if ("paw".equals(name)) {
            RectF pad = new RectF(8.4f, 13.2f, 15.6f, 19.2f);
            canvas.drawOval(pad, paint);
            circle(canvas, paint, 6.8f, 10.4f, 1.6f);
            circle(canvas, paint, 10, 7.6f, 1.65f);
            circle(canvas, paint, 14, 7.6f, 1.65f);
            circle(canvas, paint, 17.2f, 10.4f, 1.6f);
        } else if ("swords".equals(name)) {
            line(canvas, paint, 5, 19, 19, 5);
            line(canvas, paint, 5, 5, 19, 19);
            line(canvas, paint, 7.4f, 16.6f, 9.6f, 18.8f);
            line(canvas, paint, 14.4f, 18.8f, 16.6f, 16.6f);
        } else if ("search".equals(name)) {
            circle(canvas, paint, 10.6f, 10.6f, 5.7f);
            line(canvas, paint, 14.8f, 14.8f, 19.6f, 19.6f);
        } else if ("filter".equals(name)) {
            poly(canvas, paint, 4, 5.2f, 20, 5.2f, 14, 12, 14, 19, 10,
                    17, 10, 12);
        } else if ("plus".equals(name)) {
            line(canvas, paint, 12, 5, 12, 19);
            line(canvas, paint, 5, 12, 19, 12);
        } else if ("minus".equals(name)) {
            line(canvas, paint, 5, 12, 19, 12);
        } else if ("copy".equals(name)) {
            line(canvas, paint, 9, 4.8f, 18.4f, 4.8f, 18.4f, 15.2f);
            line(canvas, paint, 5.6f, 8.2f, 15, 8.2f, 15, 19.4f,
                    5.6f, 19.4f, 5.6f, 8.2f);
        } else if ("trash".equals(name)) {
            line(canvas, paint, 4.8f, 7, 19.2f, 7);
            line(canvas, paint, 9.6f, 4.6f, 14.4f, 4.6f);
            poly(canvas, paint, 6.4f, 7, 7.4f, 19.6f, 16.6f, 19.6f,
                    17.6f, 7);
            paint.setStrokeWidth(1.2f);
            line(canvas, paint, 10.2f, 10.2f, 10.6f, 16.4f);
            line(canvas, paint, 13.8f, 10.2f, 13.4f, 16.4f);
        } else if ("pencil".equals(name)) {
            poly(canvas, paint, 5, 19, 6.2f, 14.6f, 15.8f, 5, 19, 8.2f,
                    9.4f, 17.8f);
            paint.setStrokeWidth(1.2f);
            line(canvas, paint, 13.8f, 7, 17, 10.2f);
        } else if ("close".equals(name)) {
            line(canvas, paint, 6, 6, 18, 18);
            line(canvas, paint, 18, 6, 6, 18);
        } else if ("back".equals(name)) {
            line(canvas, paint, 15, 5, 8, 12, 15, 19);
        } else if ("forward".equals(name)) {
            line(canvas, paint, 9, 5, 16, 12, 9, 19);
        } else if ("down".equals(name)) {
            line(canvas, paint, 5, 9, 12, 16, 19, 9);
        } else if ("refresh".equals(name)) {
            arc(canvas, paint, 5, 5, 19, 19, 40, 280);
            head(canvas, paint, 12 + (float) (7 * Math.cos(Math.toRadians(40))),
                    12 + (float) (7 * Math.sin(Math.toRadians(40))), 130, 2.6f);
        } else if ("check".equals(name)) {
            line(canvas, paint, 5, 12.4f, 10, 17.2f, 19.2f, 6.8f);
        } else if ("shield".equals(name)) {
            poly(canvas, paint, 12, 3.8f, 19.2f, 6.2f, 18.2f, 14.2f, 12,
                    20.2f, 5.8f, 14.2f, 4.8f, 6.2f);
            paint.setStrokeWidth(1.2f);
            line(canvas, paint, 12, 8, 12, 14);
            line(canvas, paint, 9, 11, 15, 11);
        } else if ("heart".equals(name)) {
            arc(canvas, paint, 5, 5.2f, 12, 12.2f, 180, 180);
            arc(canvas, paint, 12, 5.2f, 19, 12.2f, 180, 180);
            line(canvas, paint, 5, 9.6f, 12, 19.2f);
            line(canvas, paint, 19, 9.6f, 12, 19.2f);
        } else if ("d20".equals(name)) {
            poly(canvas, paint, 12, 3.4f, 20.2f, 8.2f, 20.2f, 16.2f, 12,
                    20.8f, 3.8f, 16.2f, 3.8f, 8.2f);
            paint.setStrokeWidth(1.2f);
            line(canvas, paint, 12, 3.4f, 8.8f, 12, 15.2f, 12, 12, 3.4f);
            line(canvas, paint, 8.8f, 12, 6.4f, 15);
            line(canvas, paint, 15.2f, 12, 17.6f, 15);
        } else if ("users".equals(name)) {
            circle(canvas, paint, 9.2f, 7.6f, 2.7f);
            arc(canvas, paint, 4.2f, 11, 14.2f, 19.8f, 180, 180);
            paint.setStrokeWidth(1.4f);
            circle(canvas, paint, 16.4f, 8.6f, 2.1f);
            arc(canvas, paint, 12.4f, 12, 20, 18.6f, 200, 140);
        } else if ("cloud_off".equals(name)) {
            arc(canvas, paint, 6, 7, 15, 15, 160, 180);
            arc(canvas, paint, 9, 6, 17, 14, 210, 130);
            line(canvas, paint, 3.6f, 4, 20.4f, 20);
            line(canvas, paint, 6.2f, 14, 7, 16);
        } else if ("warning".equals(name)) {
            poly(canvas, paint, 12, 4, 21, 19.6f, 3, 19.6f);
            line(canvas, paint, 12, 9, 12, 14);
            fillCircle(canvas, paint, 12, 17, 0.95f);
        } else if ("dot".equals(name)) {
            fillCircle(canvas, paint, 12, 12, 4.6f);
        } else if ("bookmark".equals(name)) {
            poly(canvas, paint, 7, 4.5f, 17, 4.5f, 17, 20, 12, 15.5f,
                    7, 20);
        } else if ("arrow_right".equals(name)) {
            line(canvas, paint, 4, 12, 19, 12);
            line(canvas, paint, 14, 7, 19, 12, 14, 17);
        } else if ("eye".equals(name)) {
            arc(canvas, paint, 3.5f, 6, 20.5f, 18, 200, 140);
            arc(canvas, paint, 3.5f, 6, 20.5f, 18, 20, 140);
            circle(canvas, paint, 12, 12, 2.7f);
        } else if ("tab".equals(name)) {
            line(canvas, paint, 4.5f, 9, 18.5f, 9);
            line(canvas, paint, 15, 5.5f, 18.5f, 9, 15, 12.5f);
            line(canvas, paint, 19.5f, 15, 5.5f, 15);
            line(canvas, paint, 9, 11.5f, 5.5f, 15, 9, 18.5f);
        } else {
            poly(canvas, paint, 12, 4, 18, 12, 12, 20, 6, 12);
        }
    }
}
