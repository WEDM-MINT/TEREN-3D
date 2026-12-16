"""Czytanie .asc i zamiana na punkty (przygotuj_dane.py), bez PotreeConvertera."""
import sys, tempfile
from pathlib import Path
import laspy, numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import przygotuj_dane as p

with tempfile.TemporaryDirectory() as d:
    for rog, x in (("center", 100.5), ("corner", 100.0)):   # oba zapisy tej samej siatki
        f = Path(d) / f"{rog}.asc"
        f.write_text(f"ncols 3\nnrows 2\nxll{rog} {x}\nyll{rog} {x + 100}\ncellsize 1\nnodata_value -9999\n10 11 12\n20 -9999 22\n")
        a, x0, y0, bok = p.czytaj_asc(f)
        assert (x0, y0, bok) == (100.5, 200.5, 1) and np.isnan(a[1, 1]) and a[0, 2] == 12
        cel = str(Path(d) / "w.laz")
        assert p.asc_na_laz((f, cel, 1)) == 5
        las = laspy.read(cel)
        g = np.asarray(las.z) < 15                          # pierwszy wiersz pliku = północ
        assert np.allclose(np.asarray(las.y)[g], 201.5, atol=0.26) and np.allclose(np.asarray(las.y)[~g], 200.5, atol=0.26)
x = np.arange(50.0)
zach, wsch = np.tile(x, (50, 1)), np.tile(-x, (50, 1))      # teren rosnący na wschód = stok zachodni, jasny przy świetle z NW
pn = np.tile(x[:, None], (1, 50))                           # rośnie na południe = stok północny, też jasny
j = lambda a: p.cieniowanie(a, 1)[25, 25]
assert abs(j(zach * 0) - 0.643) < 0.001 and j(zach * .3) > 0.643 > j(wsch * .3) and j(pn * .3) > 0.643 > j(-pn * .3)
print("test_dane: OK")
