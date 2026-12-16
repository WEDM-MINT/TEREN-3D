package pl.wedm.teren3d;

import java.io.File;
import java.io.IOException;
import java.io.InputStream;
import java.io.RandomAccessFile;
import java.util.LinkedHashMap;
import java.util.Map;

/**
 * Obsluga naglowka Range dla plikow chmury (octree.bin, hierarchy.bin).
 * Czysta Java, bez Androida - dzieki temu ma test na zwyklym JVM (testy/ZakresHttpTest.java).
 *
 * Dlaczego: Potree 2.0 czyta octree.bin kawalkami ("Range: bytes=a-b"). Bez odpowiedzi 206 dostaje caly
 * plik od poczatku i chmura rysuje sie jako maly klecks (wyszlo 2026-12-08 w serwer.py, metoda fragment_pliku).
 * Plik moze miec 43 GB, wiec czytamy tylko zadany fragment (RandomAccessFile.seek), nigdy calosc do pamieci.
 */
public final class ZakresHttp {
    private ZakresHttp() {}

    /** Zakres bajtow, oba konce wlacznie. */
    public static final class Zakres {
        public final long od, doWlacznie;
        Zakres(long od, long doWlacznie) { this.od = od; this.doWlacznie = doWlacznie; }
        public long dlugosc() { return doWlacznie - od + 1; }
    }

    /** Znacznik: zakres nie do spelnienia (odpowiedz 416). */
    public static final Zakres NIE_DO_SPELNIENIA = new Zakres(-1, -2);

    /**
     * Zwraca: null - brak Range albo nie rozumiemy (wtedy odpowiadamy 200 z calym plikiem, jak mowi RFC 7233);
     * NIE_DO_SPELNIENIA - 416; w pozostalych przypadkach zakres przyciety do rozmiaru pliku.
     * Obslugiwane: "bytes=a-b", "bytes=a-", "bytes=-N".
     */
    public static Zakres parsuj(String naglowek, long rozmiar) {
        if (naglowek == null) return null;
        String h = naglowek.trim();
        if (!h.regionMatches(true, 0, "bytes=", 0, 6)) return null;
        String reszta = h.substring(6).trim();
        if (reszta.indexOf(',') >= 0) return null;          // wiele zakresow - ignorujemy, oddajemy calosc
        int kreska = reszta.indexOf('-');
        if (kreska < 0) return null;
        String sa = reszta.substring(0, kreska).trim(), sb = reszta.substring(kreska + 1).trim();
        try {
            if (sa.isEmpty()) {                              // bytes=-N : ostatnie N bajtow
                if (sb.isEmpty()) return null;
                long n = Long.parseLong(sb);
                if (n <= 0 || rozmiar == 0) return NIE_DO_SPELNIENIA;
                return new Zakres(Math.max(0, rozmiar - n), rozmiar - 1);
            }
            long a = Long.parseLong(sa);
            long b = sb.isEmpty() ? rozmiar - 1 : Long.parseLong(sb);
            if (a < 0) return null;
            if (!sb.isEmpty() && b < a) return null;         // zle zbudowany - ignorujemy
            if (a >= rozmiar) return NIE_DO_SPELNIENIA;
            return new Zakres(a, Math.min(b, rozmiar - 1));
        } catch (NumberFormatException e) {
            return null;
        }
    }

    /** Strumien z fragmentu pliku: czyta tylko [od, od+dlugosc). */
    public static final class Odcinek extends InputStream {
        private final RandomAccessFile raf;
        private long zostalo;

        public Odcinek(File plik, long od, long dlugosc) throws IOException {
            raf = new RandomAccessFile(plik, "r");
            try { raf.seek(od); } catch (IOException e) { raf.close(); throw e; }
            zostalo = dlugosc;
        }

        @Override public int read() throws IOException {
            if (zostalo <= 0) return -1;
            int c = raf.read();
            if (c >= 0) zostalo--;
            return c;
        }

        @Override public int read(byte[] b, int off, int len) throws IOException {
            if (zostalo <= 0) return -1;
            if (len == 0) return 0;
            int n = raf.read(b, off, (int) Math.min(len, Math.min(zostalo, 1 << 20)));
            if (n > 0) zostalo -= n;
            return n;
        }

        // 2026-12-08: WebView sam obsluguje Range dla odpowiedzi z shouldInterceptRequest - przeskakuje poczatek
        // przez skip(), wiec skip musi byc szybkim seek, a nie czytaniem gigabajtow.
        @Override public long skip(long n) throws IOException {
            if (n <= 0) return 0;
            long k = Math.min(n, zostalo);
            raf.seek(raf.getFilePointer() + k); zostalo -= k;
            return k;
        }

        @Override public int available() { return (int) Math.min(zostalo, 1 << 16); }
        @Override public void close() throws IOException { raf.close(); }
    }

    /** Gotowa odpowiedz: kod, naglowki, strumien. */
    public static final class Odpowiedz {
        public int kod;
        public String powod;
        public Map<String, String> naglowki = new LinkedHashMap<>();
        public InputStream dane;
    }

    /** Buduje odpowiedz na zadanie pliku z ewentualnym naglowkiem Range. */
    public static Odpowiedz odpowiedz(File plik, String range) throws IOException {
        long rozmiar = plik.length();
        Zakres z = parsuj(range, rozmiar);
        Odpowiedz o = new Odpowiedz();
        o.naglowki.put("Accept-Ranges", "bytes");
        o.naglowki.put("Access-Control-Allow-Origin", "*");
        o.naglowki.put("Access-Control-Expose-Headers", "Content-Range, Content-Length, Accept-Ranges");
        if (z == NIE_DO_SPELNIENIA) {
            o.kod = 416; o.powod = "Range Not Satisfiable";
            o.naglowki.put("Content-Range", "bytes */" + rozmiar);
            o.naglowki.put("Content-Length", "0");
            o.dane = new java.io.ByteArrayInputStream(new byte[0]);
        } else if (z == null) {
            o.kod = 200; o.powod = "OK";
            o.naglowki.put("Content-Length", Long.toString(rozmiar));
            o.dane = new Odcinek(plik, 0, rozmiar);
        } else {
            o.kod = 206; o.powod = "Partial Content";
            o.naglowki.put("Content-Range", "bytes " + z.od + "-" + z.doWlacznie + "/" + rozmiar);
            o.naglowki.put("Content-Length", Long.toString(z.dlugosc()));
            o.dane = new Odcinek(plik, z.od, z.dlugosc());
        }
        return o;
    }
}
