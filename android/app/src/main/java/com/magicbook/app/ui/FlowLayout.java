package com.magicbook.app.ui;

import android.content.Context;
import android.view.View;
import android.view.ViewGroup;

/* loaded from: classes2.dex */
public class FlowLayout extends ViewGroup {
    private final int horizontalGap;
    private final int verticalGap;
    private final boolean center;

    public FlowLayout(Context context, int horizontalGap, int verticalGap) {
        this(context, horizontalGap, verticalGap, false);
    }

    public FlowLayout(Context context, int horizontalGap, int verticalGap, boolean center) {
        super(context);
        this.horizontalGap = horizontalGap;
        this.verticalGap = verticalGap;
        this.center = center;
    }

    @Override // android.view.View
    protected void onMeasure(int widthMeasureSpec, int heightMeasureSpec) {
        int width = View.MeasureSpec.getSize(widthMeasureSpec);
        int available = Math.max(0, (width - getPaddingLeft()) - getPaddingRight());
        int lineWidth = 0;
        int lineHeight = 0;
        int totalHeight = getPaddingTop() + getPaddingBottom();
        for (int i = 0; i < getChildCount(); i++) {
            View child = getChildAt(i);
            if (child.getVisibility() != 8) {
                child.measure(View.MeasureSpec.makeMeasureSpec(available, Integer.MIN_VALUE), View.MeasureSpec.makeMeasureSpec(0, 0));
                int childWidth = child.getMeasuredWidth();
                int childHeight = child.getMeasuredHeight();
                if (lineWidth > 0 && this.horizontalGap + lineWidth + childWidth > available) {
                    totalHeight += this.verticalGap + lineHeight;
                    lineWidth = 0;
                    lineHeight = 0;
                }
                lineWidth += (lineWidth > 0 ? this.horizontalGap : 0) + childWidth;
                lineHeight = Math.max(lineHeight, childHeight);
            }
        }
        setMeasuredDimension(resolveSize(width, widthMeasureSpec), resolveSize(totalHeight + lineHeight, heightMeasureSpec));
    }

    @Override // android.view.ViewGroup, android.view.View
    protected void onLayout(boolean changed, int left, int top, int right, int bottom) {
        int available = Math.max(0, (getWidth() - getPaddingLeft()) - getPaddingRight());
        int y = getPaddingTop();
        int i = 0;
        while (i < getChildCount()) {
            if (getChildAt(i).getVisibility() == 8) {
                i++;
                continue;
            }
            int rowStart = i;
            int rowWidth = 0;
            int rowHeight = 0;
            int j = i;
            while (j < getChildCount()) {
                View child = getChildAt(j);
                if (child.getVisibility() == 8) {
                    j++;
                    continue;
                }
                int childWidth = child.getMeasuredWidth();
                int add = (rowWidth > 0 ? this.horizontalGap : 0) + childWidth;
                if (rowWidth > 0 && rowWidth + add > available) {
                    break;
                }
                rowWidth += add;
                rowHeight = Math.max(rowHeight, child.getMeasuredHeight());
                j++;
            }
            int x = getPaddingLeft();
            if (this.center) {
                x += Math.max(0, (available - rowWidth) / 2);
            }
            for (int k = rowStart; k < j; k++) {
                View child = getChildAt(k);
                if (child.getVisibility() == 8) {
                    continue;
                }
                int childWidth = child.getMeasuredWidth();
                int childHeight = child.getMeasuredHeight();
                int childTop = y + ((rowHeight - childHeight) / 2);
                child.layout(x, childTop, x + childWidth, childTop + childHeight);
                x += this.horizontalGap + childWidth;
            }
            y += this.verticalGap + rowHeight;
            i = j;
        }
    }
}
