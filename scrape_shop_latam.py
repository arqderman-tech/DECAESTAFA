"""Scraper Shopify Decathlon LatAm (uy/py/sv/pa).

Mismo truco que scrape_ar_fast.py: URL + '.json' devuelve el producto
Shopify con variants (price, sku, barcode=EAN/GTIN).

Salida: {pais}_fast_progress.json con formato compatible con
build_compare.py -> {url: {modelo, precio, moneda, nombre, url, foto, gtins}}
El match se hace por EAN (barcode) -> modelo AR via fallback en agregar().
"""
import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from curl_cffi import requests as cr

BASE = Path(__file__).parent
WORKERS = 2
DELAY = 1.0

DOMINIOS = {"uy": "com.uy", "py": "com.py", "sv": "com.sv", "pa": "com.pa"}
MONEDAS = {"uy": "UYU", "py": "PYG", "sv": "USD", "pa": "USD"}


def fetch(url, intentos=3):
    for i in range(intentos):
        try:
            r = cr.get(url + ".json", impersonate="chrome", timeout=40)
            if r.status_code == 200 and '"product"' in r.text[:400]:
                return r.json()
            if r.status_code in (403, 429):
                time.sleep(15 * (i + 1))
                continue
        except Exception:
            pass
        time.sleep(3 * (i + 1))
    return None


def extraer(data, url, moneda):
    p = data.get("product", {})
    if not p:
        return None
    nombre = (p.get("title") or "").strip()
    images = p.get("images") or []
    foto = images[0].get("src") if images else None
    variants = p.get("variants") or []

    gtins = []
    precios = []
    for v in variants:
        if not v.get("available", True):
            continue
        pr = v.get("price")
        if pr:
            try:
                precios.append(float(pr))
            except (TypeError, ValueError):
                pass
        bc = str(v.get("barcode") or "").strip()
        if re.fullmatch(r"\d{8,14}", bc):
            gtins.append(bc)
        sku = str(v.get("sku") or "").strip()
        if re.fullmatch(r"\d{6,8}", sku):
            gtins.append(sku)
    if not precios:
        return None

    # modelo desde el handle si existe (raro en Shopify LatAm)
    modelo = None
    m = re.search(r"m(\d{6,})", url)
    if m:
        modelo = m.group(1)

    return {
        "modelo": modelo,
        "precio": min(precios),
        "moneda": moneda,
        "nombre": nombre,
        "url": url,
        "foto": foto,
        "gtins": sorted(set(gtins)),
        "disponible": True,
    }


def main(pais):
    urls = json.load(open(BASE / f"{pais}_candidatas.json", encoding="utf-8"))
    prog = BASE / f"{pais}_fast_progress.json"
    hechos = {}
    if prog.exists():
        hechos = {u: v for u, v in json.load(open(prog, encoding="utf-8")).items()
                  if v and not v.get("error")}
        print("reanuda:", len(hechos), flush=True)
    pend = [u for u in urls if u not in hechos]
    print(f"{pais}: {len(pend)} pendientes de {len(urls)}", flush=True)

    moneda = MONEDAS[pais]
    done = 0
    consec_fail = 0

    def work(u):
        data = fetch(u)
        time.sleep(DELAY)
        if not data:
            return u, {"error": True}
        info = extraer(data, u, moneda)
        return u, info if info else {"error": True}

    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        for u, info in ex.map(work, pend):
            if info and not info.get("error"):
                hechos[u] = info
                consec_fail = 0
            else:
                consec_fail += 1
                if consec_fail >= 40:
                    print("muchos fallos - pausa 10 min", flush=True)
                    time.sleep(600)
                    consec_fail = 0
            done += 1
            if done % 50 == 0:
                print(f"{pais} ok/fetch: {done}/{len(pend)}", flush=True)
                json.dump(hechos, open(prog, "w", encoding="utf-8"), ensure_ascii=False)

    json.dump(hechos, open(prog, "w", encoding="utf-8"), ensure_ascii=False)
    ok = sum(1 for v in hechos.values() if v and not v.get("error"))
    print(f"{pais} terminado: {ok} paginas ok", flush=True)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "uy")
