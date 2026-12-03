"""Scraper rapido Decathlon Espana.

Truco: decathlon.es bloquea HTML con Cloudflare (403) pero acepta la misma
URL con sufijo .json, que devuelve el HTML SSR completo (~500KB-1MB) con:
- JSON-LD ProductGroup + Products (nombre, precio EUR, foto, availability)
- datos embebidos RSC con "gtins":[...] por variante -> EANs reales

Entrada: es_candidatas.json (urls /es/p/ del sitemap filtradas por modelo AR)
Salida:  es_fast.json -> filas estilo ar.json, una por EAN (gtin)
"""
import json
import re
import sys
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from curl_cffi import requests as crequests

BASE = Path(__file__).parent
WORKERS = 2
DELAY = 2.0  # segundos entre requests por worker
MONEDA = "EUR"  # la setea main() segun pais
MONEDAS = {"es": "EUR", "fr": "EUR", "de": "EUR", "cl": "CLP",
           "be": "EUR", "at": "EUR", "sk": "EUR", "ch": "CHF",
           "gr": "EUR", "lv": "EUR", "nl": "EUR", "it": "EUR",
           "pt": "EUR", "uk": "GBP", "hu": "HUF", "ie": "EUR",
           "uy": "UYU", "co": "COP", "pe": "PEN", "py": "PYG",
           "sv": "USD", "pa": "USD", "mx": "MXN"}


def config(pais):
    return (BASE / f"{pais}_candidatas.json",
            BASE / f"{pais}_fast.json",
            BASE / f"{pais}_fast_progress.json")


def fetch(url, intentos=3):
    for i in range(intentos):
        try:
            r = crequests.get(url + ".json", impersonate="chrome", timeout=40)
            if r.status_code == 200 and "ld+json" in r.text:
                return r.text
            if r.status_code in (403, 429):
                # Cloudflare: backoff largo antes de reintentar
                time.sleep(20 * (i + 1))
                continue
        except Exception:
            pass
        time.sleep(3 * (i + 1))
    return None


