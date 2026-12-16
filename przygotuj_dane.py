#!/usr/bin/env python3
"""Własne dane -> mapka dla Teren 3D na PC i telefon (zgłoszenie #1, 2026-12-16). Opis: docs/WLASNE_DANE.md

    python przygotuj_dane.py FOLDER_Z_PLIKAMI NAZWA [--krok 2] [--cel TEREN3D] [--konwerter ścieżka]

Wejście: .asc (NMT, siatka wysokości) albo .las/.laz (chmura punktów). Wynik: TEREN3D/NAZWA/ z 3 plikami.
Wymaga: pip install -r wymagania_dane.txt oraz programu PotreeConverter.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

PROGRAM = Path(__file__).resolve().parent


def czytaj_asc(plik):
    """(siatka float32 z NaN, x0, y0 środka lewej dolnej komórki, bok komórki); współrzędne jak w pliku."""
    import numpy as np
    h, dane = {}, []
    with open(plik) as f:
        for linia in f:
            k = linia.split()
            if k and re.match(r"[A-Za-z_]+$", k[0]) and k[0].lower() != "nan":
                h[k[0].lower()] = float(k[1])
            else:
                dane.append(linia)
                break
        dane.append(f.read())
    nc, nr, bok = int(h["ncols"]), int(h["nrows"]), h["cellsize"]
    a = np.array(" ".join(dane).split(), dtype=np.float32).reshape(nr, nc)
    if "nodata_value" in h:
        a[a == np.float32(h["nodata_value"])] = np.nan
    # xllcorner to narożnik komórki, xllcenter jej środek
    x0 = h["xllcenter"] if "xllcenter" in h else h["xllcorner"] + bok / 2
    y0 = h["yllcenter"] if "yllcenter" in h else h["yllcorner"] + bok / 2
    return a, x0, y0, bok


def cieniowanie(a, bok):
    """Jasność 0-1 od światła z północnego zachodu, 40 st. nad horyzontem, teren przewyższony 1,5 raza; płaski teren = 0,64.
    35% światła pada z góry: bez tego stoki odwrócone od słońca były jednolicie czarne i ginęły na nich szczegóły.
    Stały wzór zamiast matplotlib.LightSource, który rozciąga kontrast osobno w każdym arkuszu - stąd były linie na stykach."""
    import numpy as np
    dy, dx = np.gradient(1.5 * a, bok)          # wiersze idą na południe, więc pochodna w stronę północy to -dy
    wys, az = np.radians(40), np.radians(315)
    le, ln, lz = np.sin(az) * np.cos(wys), np.cos(az) * np.cos(wys), np.sin(wys)
    nz = 1 / np.sqrt(dx * dx + dy * dy + 1)
    j = 0.65 * np.maximum((-dx * le + dy * ln + lz) * nz, 0) + 0.35 * lz * nz
    return np.clip(np.where(np.isnan(j), lz, j), 0.05, 1)   # NaN = komórka przy braku danych


def asc_na_laz(zad):
    """Jeden arkusz -> LAZ: punkt na komórkę, kolor = szare cieniowanie (barwy nakłada przeglądarka, #3). Zwraca liczbę punktów."""
    plik, cel, krok = zad
    import laspy
    import numpy as np
    a, x0, y0, bok = czytaj_asc(plik)
    brak = np.isnan(a)
    if brak.all():
        return 0
    cien = cieniowanie(a, bok)
    w, k = np.nonzero(~brak[::krok, ::krok])
    w, k = w * krok, k * krok
    # Lekki rozrzut XY: idealnie równa siatka daje w Potree prążki.
    los, r = np.random.default_rng(len(w)), krok * bok / 4
    nag = laspy.LasHeader(point_format=2, version="1.2")
    nag.scales, nag.offsets = [0.01] * 3, [float(int(x0)), float(int(y0)), 0.0]
    las = laspy.LasData(nag)
    las.x = x0 + k * bok + los.uniform(-r, r, len(k))
    las.y = y0 + (a.shape[0] - 1 - w) * bok + los.uniform(-r, r, len(w))
    las.z = a[w, k]
    las.red = las.green = las.blue = (cien[w, k] * 65535).astype(np.uint16)
    las.classification = np.full(len(w), 2, np.uint8)
    las.write(cel)
    return len(w)


def znajdz_konwerter(podany):
    if podany:
        p = Path(podany).expanduser()
        return p.resolve() if p.is_file() else None
    for wzor in ("PotreeConverter*/**/PotreeConverter.exe", "PotreeConverter*/**/PotreeConverter",
                 "narzedzia/PotreeConverter/build/PotreeConverter"):
        for p in PROGRAM.glob(wzor):
            if p.is_file():
                return p
    p = shutil.which("PotreeConverter")
    return Path(p) if p else None


def main(argv=None):
    ap = argparse.ArgumentParser(description="Własne dane -> mapka dla Teren 3D")
    ap.add_argument("wejscie", help="folder z plikami .asc albo .las/.laz (albo jeden taki plik)")
    ap.add_argument("nazwa", help="nazwa mapki na liście, np. tatry")
    ap.add_argument("--krok", type=int, default=1, help="tylko .asc: co która komórka siatki (2 = 4 razy mniej punktów)")
    ap.add_argument("--cel", help="folder TEREN3D (domyślnie ten sam, który otwiera program)")
    ap.add_argument("--konwerter", help="ścieżka do programu PotreeConverter")
    o = ap.parse_args(argv)
    from teren3d_pc import folder_danych
    if not re.fullmatch(r"[\w\-]+", o.nazwa):
        sys.exit("Nazwa: tylko litery, cyfry, - i _ (bez spacji).")
    if o.krok < 1:
        sys.exit("--krok musi wynosić co najmniej 1.")
    we = Path(o.wejscie).expanduser()
    pliki = [we] if we.is_file() else sorted(p for p in we.rglob("*") if p.is_file())
    asc = [p for p in pliki if p.suffix.lower() == ".asc"]
    las = [p for p in pliki if p.suffix.lower() in (".las", ".laz")]
    if bool(asc) == bool(las):
        sys.exit(f"W {we} mają być pliki .asc albo .las/.laz (jeden rodzaj naraz). Znalezione: asc {len(asc)}, las/laz {len(las)}.")
    konw = znajdz_konwerter(o.konwerter)
    if not konw:
        sys.exit("Nie znalazłem programu PotreeConverter. Rozpakuj go obok tego skryptu albo podaj --konwerter (docs/WLASNE_DANE.md).")
    korzen = folder_danych(o.cel)
    cel = korzen / o.nazwa
    if cel.exists():
        sys.exit(f"Mapka już istnieje: {cel}. Podaj inną nazwę albo usuń stary folder.")
    korzen.mkdir(parents=True, exist_ok=True)
    # Praca na tym samym dysku co wynik (dysk systemowy bywa za mały), a gotowy folder pojawia się dopiero po udanym końcu.
    with tempfile.TemporaryDirectory(prefix=".przygotowanie_", dir=korzen) as tmp:
        tmp = Path(tmp)
        if asc:
            print(f"Arkusze NMT: {len(asc)}", flush=True)
            (tmp / "laz").mkdir()
            # Arkusz w całości w pamięci (ok. 0,5 GB na proces), stąd najwyżej 8 naraz.
            with ProcessPoolExecutor(min(8, os.cpu_count() or 1)) as ex:
                zad = [(p, str(tmp / "laz" / f"{i:05d}.laz"), o.krok) for i, p in enumerate(asc)]
                n = 0
                for i, ile in enumerate(ex.map(asc_na_laz, zad), 1):
                    n += ile
                    print(f"  {i}/{len(asc)}  {n / 1e6:.1f} mln punktów", flush=True)
            if not n:
                sys.exit("Pliki nie zawierają żadnych wysokości.")
            zrodla = [str(tmp / "laz")]
        else:
            print(f"Chmury punktów: {len(las)}", flush=True)
            zrodla = [str(p.resolve()) for p in las]
        print("Układam mapkę (PotreeConverter)...", flush=True)
        wyn = tmp / "wynik"
        # rgb i BROTLI: przeglądarka używa tylko położenia i koloru; plik wychodzi ok. 4 razy mniejszy.
        r = subprocess.run([str(konw), *zrodla, "-o", str(wyn), "--encoding", "BROTLI", "--attributes", "rgb", "--compress-chunks"],
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
        if r.returncode or not all((wyn / n).is_file() for n in ("metadata.json", "hierarchy.bin", "octree.bin")):
            sys.exit("PotreeConverter nie dał wyniku:\n" + r.stdout[-1500:])
        if asc:      # znak dla przeglądarki: w punktach jest samo cieniowanie (Potree pomija nieznane pola)
            meta = json.loads((wyn / "metadata.json").read_text(encoding="utf-8"))
            meta["teren3d"] = {"kolor": "cieniowanie"}
            (wyn / "metadata.json").write_text(json.dumps(meta), encoding="utf-8")
        cel.mkdir()
        for n in ("metadata.json", "hierarchy.bin", "octree.bin"):
            (wyn / n).rename(cel / n)
    print(f"Gotowe: {cel} ({sum(p.stat().st_size for p in cel.iterdir()) / 1e6:.0f} MB)")


if __name__ == "__main__":
    main()
