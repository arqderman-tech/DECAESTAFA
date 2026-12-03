"""Genera {pais}_candidatas.json para dominios decathlon.* limpios.

Uso: python gen_cands_eu.py nl it pt be ...
Por cada dominio: robots.txt -> sitemap index -> sitemaps de productos
-> URLs /p/ -> filtra por modelos presentes en AR.
"""
import json
import re
import sys
import time
from pathlib import Path

from curl_cffi import requests as cr

BASE = Path(__file__).parent

# modelos AR (codigos de articulo globales de 7 digitos)
ar = json.load(open(BASE / "decathlon_ar.json", encoding="utf-8"))
MODELOS = set()
for f in ar:
    for campo in (f.get("modelo"), f.get("variante"), f.get("nombre")):
        for m in re.findall(r"(?<!\d)(\d{7})(?!\d)", campo or ""):
            MODELOS.add(m)
print("modelos AR:", len(MODELOS))


def get(url, intentos=3):
    for i in range(intentos):
        try:
            r = cr.get(url, impersonate="chrome", timeout=60)
            if r.status_code == 200:
                return r.text
        except Exception:
            pass
        time.sleep(3 * (i + 1))
    return None


def sitemaps_de(dominio):
    """Devuelve lista de URLs de sitemap de productos."""
    idx_urls = []
    rob = get(f"https://www.decathlon.{dominio}/robots.txt")
    if rob:
        idx_urls = re.findall(r"(?im)^\s*Sitemap:\s*(\S+)", rob)
    if not idx_urls:
        for cand in ("sitemap-index.xml", "sitemap.xml", "sitemap_index.xml"):
            t = get(f"https://www.decathlon.{dominio}/{cand}")
            if t and "<loc>" in t:
                idx_urls = re.findall(r"<loc>([^<]+)</loc>", t)
                break
    # expandir indices
    finales = []
    for u in idx_urls:
        t = get(u)
        if not t:
            continue
        locs = re.findall(r"<loc>([^<]+)</loc>", t)
        if "<sitemapindex" in t or (locs and all(l.endswith(".xml") for l in locs)):
            # es un indice: quedarse con los que parecen de productos
            prod = [l for l in locs if "product" in l.lower()]
            finales.extend(prod or locs)
        else:
            finales.append(u)
    return finales


def urls_producto(smap_url):
    t = get(smap_url)
    if not t:
        return []
    return [u for u in re.findall(r"<loc>([^<]+)</loc>", t) if "/p/" in u]


DOMINIOS = {"uk": "co.uk", "ie": "ie", "nl": "nl", "it": "it", "pt": "pt",
            "uy": "com.uy", "co": "com.co", "pe": "com.pe", "py": "com.py",
            "sv": "com.sv", "pa": "com.pa", "mx": "mx"}


def main():
    for pais in sys.argv[1:]:
        dominio = DOMINIOS.get(pais, pais)
        print(f"\n=== {pais} (decathlon.{dominio}) ===", flush=True)
        smaps = sitemaps_de(dominio)
        print("sitemaps:", len(smaps), flush=True)
        cands = []
        for i, sm in enumerate(smaps):
            us = urls_producto(sm)
            for u in us:
                m = re.search(r"/m(\d{7})", u) or re.search(r"c\d*m(\d{7})", u)
                if m and m.group(1) in MODELOS:
                    cands.append(u)
            if (i + 1) % 10 == 0:
                print(f"  {i+1}/{len(smaps)} sitemaps, {len(cands)} cands", flush=True)
            time.sleep(0.5)
        cands = list(dict.fromkeys(cands))
        out = BASE / f"{pais}_candidatas.json"
        json.dump(cands, open(out, "w"))
        print(f"{pais}: {len(cands)} candidatas -> {out.name}", flush=True)


if __name__ == "__main__":
    main()
