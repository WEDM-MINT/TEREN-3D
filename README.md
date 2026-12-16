# Teren 3D

Oglądanie terenu w 3D z chmur punktów na komputerze i telefonie. **Działa bez internetu:** dane leżą na Twoim dysku albo w telefonie.

Projekt hobbystyczny, pisany przez agenta AI. Oparty na [Potree](https://github.com/potree/potree).

![Śnieżka, widok z programu](docs/obrazy/sniezka.jpg)

| Całe polskie Sudety, 1,3 mld punktów | Karkonosze, kolory wysokości |
|---|---|
| ![Sudety z góry i panel kolorów](docs/obrazy/sudety.jpg) | ![Karkonosze w kolorach](docs/obrazy/karkonosze.jpg) |
| **To samo miejsce w szarościach** | **Kotły Wielkiego i Małego Stawu** |
| ![Karkonosze w szarościach](docs/obrazy/szarosci.jpg) | ![Kotły polodowcowe](docs/obrazy/kotly.jpg) |

Układ na telefonie. Przyciski znikają w czasie oglądania, stuknięcie w mapę je przywraca:

<img src="docs/obrazy/telefon.jpg" width="260" alt="Telefon: widok mapy"> <img src="docs/obrazy/telefon_kolory.jpg" width="260" alt="Telefon: panel kolorów">

## Uruchomienie na komputerze

**Windows** (niczego nie trzeba instalować):

1. Pobierz `Teren3D-Windows.zip` z działu Releases i rozpakuj. Mapka Śnieżki jest w środku.
2. Kliknij dwa razy `Teren3D.bat`. Gdy Windows ostrzeże przed nieznanym programem, wybierz "Więcej informacji", a potem "Uruchom mimo to".
3. Całe Sudety pobiera `Pobierz_Sudety.bat` (punkt co 2 m, 9,3 GB) albo `Pobierz_Sudety_1m.bat` (punkt co 1 m, 34,5 GB, najwięcej szczegółów). Przerwane pobieranie można uruchomić jeszcze raz, ruszy od tego samego miejsca.

**Linux** (wystarczy Python 3.9 lub nowszy, bez dodatkowych bibliotek):

1. Pobierz repozytorium.
2. Pobierz mapkę: `python3 mapki.py pobierz sniezka` albo `python3 mapki.py pobierz sudety` (dokładniejsza wersja: `sudety_1m`).
3. Uruchom: `python3 teren3d_pc.py`

Internet jest potrzebny tylko do pobrania.

Program otworzy się w przeglądarce. Lewy przycisk myszy przesuwa, prawy obraca, kółko przybliża miejsce pod kursorem.

Przycisk "Kolory" przełącza szarości i kolory wysokości. Suwak ustawia zakres wysokości, a "Dopasuj do widoku" dobiera go do tego, co widać na ekranie.

## Uruchomienie na telefonie (Android 11 lub nowszy)

1. Zainstaluj plik APK z działu Releases.
2. Pobierz mapkę na komputerze (jak wyżej) i skopiuj jej folder (np. `TEREN3D/sniezka`) do folderu `TEREN3D` w pamięci telefonu.
3. Uruchom aplikację i zezwól na dostęp do plików. Bez tego nie odczyta folderu z mapkami.

Aplikacja nie ma uprawnienia do internetu, więc niczego nie wysyła ani nie pobiera i nie aktualizuje się sama. Nową wersję instaluje się po usunięciu starej, mapki w folderze `TEREN3D` zostają. Pobieraj ją tylko z działu Releases tego repozytorium.

Jeden palec rozgląda się, dwa palce przesuwają i przybliżają, kółko "idź" służy do chodzenia. Aplikacja pokazuje też Twoją pozycję z GPS.

## Gotowe mapki

| Nazwa | Obszar | Punkty | Rozmiar |
|---|---|---|---|
| `sniezka` | polska strona Śnieżki, punkt co 1 m | 8,9 mln | 60 MB |
| `sudety` | polskie Sudety, punkt co 2 m | 1,3 mld | 9,3 GB |
| `sudety_1m` | polskie Sudety, punkt co 1 m | 5,2 mld | 34,5 GB |

To sam grunt, bez drzew i budynków. Źródło danych: GUGiK, geoportal.gov.pl (numeryczny model terenu). Dane przetworzone: zamienione na punkty z cieniowaniem terenu, mapka `sudety` przerzedzona, `sniezka` i `sudety_1m` mają wszystkie punkty.

## Własne dane

Instrukcja krok po kroku: [docs/WLASNE_DANE.md](docs/WLASNE_DANE.md).

## Licencja

Kod: MIT. Potree i dołączone biblioteki mają własne licencje w folderach `android/app/src/main/assets/potree`.
