#!/usr/bin/env python3
"""Paczka Teren3D-Windows.zip do wydania: program, przenośny Python i mapka Śnieżki (zgłoszenie #5, 2026-12-16).

    python3 zrob_paczke_windows.py PYTHON_EMBED.zip FOLDER_SNIEZKA CEL.zip

Powód: na zwykłym Windowsie nie ma Pythona (sprawdzone na laptopie), a ma wystarczyć rozpakowanie i dwuklik.
PYTHON_EMBED.zip: https://www.python.org/ftp/python/3.13.11/python-3.13.11-embed-amd64.zip
"""
import subprocess
import sys
import zipfile
from pathlib import Path

PROGRAM = Path(__file__).resolve().parent
PLIKI = ["Teren3D.bat", "Pobierz_Sudety.bat", "Pobierz_Sudety_1m.bat", "Pobierz_Opisy.bat", "Pobierz_Drzewa_i_Budynki.bat", "teren3d_pc.py", "mapki.py", "przygotuj_dane.py", "wymagania_dane.txt",
         "README.md", "LICENSE", "docs/WLASNE_DANE.md", "docs/obrazy", "android/app/src/main/assets"]


def main():
    python, sniezka, cel = map(Path, sys.argv[1:4])
    # Tylko pliki z gita: w folderze mogą leżeć rzeczy robocze.
    lista = subprocess.run(["git", "ls-files", "-z", "--", *PLIKI], cwd=PROGRAM, check=True, capture_output=True, text=True).stdout.split("\0")
    lista = [n for n in lista if n]
    brak = [p for p in PLIKI if not any(n == p or n.startswith(p + "/") for n in lista)]
    if brak:
        sys.exit(f"Nie ma w gicie: {brak}")
    with zipfile.ZipFile(cel, "w", zipfile.ZIP_DEFLATED) as z:
        for n in lista:
            z.write(PROGRAM / n, f"Teren3D/{n}")
        with zipfile.ZipFile(python) as py:
            for i in py.infolist():
                z.writestr(f"Teren3D/python/{i.filename}", py.read(i))
        for n in ("metadata.json", "hierarchy.bin", "octree.bin"):
            z.write(sniezka / n, f"Teren3D/TEREN3D/sniezka/{n}", zipfile.ZIP_STORED)   # dane są już spakowane
    print(cel, f"{cel.stat().st_size / 1e6:.0f} MB")


if __name__ == "__main__":
    main()
