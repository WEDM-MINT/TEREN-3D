"""Czy w gicie jest wszystko, czego potrzebuje przeglądarka (#5): reguła "build/" pomijała potree.js i mapa była czarna."""
import subprocess
from pathlib import Path

G = Path(__file__).resolve().parents[1]      # git wołany z głównego folderu: w blokadzie przed commitem GIT_DIR psuje ścieżki z podfolderu
A = "android/app/src/main/assets"
w_gicie = set(subprocess.run(["git", "ls-files", "-z", "--", A], cwd=G, check=True, capture_output=True, text=True).stdout.split("\0")) - {""}
na_dysku = {p.relative_to(G).as_posix() for p in (G / A).rglob("*") if p.is_file()}
assert A + "/potree/build/potree/potree.js" in w_gicie
assert na_dysku <= w_gicie, f"poza gitem: {sorted(na_dysku - w_gicie)[:10]}"
print("test_komplet: OK")
