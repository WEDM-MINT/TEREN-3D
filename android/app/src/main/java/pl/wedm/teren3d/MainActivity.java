package pl.wedm.teren3d;

import android.Manifest;
import android.app.Activity;
import android.app.AlertDialog;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Bundle;
import android.os.Environment;
import android.os.storage.StorageManager;
import android.os.storage.StorageVolume;
import android.provider.Settings;
import android.view.View;
import android.view.WindowManager;
import android.webkit.GeolocationPermissions;
import android.webkit.JavascriptInterface;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayInputStream;
import java.io.File;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Teren 3D: jedna aktywnosc z pelnoekranowym WebView. Strona i Potree z assets, chmury z karty SD
 * pod adresem https://appassets.androidplatform.net/dane/<nazwa>/... (z obsluga Range - patrz ZakresHttp).
 * Nie uzywamy androidx.webkit (nie ma go w pamieci podrecznej Gradle, a budujemy offline) - wlasne shouldInterceptRequest.
 */
public class MainActivity extends Activity {
    private static final String HOST = "appassets.androidplatform.net";
    private static final int ZADANIE_GPS = 1;

    private WebView web;
    private boolean pytalismyOPliki = false;
    private volatile List<File> korzenieZapas;   // folder(y) TEREN3D; strona pyta o pliki tysiące razy, a szukanie po nośnikach trwa (#36)

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        web = new WebView(this);
        setContentView(web);
        ukryjPaski();

        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setGeolocationEnabled(true);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        s.setMediaPlaybackRequiresUserGesture(false);
        WebView.setWebContentsDebuggingEnabled(true);   // wersja debug: chrome://inspect przy diagnozie
        web.addJavascriptInterface(new Most(), "Android");

