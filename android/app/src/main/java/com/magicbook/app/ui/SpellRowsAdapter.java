package com.magicbook.app.ui;

import com.magicbook.app.data.Spell;

import android.content.Context;
import android.view.View;
import android.view.ViewGroup;
import android.widget.BaseAdapter;
import android.widget.TextView;
import java.util.ArrayList;
import java.util.List;

/* compiled from: Adapters.java */
/* loaded from: classes2.dex */
public class SpellRowsAdapter extends BaseAdapter {
    private final List<Row> rows = new ArrayList();

    /* compiled from: Adapters.java */
    public static class Row {
        public boolean alt;
        public boolean collapsed;
        public String empty;
        public String header;
        public Spell spell;

        public Row() {
        }
    }

    public SpellRowsAdapter() {
    }

    public void setRows(List<Row> value) {
        this.rows.clear();
        this.rows.addAll(value);
        notifyDataSetChanged();
    }

    @Override // android.widget.Adapter
    public int getCount() {
        return this.rows.size();
    }

    @Override // android.widget.Adapter
    public Object getItem(int position) {
        return this.rows.get(position);
    }

    @Override // android.widget.Adapter
    public long getItemId(int position) {
        return position;
    }

    @Override // android.widget.Adapter
    public View getView(int position, View convertView, ViewGroup parent) {
        TextView view = convertView instanceof TextView ? (TextView) convertView : new TextView(parent.getContext());
        Context context = parent.getContext();
        Row row = this.rows.get(position);
        view.setTypeface(Ui.serif());
        view.setLetterSpacing(0.0f);
        view.setGravity(8388627);
        view.setIncludeFontPadding(false);
        if (row.header != null) {
            view.setText("◆  " + row.header);
            view.setTextSize(2, 13.0f);
            view.setTypeface(Ui.serifBold());
            view.setLetterSpacing(0.04f);
            view.setTextColor(Ui.ACCENT_DARK);
            view.setBackgroundColor(Ui.PAGE_DEEP);
            view.setPadding(Ui.dp(context, 14.0f), Ui.dp(context, 9.0f),
                    Ui.dp(context, 14.0f), Ui.dp(context, 7.0f));
            view.setCompoundDrawablesRelativeWithIntrinsicBounds(null, null,
                    Ui.icon(context, row.collapsed ? "forward" : "down",
                            14.0f, Ui.ACCENT_DARK), null);
            view.setCompoundDrawablePadding(Ui.dp(context, 5.0f));
        } else if (row.spell != null) {
            view.setText(row.spell.displayText());
            view.setTextSize(2, 15.5f);
            view.setTextColor(Ui.INK);
            view.setBackgroundColor(row.alt ? Ui.PAGE_ALT : Ui.PAGE_LIGHT);
            view.setPadding(Ui.dp(context, 14.0f), Ui.dp(context, 13.0f),
                    Ui.dp(context, 16.0f), Ui.dp(context, 13.0f));
            view.setCompoundDrawablesRelativeWithIntrinsicBounds(
                    Ui.icon(context, "book", 15.0f, Ui.GOLD_DARK),
                    null, null, null);
            view.setCompoundDrawablePadding(Ui.dp(context, 9.0f));
        } else {
            view.setText(row.empty == null ? "" : row.empty);
            view.setTextSize(2, 13.5f);
            view.setTypeface(Ui.serifItalic());
            view.setTextColor(Ui.INK_SOFT);
            view.setBackgroundColor(0);
            view.setGravity(17);
            view.setPadding(Ui.dp(context, 24.0f), Ui.dp(context, 44.0f), Ui.dp(context, 24.0f), Ui.dp(context, 24.0f));
        }
        return view;
    }
}
