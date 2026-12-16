# Jak przygotować własne dane

Wynikiem jest folder z trzema plikami. Ten sam folder działa na komputerze i na telefonie.

```
TEREN3D/
  moja_mapka/
    metadata.json
    hierarchy.bin
    octree.bin
```

## Co się nadaje

| Dane | Pliki | Co zobaczysz |
|---|---|---|
| NMT (numeryczny model terenu) | `.asc` (ARC/INFO ASCII GRID) | sam grunt, bez drzew i budynków; kolory ustawiasz w programie |
| Chmura punktów LiDAR | `.laz`, `.las` | teren z drzewami i budynkami, w kolorach zapisanych w pliku |

W jednym folderze trzymaj jeden rodzaj plików. Wszystkie muszą być w tym samym układzie współrzędnych.

**Układ współrzędnych:** na telefonie przyciski "Gdzie jestem" i "Śledź" działają poprawnie tylko dla danych w PL-1992 (EPSG:2180). Dane w innym układzie metrycznym, na przykład PL-2000, obejrzysz, ale pozycja GPS się nie zgodzi. Dane w stopniach się nie nadają.

## Krok 1. Pobierz dane

Dla Polski bezpłatnie z [geoportal.gov.pl](https://www.geoportal.gov.pl): dane NMT albo dane pomiarowe LiDAR. Zapisz arkusze wybranego obszaru w jednym folderze, na przykład `arkusze`. Jeśli są w ZIP, rozpakuj je.

Zacznij od jednego arkusza, żeby sprawdzić całą drogę.

## Krok 2. Zainstaluj narzędzia (raz)

1. Python 3.9 lub nowszy z [python.org](https://www.python.org/downloads/).
2. W folderze programu uruchom:
   - Windows: `py -m pip install -r wymagania_dane.txt`
   - Linux: `python3 -m venv .venv && .venv/bin/pip install -r wymagania_dane.txt`
3. [PotreeConverter](https://github.com/potree/PotreeConverter/releases) rozpakuj obok pliku `przygotuj_dane.py`, do folderu `PotreeConverter`:
   - Windows: plik `..._x64_windows.zip` z najnowszego wydania,
   - Linux: plik `PotreeConverter_2.1.2_x64_linux.zip` (nowsze wydania go nie mają) albo własna kompilacja.

## Krok 3. Przygotuj mapkę

Windows:

```
py przygotuj_dane.py arkusze moja_mapka
```

Linux:

```
.venv/bin/python przygotuj_dane.py arkusze moja_mapka
```

Mapka trafi do folderu `TEREN3D` obok programu, a gdy go tam nie ma, do `TEREN3D` w folderze domowym. Inne miejsce podasz opcją `--cel`.

Duży obszar z plików `.asc` zmniejszysz opcją `--krok 2`. Bierze co drugi punkt w obu kierunkach, czyli 4 razy mniej.

Orientacyjnie: 3 arkusze NMT z okolic Śnieżki (8,9 mln punktów) to ok. 10 s pracy na szybkim komputerze i 60 MB wyniku.

W czasie pracy potrzeba na dysku kilka razy więcej miejsca, niż zajmie wynik.

## Krok 4. Otwórz

- **Komputer:** uruchom program i wybierz mapkę z listy.
- **Telefon:** podłącz go kablem USB, w trybie przesyłania plików skopiuj cały folder `moja_mapka` do folderu `TEREN3D` w pamięci telefonu i w aplikacji naciśnij "Odśwież listę".

## Gdy coś nie działa

| Objaw | Co zrobić |
|---|---|
| Mapki nie ma na liście | sprawdź, czy trzy pliki leżą w `TEREN3D/nazwa/`, a nie głębiej |
| "Nie znalazłem programu PotreeConverter" | rozpakuj go obok skryptu albo podaj `--konwerter ścieżka` |
| "mają być pliki .asc albo .las/.laz" | rozdziel rodzaje plików do osobnych folderów |
| Teren jest rozrzucony albo bardzo mały | w folderze są arkusze z różnych miejsc lub układów współrzędnych |

Publikując mapkę z danych GUGiK, podaj źródło: "Źródło danych: GUGiK, geoportal.gov.pl".
