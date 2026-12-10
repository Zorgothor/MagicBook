package com.magicbook.app;

import com.magicbook.app.ui.SpellSheet;


/* compiled from: D8$$SyntheticClass */
/* loaded from: classes2.dex */
public final /* synthetic */ class MainActivity$$ExternalSyntheticLambda35 implements SpellSheet.CreatureListener {
    public final /* synthetic */ MainActivity f$0;

    public /* synthetic */ MainActivity$$ExternalSyntheticLambda35(MainActivity mainActivity) {
        this.f$0 = mainActivity;
    }

    @Override // com.magicbook.app.SpellSheet.CreatureListener
    public final void onCreature(String str) {
        this.f$0.openCreature(str);
    }
}
