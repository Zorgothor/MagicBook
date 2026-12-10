package com.magicbook.app.data;

import java.util.Locale;

/* loaded from: classes2.dex */
public class Spell {
    public static final String CURSE_SECTION = "Заговоры";
    public int id;
    public boolean isCurse;
    public int level;
    public String link;
    public String name;

    public Spell(int id, String name, int level, boolean isCurse, String link) {
        this.id = id;
        this.name = name == null ? "" : name;
        this.level = level;
        this.isCurse = isCurse;
        this.link = link != null ? link : "";
    }

    public String section() {
        return this.isCurse ? CURSE_SECTION : this.level + " уровень";
    }

    public String displayText() {
        if (this.isCurse) {
            return this.name + " · заговор";
        }
        return this.name + " · " + this.level + " уровень";
    }

    public String key() {
        String value = this.link == null ? "" : this.link.trim();
        if (value.isEmpty()) {
            return this.name == null ? "" : this.name.trim().toLowerCase(Locale.ROOT);
        }
        return value;
    }
}
