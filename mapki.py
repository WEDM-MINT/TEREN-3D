#!/usr/bin/env python3
"""Gotowe mapki (Śnieżka, Sudety co 2 m i co 1 m - #7) z wydania na GitHubie (zgłoszenie #1, 2026-12-16).

    python mapki.py pobierz sniezka            pobiera do folderu TEREN3D; przerwane pobieranie można wznowić tym samym poleceniem
    python mapki.py pobierz opisy              drogi, nazwy, szlaki, obiekty i woda na mapki Sudetów (#48)
    python mapki.py pobierz pokrycie           drzewa, budynki i linie; pyta, które arkusze (--arkusze wszystko | karkonosze | M-33-44-C,...) (#49)
    python mapki.py spakuj FOLDER NAZWA CEL    (dla autora) dzieli mapkę na pliki do wydania

GitHub przyjmuje w wydaniu pliki poniżej 2 GiB, dlatego octree.bin jest dzielony na części.
"""
import argparse
import hashlib
import json
import re
import shutil
import sys
import urllib.request
import zipfile
from pathlib import Path

ADRES = "https://github.com/WEDM-MINT/TEREN-3D/releases/download/mapki-1/"
ADRES_POKRYCIA = "https://github.com/WEDM-MINT/TEREN-3D/releases/download/pokrycie-1/"
KARKONOSZE = ("M-33-44-C", "M-33-44-D", "M-33-43-D", "M-33-56-B")
CZESC = 1_900_000_000
BLOK = 1 << 20
PLIKI = ("metadata.json", "hierarchy.bin", "octree.bin")