def _toks(s):
    s = unicodedata.normalize("NFD", (s or "").lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return set(re.findall(r"[a-z0-9]+", s))


def elegir_precio(precios, nombre):
    """El JSON-LD trae un Product por variante (color/talle) con su precio.
    Cada item: {name, color, size, price}. Elegimos la variante cuyos atributos
    (color/size) mas aparecen en el nombre del grupo (refleja la variante de la
    URL). Desempate: el mas barato."""
    if not precios:
        return None
    if len({v["price"] for v in precios}) == 1:
        return precios[0]["price"]
    nt = _toks(nombre)
    best, best_score = None, -1
    for v in precios:
        desc = " ".join(str(v.get(k) or "") for k in ("name", "color", "size"))
        score = len(_toks(desc) & nt)
        if score > best_score or (score == best_score and (best is None or v["price"] < best["price"])):
            best, best_score = v, score
    return best["price"] if best else None


def extraer(html, url):
    out = {"url": url.split(".json")[0]}
    # modelo desde la URL (/m8787772 o c162c49c71m8787772)
    m = re.search(r'/m(\d{6,})', url) or re.search(r'c\d*m(\d{6,})', url)
    if m:
        out["modelo"] = m.group(1)

    # JSON-LD: nombre del grupo, precios, fotos, availability
    nombre = None
    precios = []  # (nombre_variante, precio)
    fotos = []
    disponible = False
    for mm in re.finditer(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>',
                          html, re.S):
        try:
            d = json.loads(mm.group(1))
        except Exception:
            continue
        nodes = []
        if isinstance(d, dict) and d.get("@graph"):
            nodes = d["@graph"]
        elif isinstance(d, list):
            nodes = d
        elif isinstance(d, dict):
            nodes = [d]
        for p in nodes:
            if not isinstance(p, dict):
                continue
            if p.get("@type") == "ProductGroup" and not nombre:
                nombre = (p.get("name") or "").strip()
            if p.get("@type") != "Product":
                continue
            if not nombre:
                nombre = (p.get("name") or "").strip()
            img = p.get("image")
            if img:
                fotos.append(img if isinstance(img, str) else img[0])
            off = p.get("offers") or {}
            if isinstance(off, dict):
                spec = off.get("priceSpecification") or {}
                pr = spec.get("price") if isinstance(spec, dict) else None
                pr = pr if pr is not None else off.get("price")
                if pr is not None:
                    precios.append({
                        "name": (p.get("name") or "").strip(),
                        "color": p.get("color"),
                        "size": p.get("size"),
                        "price": float(pr),
                    })
                av = str(off.get("availability", ""))
                if "InStock" in av or "PreOrder" in av or "LimitedAvailability" in av:
                    disponible = True
    out["nombre"] = nombre
    out["precio"] = elegir_precio(precios, nombre)
    out["moneda"] = MONEDA
    out["foto"] = fotos[0] if fotos else None
    out["disponible"] = disponible

    # EANs: arrays "gtins":[...] del flight data (quotes pueden venir escapadas \"gtins\")
    gtins = set()
    for gm in re.finditer(r'\\?"gtins\\?"\s*:\s*\[([^\]]*)\]', html):
        gtins.update(re.findall(r'(\d{8,14})', gm.group(1)))
    # tambien "gtin":"..." sueltos (escapados o no)
    gtins.update(re.findall(r'\\?"gtin\d*\\?"\s*:\s*\\?"(\d{8,14})\\?"', html))
    out["gtins"] = sorted(gtins)
    return out


def main(pais="es"):
    global MONEDA
    MONEDA = MONEDAS.get(pais, "EUR")
    IN, OUT, PROG = config(pais)
    urls = json.load(open(IN, encoding="utf-8"))
    hechos = {}
    if PROG.exists():
        hechos = {u: v for u, v in json.load(open(PROG, encoding="utf-8")).items()}
        hechos = {u: v for u, v in hechos.items() if v and not v.get("error")}
        print("reanuda:", len(hechos), flush=True)
    pend = [u for u in urls if u not in hechos]
    print("pendientes:", len(pend), flush=True)

    done = 0
    lock_out = []

    def work(u):
        html = fetch(u)
        time.sleep(DELAY)
        if not html:
            return u, {"error": True}
        return u, extraer(html, u)

    consec_fail = 0
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        for u, info in ex.map(work, pend):
            if info and not info.get("error"):
                hechos[u] = info
                consec_fail = 0
            else:
                consec_fail += 1
                if consec_fail >= 40:
                    print("muchos fallos seguidos - pausa 10 min", flush=True)
                    time.sleep(600)
                    consec_fail = 0
            done += 1
            if done % 50 == 0:
                print("ok/fetch:", done, "/", len(pend), flush=True)
                json.dump(hechos, open(PROG, "w", encoding="utf-8"), ensure_ascii=False)

    json.dump(hechos, open(PROG, "w", encoding="utf-8"), ensure_ascii=False)

    # convertir a filas por EAN
    filas = []
    sin_gtin = 0
    for u, info in hechos.items():
        if not info or info.get("error"):
            continue
        gtins = info.get("gtins") or []
        if not gtins:
            sin_gtin += 1
            continue
        for g in gtins:
            filas.append({
                "pais": pais.upper(),
                "ean": g,
                "modelo": info.get("modelo"),
                "sku": None,
                "nombre": info.get("nombre"),
                "variante": None,
                "precio": info.get("precio"),
                "moneda": MONEDA,
                "foto": info.get("foto"),
                "url": info.get("url"),
                "disponible": info.get("disponible"),
            })
    json.dump(filas, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)
    print("paginas ok:", sum(1 for v in hechos.values() if v and not v.get("error")),
          "| errores:", sum(1 for v in hechos.values() if not v or v.get("error")))
    print("paginas sin gtin:", sin_gtin)
    print("filas", pais.upper(), "(por EAN):", len(filas), "->", OUT)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "es")
