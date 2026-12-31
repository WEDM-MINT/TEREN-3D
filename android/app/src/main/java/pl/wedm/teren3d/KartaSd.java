package pl.wedm.teren3d;

import java.io.File;
import java.io.IOException;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

/**
 * Szukanie chmur na nosniku: /storage/<ID_KARTY>/TEREN3D/<nazwa>/metadata.json.
 * Czysta Java (bez Androida), test: testy/KartaSdTest.java.
 */
public final class KartaSd {
    private KartaSd() {}

    public static final String FOLDER = "TEREN3D";
    /** Rosliny i budynki nakladane na mapki terenu (#9) - wlacza je widok.html, na liscie mapek tylko by mylily. */
    public static final String POKRYCIE = "pokrycie", PODPISY = "podpisy";      // podpisy = drogi i nazwy

    public static final class Chmura {
        public final String nazwa;   // np. "sudety_nmt" albo "sudety_nmt/potree" (bez poczatkowego /)
        public final File folder;
        Chmura(String nazwa, File folder) { this.nazwa = nazwa; this.folder = folder; }
    }

    /** Folder TEREN3D na nosniku (wielkosc liter bez znaczenia, bo exFAT jej nie rozroznia przy zapisie). */
    public static File korzen(File wolumen) {
        if (wolumen == null || !wolumen.isDirectory()) return null;
        File[] dzieci = wolumen.listFiles();
        if (dzieci == null) return null;
        for (File f : dzieci) if (f.isDirectory() && f.getName().equalsIgnoreCase(FOLDER)) return f;
        return null;
    }

    /** Podfoldery z metadata.json - do 2 poziomow (nazwa i nazwa/potree), posortowane. */
    public static List<Chmura> chmury(File korzen) {
        List<Chmura> wynik = new ArrayList<>();
        File[] a = korzen == null ? null : korzen.listFiles();
        if (a == null) return wynik;
        Arrays.sort(a);
        for (File f : a) {
            if (!f.isDirectory() || f.getName().equals(POKRYCIE) || f.getName().equals(PODPISY)) continue;
            if (new File(f, "metadata.json").isFile()) { wynik.add(new Chmura(f.getName(), f)); continue; }
            File[] b = f.listFiles();
            if (b == null) continue;
            Arrays.sort(b);
            for (File g : b)
                if (g.isDirectory() && new File(g, "metadata.json").isFile())
                    wynik.add(new Chmura(f.getName() + "/" + g.getName(), g));
        }
        return wynik;
    }

    /**
     * Plik o sciezce wzglednej (z adresu /dane/...) pod korzeniem; null gdy wychodzi poza korzen (../) albo nie istnieje.
     */
    public static File plik(File korzen, String wzgledna) {
        try {
            File k = korzen.getCanonicalFile();
            File f = new File(k, wzgledna).getCanonicalFile();
            if (!f.getPath().startsWith(k.getPath() + File.separator)) return null;
            return f.isFile() ? f : null;
        } catch (IOException e) {
            return null;
        }
    }
}
