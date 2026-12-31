#!/usr/bin/env python3
"""Teren 3D na komputerze: ogląda chmury punktów z lokalnego folderu, bez internetu (zgłoszenie #1, 2026-12-16).

Ta sama przeglądarka (android/app/src/main/assets) i ten sam układ folderów co w aplikacji na telefon:
    TEREN3D/<nazwa>/metadata.json, hierarchy.bin, octree.bin      (albo TEREN3D/<nazwa>/potree/...)

Uruchom:  python3 teren3d_pc.py [folder]        Windows: dwuklik na Teren3D.bat
Bez podanego folderu: TEREN3D obok programu, a gdy go nie ma - TEREN3D w folderze domowym.
Wymaga tylko Pythona 3.9+ (żadnych bibliotek), żeby dało się uruchomić od razu po pobraniu.
"""
import argparse
import base64
import http.server
import itertools
import json
import re
import shutil
import sys
import threading
import urllib.parse
import webbrowser
from pathlib import Path

ZAPIS = threading.Lock()
PROGRAM = Path(__file__).resolve().parent
STRONY = PROGRAM / "android" / "app" / "src" / "main" / "assets"
# Jawnie, bo Windows bierze typy z rejestru i potrafi oddać .js jako text/plain (przeglądarka odrzuca wtedy skrypty).
TYPY = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".mjs": "text/javascript; charset=utf-8",
        ".css": "text/css; charset=utf-8", ".json": "application/json; charset=utf-8", ".svg": "image/svg+xml",
        ".png": "image/png", ".jpg": "image/jpeg", ".gif": "image/gif", ".wasm": "application/wasm"}


def folder_danych(podany=None):
    if podany:
        return Path(podany).expanduser().resolve()
    obok = PROGRAM / "TEREN3D"
    return obok if obok.is_dir() else Path.home() / "TEREN3D"


def chmury(korzen):
    """Podfoldery z metadata.json do 2 poziomów, jak KartaSd.chmury w aplikacji na telefon."""
    def podfoldery(f):
        try:
            return sorted(p for p in f.iterdir() if p.is_dir() and p.name not in ("pokrycie", "podpisy"))    # obiekty nakładane na mapki (#9)
        except OSError:
            return []
    wynik = []
    for f in podfoldery(korzen):
        if (f / "metadata.json").is_file():
            wynik.append(f.name)
        else:
            wynik += [f"{f.name}/{g.name}" for g in podfoldery(f) if (g / "metadata.json").is_file()]
    return wynik


def plik_w(korzen, wzgledna):
    """Plik pod korzeniem albo None. Wyjście w górę (..), dysk (C:) i ukośnik wsteczny odrzucane po nazwie;
    dowiązania są dozwolone, żeby duża chmura mogła leżeć na innym dysku."""
    czesci = wzgledna.split("/")
    if any(c in ("", ".", "..") or "\\" in c or ":" in c or "\0" in c for c in czesci):
        return None
    p = korzen.joinpath(*czesci)
    return p if p.is_file() else None


def zakres(naglowek, rozmiar):
    """'bytes=a-b' -> (od, do) włącznie; None = cały plik; ValueError = zakres poza plikiem."""
    m = re.fullmatch(r"bytes=(\d*)-(\d*)", (naglowek or "").strip())
    if not m or m.group(1) == m.group(2) == "":
        return None
    if m.group(1):
        od, do = int(m.group(1)), int(m.group(2)) if m.group(2) else rozmiar - 1
    else:
        od, do = max(0, rozmiar - int(m.group(2))), rozmiar - 1
    do = min(do, rozmiar - 1)
    if od > do:
        raise ValueError("zakres poza plikiem")
    return od, do


