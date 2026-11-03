package com.kadir.uskudar;

import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.webkit.JavascriptInterface;

/** Sayfadaki "Kopyala" düğmeleri için panoya yazma köprüsü (window.Android.copy). */
public class Bridge {
    private final Context ctx;

    public Bridge(Context ctx) { this.ctx = ctx; }

    @JavascriptInterface
    public void copy(String text) {
        ClipboardManager cm = (ClipboardManager) ctx.getSystemService(Context.CLIPBOARD_SERVICE);
        cm.setPrimaryClip(ClipData.newPlainText("uskudar", text));
    }
}
