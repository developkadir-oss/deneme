package com.kadir.uskudar;

import android.app.Activity;
import android.content.Intent;
import android.net.Uri;
import android.webkit.WebResourceRequest;
import android.webkit.WebView;
import android.webkit.WebViewClient;

/** Uygulama dışı bağlantıları telefona devreder: tel: -> çevirici, https: (Harita) -> Google Maps. */
public class Client extends WebViewClient {
    private final Activity act;

    public Client(Activity act) { this.act = act; }

    @Override
    public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest req) {
        Uri u = req.getUrl();
        String scheme = u.getScheme();
        if ("file".equals(scheme)) return false; // #gun-2 gibi iç bağlantılar
        Intent i = "tel".equals(scheme)
                ? new Intent(Intent.ACTION_DIAL, u)
                : new Intent(Intent.ACTION_VIEW, u);
        try { act.startActivity(i); } catch (Exception ignored) { }
        return true;
    }
}
