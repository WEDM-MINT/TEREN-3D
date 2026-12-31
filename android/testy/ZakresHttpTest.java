import pl.wedm.teren3d.KartaSd;
import pl.wedm.teren3d.ZakresHttp;
import java.io.*;
import java.nio.file.*;
import java.util.*;

/** Test na zwyklym JVM (bez Androida): java -cp ... ZakresHttpTest. Uruchamia test.sh. */
public class ZakresHttpTest {
    static int bledy = 0;
    static void ok(boolean w, String opis) { if (!w) { bledy++; System.out.println("BLAD: " + opis); } else System.out.println("ok: " + opis); }

    static byte[] czytaj(InputStream in) throws IOException { return in.readAllBytes(); }

    public static void main(String[] a) throws Exception {
        Path tmp = Files.createTempDirectory("teren3dtest");
        File f = tmp.resolve("octree.bin").toFile();
        byte[] dane = new byte[1000];
        for (int i = 0; i < dane.length; i++) dane[i] = (byte) (i * 7);
        Files.write(f.toPath(), dane);

        ZakresHttp.Odpowiedz o = ZakresHttp.odpowiedz(f, "bytes=10-19");
        ok(o.kod == 206 && "bytes 10-19/1000".equals(o.naglowki.get("Content-Range")) && "10".equals(o.naglowki.get("Content-Length")), "a-b: 206 i Content-Range");
        ok(Arrays.equals(czytaj(o.dane), Arrays.copyOfRange(dane, 10, 20)), "a-b: tresc");
        o = ZakresHttp.odpowiedz(f, "bytes=990-");
        ok(o.kod == 206 && "bytes 990-999/1000".equals(o.naglowki.get("Content-Range")), "a-: 206");
        ok(Arrays.equals(czytaj(o.dane), Arrays.copyOfRange(dane, 990, 1000)), "a-: tresc");
        o = ZakresHttp.odpowiedz(f, "bytes=-16");
        ok(o.kod == 206 && "bytes 984-999/1000".equals(o.naglowki.get("Content-Range")), "-N: 206");
        ok(Arrays.equals(czytaj(o.dane), Arrays.copyOfRange(dane, 984, 1000)), "-N: tresc");
        o = ZakresHttp.odpowiedz(f, "bytes=-5000");
        ok(o.kod == 206 && "bytes 0-999/1000".equals(o.naglowki.get("Content-Range")), "-N wieksze od pliku: caly");
        o = ZakresHttp.odpowiedz(f, "bytes=900-5000");
        ok(o.kod == 206 && "bytes 900-999/1000".equals(o.naglowki.get("Content-Range")), "b poza koncem: przyciete");
        o = ZakresHttp.odpowiedz(f, "bytes=1000-1010");
        ok(o.kod == 416 && "bytes */1000".equals(o.naglowki.get("Content-Range")), "a poza plikiem: 416");
        o = ZakresHttp.odpowiedz(f, "bytes=5000-");
        ok(o.kod == 416, "a- poza plikiem: 416");
        o = ZakresHttp.odpowiedz(f, "bytes=-0");
        ok(o.kod == 416, "-0: 416");
        o = ZakresHttp.odpowiedz(f, null);
        ok(o.kod == 200 && "1000".equals(o.naglowki.get("Content-Length")) && Arrays.equals(czytaj(o.dane), dane), "bez Range: 200 caly plik");
        o = ZakresHttp.odpowiedz(f, "bytes=0-1,5-6");
        ok(o.kod == 200, "wiele zakresow: ignorujemy, 200");
        o = ZakresHttp.odpowiedz(f, "bytes=0-0");
        ok(o.kod == 206 && czytaj(o.dane).length == 1, "jeden bajt");
        o = ZakresHttp.odpowiedz(f, "bytes=5-2");
        ok(o.kod == 200, "zle zbudowany (b<a): 200");
        ok("bytes".equals(o.naglowki.get("Accept-Ranges")) && "*".equals(o.naglowki.get("Access-Control-Allow-Origin")), "naglowki Accept-Ranges i CORS");

        // duzy plik rzadki (4 GB + kilka bajtow): czytamy tylko fragment, nie calosc
        File duzy = tmp.resolve("duzy.bin").toFile();
        try (RandomAccessFile r = new RandomAccessFile(duzy, "rw")) { r.seek(5_000_000_000L); r.write(new byte[]{1, 2, 3, 4}); }
        o = ZakresHttp.odpowiedz(duzy, "bytes=5000000000-5000000003");
        ok(o.kod == 206 && Arrays.equals(czytaj(o.dane), new byte[]{1, 2, 3, 4}), "plik > 4 GB: fragment z konca");

        // KartaSd
        Path nosnik = Files.createDirectory(tmp.resolve("karta"));
        Path t3 = Files.createDirectory(nosnik.resolve("teren3d"));   // male litery - tez znajdziemy
        Files.createDirectories(t3.resolve("sudety"));
        Files.write(t3.resolve("sudety/metadata.json"), "{}".getBytes());
        Files.createDirectories(t3.resolve("pusty"));
        Files.createDirectories(t3.resolve("zagniezdzony/potree"));
        Files.write(t3.resolve("zagniezdzony/potree/metadata.json"), "{}".getBytes());
        Files.createDirectories(t3.resolve("pokrycie/M-33-44-C"));   // obiekty (#9) nie sa osobna mapka na liscie
        Files.write(t3.resolve("pokrycie/M-33-44-C/metadata.json"), "{}".getBytes());
        File k = KartaSd.korzen(nosnik.toFile());
        ok(k != null, "korzen TEREN3D (wielkosc liter bez znaczenia)");
        List<KartaSd.Chmura> l = KartaSd.chmury(k);
        ok(l.size() == 2 && l.get(0).nazwa.equals("sudety") && l.get(1).nazwa.equals("zagniezdzony/potree"), "lista chmur: " + l.size());
        ok(KartaSd.plik(k, "sudety/metadata.json") != null, "plik z listy");
        ok(KartaSd.plik(k, "../../octree.bin") == null && KartaSd.plik(k, "sudety/../../karta/x") == null, "ucieczka ../ zablokowana");
        ok(KartaSd.plik(k, "sudety/nie_ma.bin") == null, "brak pliku -> null");
        ok(KartaSd.korzen(tmp.resolve("nie_ma").toFile()) == null, "brak nosnika -> null");

        System.out.println(bledy == 0 ? "WSZYSTKO OK" : ("BLEDOW: " + bledy));
        System.exit(bledy == 0 ? 0 : 1);
    }
}
