"""Testy teren3d_pc.py bez sieci (zgłoszenie #1). Uruchom: python3 testy/test_pc.py"""
import http.client, json, sys, tempfile, threading
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import teren3d_pc as t

with tempfile.TemporaryDirectory() as d:
    k = Path(d) / "TEREN3D"
    for n in ("góry", "las/potree", "pusty"):
        (k / n).mkdir(parents=True)
    for n in ("góry", "las/potree"):
        (k / n / "metadata.json").write_text("{}")
    dane = bytes(range(256)) * 10
    (k / "góry" / "octree.bin").write_bytes(dane)
    (Path(d) / "tajne.txt").write_text("x")
    s = t.zrob_serwer(k)
    threading.Thread(target=s.serve_forever, daemon=True).start()

    def get(u, **h):
        c = http.client.HTTPConnection("127.0.0.1", s.server_port, timeout=5)
        c.request("GET", u, headers=h)
        r = c.getresponse()
        return r.status, r.read(), r

    assert [c["nazwa"] for c in json.loads(get("/lista.json")[1])["chmury"]] == ["góry", "las/potree"]
    o = "/dane/g%C3%B3ry/octree.bin"
    assert get(o)[:2] == (200, dane)
    kod, b, r = get(o, Range="bytes=300-309")
    assert (kod, b, r.getheader("Content-Range")) == (206, dane[300:310], "bytes 300-309/2560")
    assert get(o, Range="bytes=-5")[:2] == (206, dane[-5:])
    assert get(o, Range="bytes=2550-99999")[:2] == (206, dane[2550:])
    assert get(o, Range="bytes=9999-")[0] == 416
    for zle in ("/dane/../tajne.txt", "/dane/%2e%2e/tajne.txt", "/dane/..%5Ctajne.txt", "/dane//etc/passwd", "/../teren3d_pc.py"):
        assert get(zle)[0] == 404, zle
    assert get("/lista.json", Host="obca.example")[0] == 403
    for u in ("/", "/widok.html", "/potree/build/potree/potree.js"):
        assert get(u)[0] == 200, u
    s.shutdown()
print("test_pc: OK")
