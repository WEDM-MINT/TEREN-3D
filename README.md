# Teren 3D

Oglądanie terenu w 3D z chmur punktów na komputerze i telefonie. **Działa bez internetu:** dane leżą na Twoim dysku albo w telefonie.

Projekt hobbystyczny, pisany przez agenta AI. Oparty na [Potree](https://github.com/potree/potree).

![Śnieżka z Równi pod Śnieżką, widok "Stań tutaj"](docs/obrazy/stoj.jpg)

| Całe polskie Sudety, 5,2 mld punktów | Karkonosze: szlaki, schroniska, potoki |
|---|---|
| ![Sudety z góry](docs/obrazy/sudety.jpg) | ![Karkonosze ze szlakami](docs/obrazy/karkonosze.jpg) |
| **Nocne niebo na wybrany dzień i godzinę** | **Które stoki oświetla Słońce o wybranej porze** |
| ![Niebo nad Śnieżką](docs/obrazy/noc.jpg) | ![Nasłonecznienie stoków](docs/obrazy/slonce.jpg) |
| **Tereny zalewowe koło Jeleniej Góry** | **Szarości: widać każdy żleb i ścieżkę** |
| ![Tereny zalewowe](docs/obrazy/woda.jpg) | ![Kotły Małego i Wielkiego Stawu](docs/obrazy/szarosci.jpg) |

Układ na telefonie. Przyciski znikają w czasie oglądania, stuknięcie w mapę je przywraca:

<img src="docs/obrazy/telefon.jpg" width="260" alt="Telefon: szlaki w Karkonoszach"> <img src="docs/obrazy/telefon_noc.jpg" width="260" alt="Telefon: niebo nad Śnieżką">

## Co potrafi

- **Stań tutaj:** wskazujesz miejsce i oglądasz okolicę oczami stojącego tam człowieka. Można chodzić i przybliżać jak lornetką.
- **Niebo:** gwiazdy, gwiazdozbiory, planety, Słońce i Księżyc dla dowolnej daty i godziny, także jako film z przyspieszonym czasem.
- **Słońce:** pokazuje, które stoki są o danej godzinie zwrócone do Słońca, a które od niego. Nie liczy cienia rzucanego przez góry.
- **Opisy:** drogi, koleje, szlaki piesze po obu stronach granicy, schroniska, skały, zamki, wieże widokowe, noclegi, rzeki, jeziora i tereny zalewowe.
- **Obiektyw:** ogniskowa od 14 do 400 mm.
- **Kolory:** szarości albo kolory wysokości z suwakiem zakresu.
- **Satelita:** otwiera to samo miejsce w mapach Google. To jedyny przycisk, który korzysta z internetu, i tylko po naciśnięciu.

### Drzewa i budynki

Drzewa, budynki i linie energetyczne z pomiaru laserowego pobiera się osobno, bo dla całych Sudetów mają ok. 70 GB. Są podzielone na arkusze, więc można wziąć tylko swoją okolicę: `Pobierz_Drzewa_i_Budynki.bat` albo `python3 mapki.py pobierz pokrycie` pokaże listę arkuszy z miejscowościami i zapyta, które pobrać. Kłodzko z twierdzą i las nad Karpaczem:

| | |
|---|---|
| ![Kłodzko z twierdzą](docs/obrazy/twierdza.jpg) | ![Las w Karkonoszach](docs/obrazy/las.jpg) |

## Uruchomienie na komputerze

**Windows** (niczego nie trzeba instalować):

1. Pobierz `Teren3D-Windows.zip` z działu Releases i rozpakuj. Mapka Śnieżki jest w środku.
2. Kliknij dwa razy `Teren3D.bat`. Gdy Windows ostrzeże przed nieznanym programem, wybierz "Więcej informacji", a potem "Uruchom mimo to".
3. Całe Sudety pobiera `Pobierz_Sudety.bat` (punkt co 2 m, 9,3 GB) albo `Pobierz_Sudety_1m.bat` (punkt co 1 m, 34,5 GB, najwięcej szczegółów). Drogi, szlaki, nazwy i wodę dodaje `Pobierz_Opisy.bat` (267 MB). Przerwane pobieranie można uruchomić jeszcze raz, ruszy od tego samego miejsca.

**Linux** (wystarczy Python 3.9 lub nowszy, bez dodatkowych bibliotek):

1. Pobierz repozytorium.
2. Pobierz mapkę: `python3 mapki.py pobierz sniezka` albo `python3 mapki.py pobierz sudety` (dokładniejsza wersja: `sudety_1m`). Drogi, szlaki, nazwy i wodę dodaje `python3 mapki.py pobierz opisy`.
3. Uruchom: `python3 teren3d_pc.py`

Internet jest potrzebny tylko do pobrania i do przycisku "Satelita".

Program otworzy się w przeglądarce. Lewy przycisk myszy przesuwa, prawy obraca, kółko przybliża miejsce pod kursorem.

Przycisk "Kolory" przełącza szarości i kolory wysokości. Suwak ustawia zakres wysokości, a "Dopasuj" dobiera go do tego, co widać na ekranie.

## Uruchomienie na telefonie (Android 11 lub nowszy)

1. Zainstaluj plik APK z działu Releases.
2. Pobierz mapkę na komputerze (jak wyżej) i skopiuj jej folder (np. `TEREN3D/sniezka`) do folderu `TEREN3D` w pamięci telefonu. Opisy to foldery `podpisy` i `woda`, a drzewa i budynki to folder `pokrycie`. Kopiuje się je obok mapki.
3. Uruchom aplikację i zezwól na dostęp do plików. Bez tego nie odczyta folderu z mapkami.

Aplikacja nie ma uprawnienia do internetu, więc niczego nie wysyła ani nie pobiera i nie aktualizuje się sama. Nową wersję instaluje się po usunięciu starej, mapki w folderze `TEREN3D` zostają. Pobieraj ją tylko z działu Releases tego repozytorium.

Jeden palec rozgląda się, dwa palce przesuwają i przybliżają, kółko "idź" służy do chodzenia. Aplikacja pokazuje też Twoją pozycję z GPS.

## Gotowe mapki

| Nazwa | Obszar | Punkty | Rozmiar |
|---|---|---|---|
| `sniezka` | polska strona Śnieżki, punkt co 1 m | 8,9 mln | 60 MB |
| `sudety` | polskie Sudety, punkt co 2 m | 1,3 mld | 9,3 GB |
| `sudety_1m` | polskie Sudety, punkt co 1 m | 5,2 mld | 34,5 GB |

Do tego paczka `opisy` (267 MB): drogi, szlaki, nazwy, obiekty i woda na mapki Sudetów.

Mapki to sam grunt. Drzewa i budynki to osobne pobieranie, ok. 70 GB dla całych Sudetów. Źródło danych: GUGiK, geoportal.gov.pl (numeryczny model terenu). Dane przetworzone: zamienione na punkty z cieniowaniem terenu, mapka `sudety` przerzedzona, `sniezka` i `sudety_1m` mają wszystkie punkty.

## Własne dane

Instrukcja krok po kroku: [docs/WLASNE_DANE.md](docs/WLASNE_DANE.md).

## Źródła opisów

- Drogi, koleje, szlaki, rzeki, nazwy i obiekty: (c) autorzy [OpenStreetMap](https://www.openstreetmap.org/copyright), licencja ODbL 1.0. Wysokości szlaków po czeskiej stronie: model DMR 5G, (c) ČÚZK, CC BY 4.0.
- Tereny zalewowe: mapy zagrożenia powodziowego, Wody Polskie / ISOK.
- Niebo: Astronomy Engine (Don Cross, MIT) i dane d3-celestial (Olaf Frohn, BSD), treść licencji w `android/app/src/main/assets/niebo/LICENCJE.txt`.

Opisy powstały automatycznie i mogą być nieaktualne. W terenie decydują znaki, zakazy i zdrowy rozsądek, a program nie zastępuje mapy ani nawigacji.

## Licencja

Kod: MIT. Potree i dołączone biblioteki mają własne licencje w folderach `android/app/src/main/assets/potree`.