def suma(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while b := f.read(BLOK):
            h.update(b)
    return h.hexdigest()


def spakuj(folder, nazwa, cel, czesc=CZESC):
    folder, cel = Path(folder), Path(cel)
    cel.mkdir(parents=True, exist_ok=True)
    spis = []
    for n in PLIKI:
        zostalo, i = (folder / n).stat().st_size, 0
        with open(folder / n, "rb") as f:
            while zostalo > 0:
                i += 1
                p = cel / f"{nazwa}.{n}.{i:03d}"
                h, ile = hashlib.sha256(), min(czesc, zostalo)
                with open(p, "wb") as w:
                    brak = ile
                    while brak:
                        b = f.read(min(BLOK, brak))
                        if not b:
                            raise OSError(f"plik skrócił się w trakcie: {folder / n}")
                        w.write(b)
                        h.update(b)
                        brak -= len(b)
                spis.append({"plik": p.name, "do": n, "bajty": ile, "sha256": h.hexdigest()})
                zostalo -= ile
    (cel / f"{nazwa}.spis.json").write_text(json.dumps(spis, indent=1), encoding="utf-8")
    return spis


def pobierz_czesc(url, cel, bajty):
    """Dopisuje brakującą część pliku (wznawianie przez Range)."""
    jest = cel.stat().st_size if cel.exists() else 0
    if jest > bajty:
        cel.unlink()
        jest = 0
    if jest == bajty:
        return
    z = urllib.request.Request(url, headers={"User-Agent": "Teren3D", **({"Range": f"bytes={jest}-"} if jest else {})})
    with urllib.request.urlopen(z, timeout=60) as r:
        if jest and r.status != 206:      # serwer oddał całość, zaczynamy od zera
            jest = 0
        with open(cel, "ab" if jest else "wb") as f:
            while b := r.read(BLOK):
                f.write(b)
                jest += len(b)
                print(f"\r  {cel.name}: {jest / 1e6:.0f} / {bajty / 1e6:.0f} MB", end="", flush=True)
    print()


def pobierz(nazwa, korzen, adres=ADRES):
    cel, tmp = korzen / nazwa, korzen / f".pobieranie_{nazwa}"
    if cel.exists():
        sys.exit(f"Mapka już jest: {cel}")
    with urllib.request.urlopen(adres + f"{nazwa}.spis.json", timeout=60) as r:
        spis = json.load(r)
    if any("/" in c["plik"] or "\\" in c["plik"] or c["do"] not in PLIKI for c in spis):
        sys.exit("Błędny spis plików.")
    tmp.mkdir(parents=True, exist_ok=True)
    razem = sum(c["bajty"] for c in spis)
    # Część jest kasowana zaraz po dołączeniu, więc potrzeba miejsca na całość i jedną część.
    gotowe = sum(p.stat().st_size for p in tmp.iterdir())
    if shutil.disk_usage(tmp).free < razem - gotowe + max(c["bajty"] for c in spis):
        sys.exit(f"Za mało miejsca na dysku: mapka ma {razem / 1e9:.1f} GB i do tego trzeba ok. 2 GB zapasu.")
    poczatek = dict.fromkeys(PLIKI, 0)
    for c in spis:
        calosc, od = tmp / c["do"], poczatek[c["do"]]
        poczatek[c["do"]] += c["bajty"]
        if calosc.exists() and calosc.stat().st_size >= od + c["bajty"]:
            continue                       # dołączona przy poprzedniej próbie
        p = tmp / c["plik"]
        pobierz_czesc(adres + c["plik"], p, c["bajty"])
        if p.stat().st_size != c["bajty"]:
            sys.exit("Pobieranie przerwane. Uruchom to samo polecenie jeszcze raz, a ruszy od tego miejsca.")
        if suma(p) != c["sha256"]:
            p.unlink()
            sys.exit(f"Uszkodzony plik {c['plik']}. Uruchom to samo polecenie jeszcze raz.")
        with open(calosc, "r+b" if calosc.exists() else "wb") as w, open(p, "rb") as f:
            w.seek(od)                     # nie "ab": po przerwanym dołączaniu nadpisujemy resztkę
            w.truncate()
            shutil.copyfileobj(f, w, BLOK)
        p.unlink()
    tmp.rename(cel)
    print(f"Gotowe: {cel}")


def pobierz_opisy(korzen, adres=ADRES):
    """opisy.zip -> TEREN3D/podpisy i TEREN3D/woda; program pokazuje je na każdej mapce. Nowsza paczka zastępuje pliki starej."""
    with urllib.request.urlopen(adres + "opisy.spis.json", timeout=60) as r:
        c = json.load(r)[0]
    p = korzen / ".pobieranie_opisy.zip"
    pobierz_czesc(adres + "opisy.zip", p, c["bajty"])
    if p.stat().st_size != c["bajty"]:
        sys.exit("Pobieranie przerwane. Uruchom to samo polecenie jeszcze raz, a ruszy od tego miejsca.")
    if suma(p) != c["sha256"]:
        p.unlink()
        sys.exit("Uszkodzony plik opisy.zip. Uruchom to samo polecenie jeszcze raz.")
    with zipfile.ZipFile(p) as z:
        if any(n.split("/")[0] not in ("podpisy", "woda") or ".." in n.split("/") or "\\" in n or ":" in n for n in z.namelist()):
            sys.exit("Błędna paczka z opisami.")
        z.extractall(korzen)
    p.unlink()
    print(f"Gotowe: opisy w {korzen}")


def wybor_arkuszy(spis, tekst):
    """"wszystko", "karkonosze" albo numery z listy lub nazwy arkuszy po przecinku -> nazwy arkuszy."""
    t = tekst.strip().lower()
    if t in ("wszystko", "karkonosze"):
        return [a["nazwa"] for a in spis if t == "wszystko" or a["nazwa"] in KARKONOSZE]
    nazwy, wynik = {a["nazwa"].lower(): a["nazwa"] for a in spis}, []
    for x in t.replace(",", " ").split():
        n = spis[int(x) - 1]["nazwa"] if x.isdecimal() and 0 < int(x) <= len(spis) else nazwy.get(x)
        if not n:
            sys.exit(f"Nie ma takiego arkusza: {x}")
        wynik += [n, *(b for b in nazwy.values() if b.startswith(n + "-latka"))]      # łatka uzupełnia dziurę w swoim arkuszu
    return list(dict.fromkeys(wynik))


def pobierz_pokrycie(korzen, arkusze=None, adres=ADRES_POKRYCIA):
    """Arkusze drzew, budynków i linii -> TEREN3D/pokrycie. Spis dla programu powstaje po każdym arkuszu, więc widać już to, co pobrane."""
    with urllib.request.urlopen(adres + "pokrycie.spis.json", timeout=60) as r:
        spis = json.load(r)
    if any(not re.fullmatch(r"[A-Za-z0-9-]+", a["nazwa"]) for a in spis):
        sys.exit("Błędny spis arkuszy.")
    f = korzen / "pokrycie"
    f.mkdir(exist_ok=True)
    if arkusze is None:
        for i, a in enumerate(spis, 1):
            print(f"{i:3}. {a['nazwa']:16}{a['bajty'] / 1e9:5.1f} GB  {', '.join(a['miejsca'])}{'  (jest)' if (f / a['nazwa']).exists() else ''}")
        print(f"Razem {sum(a['bajty'] for a in spis) / 1e9:.0f} GB. Pobrać można po kawałku, w dowolnej kolejności.")
        arkusze = input("Numery po przecinku, karkonosze albo wszystko: ")
    for n in wybor_arkuszy(spis, arkusze):
        if not (f / n).exists():
            print(n)
            pobierz(n, f, adres)
        jest = [{k: a[k] for k in ("nazwa", "min", "max")} for a in spis if (f / a["nazwa"]).is_dir()]
        (f / "spis.json.tmp").write_text(json.dumps(jest), encoding="utf-8")
        (f / "spis.json.tmp").replace(f / "spis.json")
    print(f"Gotowe: pokrycie w {f}")


def main():
    # Przenośny Python z paczki dla Windows nie szuka modułów obok skryptu (#5).
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from teren3d_pc import folder_danych
    a = argparse.ArgumentParser(description="Gotowe mapki dla Teren 3D")
    s = a.add_subparsers(dest="co", required=True)
    p = s.add_parser("pobierz")
    p.add_argument("nazwa", choices=["sniezka", "sudety", "sudety_1m", "opisy", "pokrycie"])
    p.add_argument("--cel", help="folder TEREN3D (domyślnie ten sam, który otwiera program)")
    p.add_argument("--arkusze", help="do pokrycia: wszystko, karkonosze albo nazwy po przecinku; bez tego program zapyta")
    p = s.add_parser("spakuj")
    for n in ("folder", "nazwa", "cel"):
        p.add_argument(n)
    o = a.parse_args()
    if o.co == "spakuj":
        for c in spakuj(o.folder, o.nazwa, o.cel):
            print(c["plik"], c["bajty"])
    else:
        korzen = folder_danych(o.cel)
        korzen.mkdir(parents=True, exist_ok=True)
        try:
            if o.nazwa == "pokrycie":
                pobierz_pokrycie(korzen, o.arkusze)
            else:
                pobierz_opisy(korzen) if o.nazwa == "opisy" else pobierz(o.nazwa, korzen)
        except OSError as e:
            sys.exit(f"\nNie udało się pobrać ({e}). Uruchom to samo polecenie jeszcze raz, a ruszy od tego miejsca.")


if __name__ == "__main__":
    main()
