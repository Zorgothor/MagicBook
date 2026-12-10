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
public class SuggestionsAdapter extends BaseAdapter {
    private final List<Spell> spells = new ArrayList();

    public SuggestionsAdapter() {
    }

    public void setData(List<Spell> value) {
        this.spells.clear();
        this.spells.addAll(value);
        notifyDataSetChanged();
    }

    @Override // android.widget.Adapter
    public int getCount() {
        return this.spells.size();
    }

    @Override // android.widget.Adapter
    public Object getItem(int position) {
        return this.spells.get(position);
    }

    @Override // android.widget.Adapter
    public long getItemId(int position) {
        return position;
    }

    @Override // android.widget.Adapter
    public View getView(int position, View convertView, ViewGroup parent) {
        TextView view = convertView instanceof TextView ? (TextView) convertView : new TextView(parent.getContext());
        Context context = parent.getContext();
        Spell spell = this.spells.get(position);
        view.setText(spell.displayText());
        view.setTextSize(2, 15.5f);
        view.setTextColor(Ui.INK);
        view.setTypeface(Ui.serif());
        view.setLetterSpacing(0.0f);
        view.setGravity(8388627);
        view.setIncludeFontPadding(false);
        view.setBackgroundColor(position % 2 == 0 ? Ui.PAGE_LIGHT : Ui.PAGE_ALT);
        view.setPadding(Ui.dp(context, 14.0f), Ui.dp(context, 13.0f),
                Ui.dp(context, 16.0f), Ui.dp(context, 13.0f));
        view.setCompoundDrawablesRelativeWithIntrinsicBounds(
                Ui.icon(context, "book", 15.0f, Ui.GOLD_DARK),
                null, null, null);
        view.setCompoundDrawablePadding(Ui.dp(context, 9.0f));
        return view;
    }
}
