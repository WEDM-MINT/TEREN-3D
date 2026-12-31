"""Pakowanie i pobieranie mapki przez lokalny serwer (bez internetu), ze wznowieniem. python3 testy/test_mapki.py"""
import hashlib, json, os, sys, tempfile, threading, zipfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import mapki, teren3d_pc

with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    zr, wyd, cel = d / "zrodlo", d / "wyd" / "w", d / "TEREN3D"
    zr.mkdir(); cel.mkdir()
    dane = {"metadata.json": b"{}", "hierarchy.bin": os.urandom(500), "octree.bin": os.urandom(25_000)}
    for n, b in dane.items():
        (zr / n).write_bytes(b)
    spis = mapki.spakuj(zr, "proba", wyd, czesc=10_000)
    assert [c["bajty"] for c in spis] == [2, 500, 10_000, 10_000, 5_000]
    s = teren3d_pc.zrob_serwer(d / "wyd")
    threading.Thread(target=s.serve_forever, daemon=True).start()
    adres = f"http://127.0.0.1:{s.server_port}/dane/w/"
    # stan po przerwaniu: pierwsza część dołączona z resztką drugiej, druga pobrana do połowy
    tmp = cel / ".pobieranie_proba"; tmp.mkdir()
    (tmp / "octree.bin").write_bytes(dane["octree.bin"][:10_000] + b"resztka")
    (tmp / "proba.octree.bin.002").write_bytes(dane["octree.bin"][10_000:14_000])
    mapki.pobierz("proba", cel, adres)
    for n, b in dane.items():
        assert (cel / "proba" / n).read_bytes() == b, n
    assert teren3d_pc.chmury(cel) == ["proba"] and not tmp.exists()
    # uszkodzona część nie może wejść do mapki
    (wyd / "proba.octree.bin.003").write_bytes(os.urandom(5_000))
    (cel / "proba").rename(d / "stara")
    try:
        mapki.pobierz("proba", cel, adres)
        raise AssertionError("uszkodzona część przeszła")
    except SystemExit as e:
        assert "Uszkodzony" in str(e)
    assert not (cel / "proba").exists()
    # paczka z opisami (#48): rozpakowana obok mapek, obcy plik w środku nie przechodzi
    for nazwa, dobra in (("podpisy/nazwy.json", True), ("../obcy.txt", False)):
        with zipfile.ZipFile(wyd / "opisy.zip", "w") as z:
            z.writestr(nazwa, "{}")
        b = (wyd / "opisy.zip").read_bytes()
        (wyd / "opisy.spis.json").write_text(json.dumps([{"bajty": len(b), "sha256": hashlib.sha256(b).hexdigest()}]))
        try:
            mapki.pobierz_opisy(cel, adres)
            assert dobra and (cel / nazwa).read_text() == "{}"
        except SystemExit as e:
            assert not dobra and "Błędna" in str(e)
    assert not (d / "obcy.txt").exists()
    # pokrycie arkuszami (#49): łatka idzie ze swoim arkuszem, spis programu tylko z tego, co pobrane
    ark = [{"nazwa": n, "min": [0, 0], "max": [1, 1], "bajty": 1, "miejsca": ["X"]} for n in ("M-33-44-C", "M-33-57-B", "M-33-57-B-latka")]
    for a in ark:
        mapki.spakuj(zr, a["nazwa"], wyd, czesc=10_000)
    (wyd / "pokrycie.spis.json").write_text(json.dumps(ark))
    mapki.pobierz_pokrycie(cel, "2", adres)
    ma = lambda: [a["nazwa"] for a in json.loads((cel / "pokrycie/spis.json").read_text())]
    assert ma() == ["M-33-57-B", "M-33-57-B-latka"]
    mapki.pobierz_pokrycie(cel, "karkonosze", adres)
    assert ma() == [a["nazwa"] for a in ark] and (cel / "pokrycie/M-33-44-C/octree.bin").read_bytes() == dane["octree.bin"]
    assert mapki.wybor_arkuszy(ark, "wszystko") == ma(), ma()
    assert not any("pokrycie" in c for c in teren3d_pc.chmury(cel)), teren3d_pc.chmury(cel)
    s.shutdown()
print("test_mapki: OK")
