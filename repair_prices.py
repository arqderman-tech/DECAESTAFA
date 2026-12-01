"""Re-baja las URLs ya scrapeadas para corregir precio (variante correcta) y gtins.

Uso: python repair_prices.py [es|fr|de|all]
Actualiza *_fast_progress.json in-place. Rate-limit aware via fetch() de scrape_es_fast.
"""
import json
import sys
import time
from pathlib import Path

import scrape_es_fast as s

BASE = Path(__file__).parent
PAISES = sys.argv[1:] or ["es", "fr", "de"]
if PAISES == ["all"]:
    PAISES = ["es", "fr", "de"]

DELAY = 3.0

for pais in PAISES:
    prog_path = BASE / f"{pais}_fast_progress.json"
    if not prog_path.exists():
        continue
    hechos = json.load(open(prog_path, encoding="utf-8"))
    ok = [u for u, v in hechos.items() if v and not v.get("error")]
    print(f"{pais.upper()}: {len(ok)} paginas por reparar", flush=True)
    hechos_nuevos = {}
    fails = 0
    for i, u in enumerate(ok):
        html = s.fetch(u)
        time.sleep(DELAY)
        if not html:
            fails += 1
            if fails >= 30:
                print(f"{pais.upper()}: demasiados fallos, pauso 10 min", flush=True)
                time.sleep(600)
                fails = 0
            continue  # conserva la entrada vieja
        nuevo = s.extraer(html, u)
        # conservar campos que ya estaban si la nueva extraccion falla
        for k in ("precio", "nombre", "foto", "disponible", "gtins"):
            if nuevo.get(k) in (None, []):
                nuevo[k] = hechos[u].get(k)
        hechos[u] = nuevo
        hechos_nuevos[u] = nuevo
        fails = 0
        if (i + 1) % 25 == 0:
            print(f"{pais.upper()}: {i+1}/{len(ok)}", flush=True)
            json.dump(hechos, open(prog_path, "w", encoding="utf-8"), ensure_ascii=False)
    json.dump(hechos, open(prog_path, "w", encoding="utf-8"), ensure_ascii=False)
    print(f"{pais.upper()}: reparadas {len(hechos_nuevos)} paginas", flush=True)
