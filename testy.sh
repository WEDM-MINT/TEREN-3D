#!/bin/bash
# Testy bez sieci. test_dane wymaga numpy i laspy (wymagania_dane.txt).
set -e
cd "$(dirname "$0")"
for t in test_pc test_komplet test_mapki test_dane; do "${PY:-python3}" testy/$t.py; done