def litery(n):
    """1 -> A, 26 -> Z, 27 -> AA"""
    return (litery((n - 1) // 26) if n > 26 else "") + chr(65 + (n - 1) % 26)


def zapisz_zaznaczenie(folder, d):
    """Zaznaczenie z mapy -> NR.json i NR.jpg w folderze (#22, 2026-12-27): miejsca do sprawdzenia.
    Gdy w folderze jest plik TRASA, nowe zaznaczenia to punkty trasy: A, B, C... (#41, 2026-12-27); numery zostają dla pytań o obiekty."""
    obraz = base64.b64decode(d.pop("obraz", "").partition(",")[2])
    folder.mkdir(parents=True, exist_ok=True)
    if (folder / "TRASA").exists():
        nr = next(l for n in itertools.count(1) if not (folder / f"{(l := litery(n))}.json").exists())
    else:
        nr = 1 + max([int(p.stem) for p in folder.glob("*.json") if p.stem.isdigit()], default=0)
    d["nr"] = nr
    if obraz:
        (folder / f"{nr}.jpg").write_bytes(obraz)
    (folder / f"{nr}.json").write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    return nr


def zaznaczenia(folder):
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(folder.glob("*.json"), key=lambda p: p.stem.zfill(9)) if p.stem.isdigit() or re.fullmatch("[A-Z]+", p.stem)]


def zrob_serwer(korzen, port=0, na_zaznaczenia=None):
    """Serwer tylko dla tego komputera. Port 0 = dowolny wolny, więc nie zderza się z innymi programami."""
    class Obsluga(http.server.BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def do_GET(self):
            # Obca strona mogłaby podstawić własną domenę na 127.0.0.1 i czytać dane - wpuszczamy tylko nasz adres.
            if self.headers.get("Host") != f"127.0.0.1:{self.server.server_port}":
                return self.odp(403, b"", "text/plain")
            sciezka = urllib.parse.unquote(urllib.parse.urlparse(self.path).path)
            if sciezka == "/lista.json":
                d = {"dostep": True, "wolumeny": [str(korzen)],
                     "zaznaczanie": na_zaznaczenia is not None, "chmury": [{"nazwa": n, "zrodlo": str(korzen)} for n in chmury(korzen)]}
                return self.odp(200, json.dumps(d, ensure_ascii=False).encode(), TYPY[".json"])
            if sciezka == "/zaznaczenia.json" and na_zaznaczenia:
                return self.odp(200, json.dumps(zaznaczenia(na_zaznaczenia), ensure_ascii=False).encode(), TYPY[".json"])
            if sciezka.startswith("/dane/"):
                return self.plik(plik_w(korzen, sciezka[6:]))
            return self.plik(plik_w(STRONY, "index.html" if sciezka == "/" else sciezka[1:]))

        def do_POST(self):
            # Zapis tylko z naszej strony (Origin) i tylko gdy program uruchomiono z --zaznaczenia; w wersji do udostępnienia nic nie zapisujemy.
            adres, ile = f"127.0.0.1:{self.server.server_port}", int(self.headers.get("Content-Length") or 0)
            if self.headers.get("Host") != adres or self.headers.get("Origin") != "http://" + adres or self.path != "/zaznaczenie" or not na_zaznaczenia or ile > 30 << 20:
                self.close_connection = True
                return self.odp(403, b"", "text/plain")
            try:
                with ZAPIS:
                    nr = zapisz_zaznaczenie(na_zaznaczenia, json.loads(self.rfile.read(ile)))
            except (ValueError, AttributeError, TypeError):
                return self.odp(400, b"", "text/plain")
            self.odp(200, json.dumps({"nr": nr}).encode(), TYPY[".json"])

        def odp(self, kod, tresc, typ):
            self.send_response(kod)
            self.send_header("Content-Type", typ)
            self.send_header("Content-Length", str(len(tresc)))
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            self.wfile.write(tresc)

        def plik(self, p):
            if p is None:
                return self.odp(404, b"", "text/plain")
            with open(p, "rb") as f:
                rozmiar = p.stat().st_size
                try:
                    z = zakres(self.headers.get("Range"), rozmiar)
                except ValueError:
                    return self.odp(416, b"", "text/plain")
                od, do = z or (0, rozmiar - 1)
                self.send_response(206 if z else 200)
                self.send_header("Content-Type", TYPY.get(p.suffix.lower(), "application/octet-stream"))
                self.send_header("Content-Length", str(do - od + 1))
                self.send_header("Accept-Ranges", "bytes")
                self.send_header("Cache-Control", "no-cache")
                if z:
                    self.send_header("Content-Range", f"bytes {od}-{do}/{rozmiar}")
                self.end_headers()
                try:
                    if z:
                        f.seek(od)
                        zostalo = do - od + 1
                        while zostalo > 0:   # po kawałku: zakres w pliku 46 GB może być dowolnie duży
                            b = f.read(min(zostalo, 1 << 20))
                            if not b:
                                break
                            self.wfile.write(b)
                            zostalo -= len(b)
                    else:
                        shutil.copyfileobj(f, self.wfile, 1 << 20)
                except ConnectionError:      # przeglądarka przerwała pobieranie węzła, normalne przy ruchu kamery
                    self.close_connection = True

        def log_message(self, *a):
            pass

    s = http.server.ThreadingHTTPServer(("127.0.0.1", port), Obsluga)
    s.daemon_threads = True
    return s


def main():
    a = argparse.ArgumentParser(description="Teren 3D - chmury punktów z dysku, bez internetu")
    a.add_argument("folder", nargs="?", help="folder z chmurami (domyślnie TEREN3D obok programu albo w folderze domowym)")
    a.add_argument("--port", type=int, help="domyślnie 8732, a gdy zajęty - dowolny wolny")
    a.add_argument("--bez-przegladarki", action="store_true", help="tylko serwer, adres w konsoli")
    a.add_argument("--zaznaczenia", type=Path, help="folder na miejsca zaznaczone na mapie; bez tego przycisku Zaznacz nie ma")
    o = a.parse_args()
    korzen = folder_danych(o.folder)
    if o.folder and not korzen.is_dir():
        sys.exit(f"Nie ma folderu: {korzen}")
    # Stały port, bo przeglądarka pamięta ustawienia kolorów osobno dla każdego adresu (#3).
    try:
        s = zrob_serwer(korzen, 8732 if o.port is None else o.port, o.zaznaczenia)
    except OSError:
        if o.port is not None:
            sys.exit(f"Port {o.port} jest zajęty.")
        s = zrob_serwer(korzen, 0, o.zaznaczenia)
    adres = f"http://127.0.0.1:{s.server_port}/"
    print(f"Teren 3D: {adres}\nFolder z chmurami: {korzen}\nZamknięcie programu: Ctrl+C albo zamknij to okno.", flush=True)
    if not o.bez_przegladarki:
        webbrowser.open(adres)
    try:
        s.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