        web.setWebViewClient(new WebViewClient() {
            @Override
            public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest r) {
                Uri u = r.getUrl();
                if (!HOST.equals(u.getHost())) return null;
                return obsluz(u, r.getRequestHeaders());
            }

            /** Brak pamięci zabija proces strony; bez tej obsługi system zamyka całą aplikację (#36, 2026-12-27). */
            @Override
            public boolean onRenderProcessGone(WebView v, android.webkit.RenderProcessGoneDetail d) {
                android.widget.Toast.makeText(MainActivity.this, "Zabrakło pamięci, uruchamiam mapę od nowa", android.widget.Toast.LENGTH_LONG).show();
                ((android.view.ViewGroup) v.getParent()).removeView(v);
                v.destroy();
                web = null;
                recreate();
                return true;
            }

            @Override
            public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
                return !HOST.equals(r.getUrl().getHost());   // poza naszym adresem nic nie otwieramy
            }
        });
        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public void onGeolocationPermissionsShowPrompt(String origin, GeolocationPermissions.Callback cb) {
                cb.invoke(origin, true, false);
            }
        });

        if (checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION) != PackageManager.PERMISSION_GRANTED)
            requestPermissions(new String[]{Manifest.permission.ACCESS_FINE_LOCATION,
                    Manifest.permission.ACCESS_COARSE_LOCATION}, ZADANIE_GPS);

        if (b == null || web.restoreState(b) == null) web.loadUrl("https://" + HOST + "/index.html");
    }

    @Override
    protected void onSaveInstanceState(Bundle b) {
        super.onSaveInstanceState(b);
        if (web != null) web.saveState(b);
    }

    @Override
    protected void onResume() {
        super.onResume();
        web.onResume();
        korzenieZapas = null;
        if (!maDostepDoPlikow()) {
            if (!pytalismyOPliki) { pytalismyOPliki = true; pokazProsbeOPliki(); }
        } else {
            // Po powrocie z ustawien (albo po wlozeniu karty) odswiez liste chmur na ekranie startowym.
            web.evaluateJavascript("if (window.odswiez) odswiez();", null);
        }
    }

    /** W tle strona nie rysuje i nie używa GPS ani kompasu, żeby nie zużywać baterii (#36). */
    @Override
    protected void onPause() {
        super.onPause();
        if (web != null) web.onPause();
    }

    @Override
    protected void onDestroy() {
        if (web != null) web.destroy();
        super.onDestroy();
    }

    @Override
    public void onRequestPermissionsResult(int kod, String[] p, int[] w) {
        super.onRequestPermissionsResult(kod, p, w);
        // Geolokacja w WebView prosi o pozycje dopiero po przyznaniu uprawnienia - przeladuj strone widoku nie jest potrzebne,
        // bo widok.html ponawia watchPosition co kilka sekund, gdy brak pozycji.
    }

    @Override
    public void onBackPressed() {
        if (web.canGoBack()) web.goBack();
        else super.onBackPressed();
    }

    @Override
    public void onWindowFocusChanged(boolean f) {
        super.onWindowFocusChanged(f);
        if (f) ukryjPaski();
    }

    @SuppressWarnings("deprecation")
    private void ukryjPaski() {
        getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_LAYOUT_STABLE
                | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION | View.SYSTEM_UI_FLAG_FULLSCREEN
                | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY);
    }

    // ---------------------------------------------------------------- dostep do plikow

    private boolean maDostepDoPlikow() {
        return Environment.isExternalStorageManager();
    }

    private void pokazProsbeOPliki() {
        new AlertDialog.Builder(this)
                .setTitle("Dostęp do plików")
                .setMessage("Teren 3D czyta mapki z folderu TEREN3D w pamięci telefonu i potrzebuje do tego dostępu do plików. "
                        + "Na następnym ekranie włącz przełącznik, a potem wróć przyciskiem Wstecz.")
                .setPositiveButton("Otwórz ustawienia", (d, w) -> otworzUstawieniaPlikow())
                .setNegativeButton("Później", null)
                .show();
    }

    private void otworzUstawieniaPlikow() {
        try {
            startActivity(new Intent(Settings.ACTION_MANAGE_APP_ALL_FILES_ACCESS_PERMISSION,
                    Uri.parse("package:" + getPackageName())));
        } catch (Exception e) {
            startActivity(new Intent(Settings.ACTION_MANAGE_ALL_FILES_ACCESS_PERMISSION));
        }
    }

    /** Wolumeny: najpierw pamiec wewnetrzna (/storage/emulated/0 - tu zwykle jest TEREN3D, telefon bez slotu SD),
     *  potem karty SD / USB OTG (wymienne). */
    private List<File> wolumeny() {
        List<File> wynik = new ArrayList<>();
        File wewn = Environment.getExternalStorageDirectory();
        if (wewn != null) wynik.add(wewn);
        StorageManager sm = getSystemService(StorageManager.class);
        for (StorageVolume v : sm.getStorageVolumes()) {
            File d = v.getDirectory();
            if (d == null || !Environment.MEDIA_MOUNTED.equals(v.getState())) continue;
            if (!wynik.contains(d)) wynik.add(d);
        }
        // Zapas: lista /storage bez emulated i self (gdyby StorageManager czegos nie zwrocil).
        File[] st = new File("/storage").listFiles();
        if (st != null) for (File f : st) {
            String n = f.getName();
            if (n.equals("emulated") || n.equals("self") || !f.isDirectory()) continue;
            if (!wynik.contains(f)) wynik.add(f);
        }
        return wynik;
    }

    private List<File> korzenie() {
        List<File> k = korzenieZapas;
        if (k != null) return k;
        k = new ArrayList<>();
        for (File w : wolumeny()) {
            File t = KartaSd.korzen(w);
            if (t != null) k.add(t);
        }
        if (!k.isEmpty()) korzenieZapas = k;
        return k;
    }

    private String listaJson() throws Exception {
        JSONObject o = new JSONObject();
        boolean dostep = maDostepDoPlikow();
        o.put("dostep", dostep);
        JSONArray wol = new JSONArray();
        JSONArray chm = new JSONArray();
        if (dostep) {
            for (File w : wolumeny()) wol.put(w.getPath());
            for (File k : korzenie())
                for (KartaSd.Chmura c : KartaSd.chmury(k)) {
                    JSONObject j = new JSONObject();
                    j.put("nazwa", c.nazwa);
                    j.put("zrodlo", k.getParentFile().getPath());
                    chm.put(j);
                }
        }
        o.put("wolumeny", wol);
        o.put("chmury", chm);
        return o.toString();
    }

    // ---------------------------------------------------------------- serwowanie adresow

    private WebResourceResponse obsluz(Uri u, Map<String, String> naglowki) {
        try {
            String sciezka = u.getPath() == null ? "/" : u.getPath();   // getPath zwraca juz zdekodowane %20 itp.
            if (sciezka.equals("/")) sciezka = "/index.html";
            if (sciezka.equals("/lista.json"))
                return odp(200, "OK", "application/json", "utf-8", reka(), new ByteArrayInputStream(listaJson().getBytes(StandardCharsets.UTF_8)));
            if (sciezka.startsWith("/dane/")) return obsluzDane(sciezka.substring(6), naglowki, u);
            String zasob = sciezka.substring(1);
            if (zasob.contains("..")) return brak();
            InputStream in = getAssets().open(zasob);
            return odp(200, "OK", mime(zasob), kodowanie(zasob), reka(), in);
        } catch (java.io.FileNotFoundException e) {
            return brak();
        } catch (Exception e) {
            return odp(500, "Error", "text/plain", "utf-8", reka(),
                    new ByteArrayInputStream(String.valueOf(e).getBytes(StandardCharsets.UTF_8)));
        }
    }

    private WebResourceResponse obsluzDane(String wzgledna, Map<String, String> naglowki, Uri u) throws Exception {
        if (!maDostepDoPlikow()) return brak();
        File plik = null;
        for (File k : korzenie()) { plik = KartaSd.plik(k, wzgledna); if (plik != null) break; }
        if (plik == null) return brak();
        String range = null;
        for (Map.Entry<String, String> e : naglowki.entrySet())
            if (e.getKey().equalsIgnoreCase("Range")) range = e.getValue();
        // 2026-12-08: na telefonie odpowiedz 206 z juz wycietym fragmentem psula kazdy zakres od bajtu > 0
        // (WebView sam przycina strumien wg naglowka Range, wiec wycinal drugi raz). Oddajemy caly plik (200),
        // a WebView przeskakuje do potrzebnego miejsca przez Odcinek.skip() (seek) i sam robi 206.
        // 2026-12-08 (2): naglowek Range w WebView zawodzil dla kazdego zakresu od bajtu > 0 - widok.html zamienia
        // Range na parametry ?od=&do= (do wlacznie), a tu oddajemy sam fragment jako zwykle 200.
        String od = u.getQueryParameter("od"), dO = u.getQueryParameter("do");
        if (od != null && dO != null) {
            long a = Long.parseLong(od), b = Math.min(Long.parseLong(dO), plik.length() - 1);
            Map<String, String> h = reka();
            h.put("Content-Length", Long.toString(b - a + 1));
            return new WebResourceResponse("application/octet-stream", null, 200, "OK", h, new ZakresHttp.Odcinek(plik, a, b - a + 1));
        }
        ZakresHttp.Odpowiedz o = ZakresHttp.odpowiedz(plik, null);
        return new WebResourceResponse(mime(plik.getName()), null, o.kod, o.powod, o.naglowki, o.dane);
    }

    private static Map<String, String> reka() {
        Map<String, String> h = new LinkedHashMap<>();
        h.put("Access-Control-Allow-Origin", "*");
        h.put("Cache-Control", "no-cache");
        return h;
    }

    private static WebResourceResponse odp(int kod, String powod, String mime, String kodowanie,
                                           Map<String, String> h, InputStream in) {
        return new WebResourceResponse(mime, kodowanie, kod, powod, h, in);
    }

    private static WebResourceResponse brak() {
        return odp(404, "Not Found", "text/plain", "utf-8", reka(), new ByteArrayInputStream(new byte[0]));
    }

    private static String kodowanie(String n) {
        return mime(n).startsWith("text/") || n.endsWith(".js") || n.endsWith(".mjs") || n.endsWith(".json") ? "utf-8" : null;
    }

    static String mime(String n) {
        String m = n.toLowerCase();
        if (m.endsWith(".html")) return "text/html";
        if (m.endsWith(".js") || m.endsWith(".mjs")) return "application/javascript";
        if (m.endsWith(".css")) return "text/css";
        if (m.endsWith(".json") || m.endsWith(".json5")) return "application/json";
        if (m.endsWith(".png")) return "image/png";
        if (m.endsWith(".jpg") || m.endsWith(".jpeg")) return "image/jpeg";
        if (m.endsWith(".gif")) return "image/gif";
        if (m.endsWith(".svg")) return "image/svg+xml";
        if (m.endsWith(".wasm")) return "application/wasm";
        if (m.endsWith(".woff") || m.endsWith(".woff2")) return "font/woff2";
        return "application/octet-stream";
    }

    /** Wywolania ze strony (tylko nasze strony sa ladowane w tym WebView). */
    private class Most {
        @JavascriptInterface public void otworzUstawienia() { runOnUiThread(MainActivity.this::otworzUstawieniaPlikow); }
        /** Zdjecie satelitarne w aplikacji Mapy lub przegladarce (#27); ta aplikacja nadal nie ma dostepu do internetu. */
        @JavascriptInterface public void otworzMape(String adres) {
            if (!adres.startsWith("https://www.google.com/maps/")) return;
            runOnUiThread(() -> {
                try { startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(adres))); }
                catch (android.content.ActivityNotFoundException e) { android.widget.Toast.makeText(MainActivity.this, "Brak aplikacji z mapami", android.widget.Toast.LENGTH_LONG).show(); }
            });
        }
        @JavascriptInterface public void zamknij() { runOnUiThread(MainActivity.this::finish); }
    }
}
