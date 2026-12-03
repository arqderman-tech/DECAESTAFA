"""Pipeline semanal/quincenal: actualiza precios Argentina en GitHub Actions.

1. Scrapea decathlon.com.ar via Shopify .json (ar_candidatas.json)
2. Genera filas por VARIANTE (ean/sku/precio) -> ar_fast.json
3. Merge en decathlon_ar.json: actualiza precio/disponible por EAN,
   agrega productos nuevos
4. Regenera compare_v2.html y catalogo_ar.html
"""
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from curl_cffi import requests as cr

BASE = Path(__file__).parent
WORKERS = 2
DELAY = 0.4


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
        time.sleep(2 * (i + 1))
    return None


def dig(s):
    return re.sub(r"\D", "", str(s or ""))


def extraer(data, url):
    """Una fila por variante (como decathlon_ar.json)."""
    p = data.get("product", {})
    if not p:
        return []
    nombre = (p.get("title") or "").strip()
    handle = p.get("handle", "")
    images = p.get("images") or []
    foto = images[0].get("src") if images else None
    cat = p.get("product_type") or p.get("vendor") or ""

    # modelo: de la URL /m1234567, del handle, o del prefijo de variante
    modelo = None
    m = re.search(r"/m(\d{6,})", url) or re.search(r"m(\d{6,})", handle)
    if m:
        modelo = m.group(1)

    items = []
    for v in p.get("variants") or []:
        precio = v.get("price")
        if not precio:
            continue
        vt = str(v.get("title") or "")
        if not modelo:
            mm = re.match(r"\s*(\d{6,8})\s*/", vt) or re.search(r"m(\d{6,})", vt)
            if mm:
                modelo = mm.group(1)
        items.append({
            "pais": "AR",
            "modelo": modelo,
            "sku": str(v.get("sku") or "") or None,
            "ean": str(v.get("barcode") or "") or None,
            "nombre": nombre,
            "variante": vt,
            "precio": float(precio),
            "moneda": "ARS",
            "foto": foto,
            "url": url,
            "disponible": bool(v.get("available", True)),
            "cat": cat,
        })
    return items


def scrape():
    urls = json.load(open(BASE / "ar_candidatas.json", encoding="utf-8"))
    prog = BASE / "ar_fast_progress.json"
    hechos = {}
    if prog.exists():
        hechos = {u: v for u, v in json.load(open(prog, encoding="utf-8")).items()
                  if v and not v.get("error")}
        print("reanuda:", len(hechos), flush=True)
    pend = [u for u in urls if u not in hechos]
    print(f"{len(pend)} pendientes de {len(urls)}", flush=True)

    rows = []
    done = 0
    consec_fail = 0

    def work(u):
        data = fetch(u)
        time.sleep(DELAY)
        if not data:
            return u, {"error": True}, []
        items = extraer(data, u)
        return u, {"ok": len(items)}, items

    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        for u, st, items in ex.map(work, pend):
            if st.get("ok"):
                hechos[u] = st
                rows.extend(items)
                consec_fail = 0
            else:
                consec_fail += 1
                if consec_fail >= 40:
                    print("muchos fallos - pausa 10 min", flush=True)
                    time.sleep(600)
                    consec_fail = 0
            done += 1
            if done % 100 == 0:
                print(f"{done}/{len(pend)}", flush=True)
                json.dump(hechos, open(prog, "w", encoding="utf-8"), ensure_ascii=False)

    json.dump(hechos, open(prog, "w", encoding="utf-8"), ensure_ascii=False)
    json.dump(rows, open(BASE / "ar_fast.json", "w", encoding="utf-8"),
              ensure_ascii=False)
    print(f"ar_fast.json: {len(rows)} filas", flush=True)


def merge_ar():
    """Actualiza decathlon_ar.json con precios frescos de ar_fast.json."""
    old = json.load(open(BASE / "decathlon_ar.json", encoding="utf-8"))
    new = json.load(open(BASE / "ar_fast.json", encoding="utf-8"))

    # indices del archivo viejo
    por_ean, por_url = {}, {}
    for i, r in enumerate(old):
        e = dig(r.get("ean"))
        if e:
            por_ean.setdefault(e, []).append(i)
        u = r.get("url") or ""
        if u:
            por_url.setdefault(u, []).append(i)

    vistos_ean = set()
    actualizados = agregados = 0
    for r in new:
        e = dig(r.get("ean"))
        idxs = por_ean.get(e, []) if e else []
        if not idxs:
            idxs = por_url.get(r.get("url") or "", [])
        if idxs:
            for i in idxs:
                old[i]["precio"] = r["precio"]
                old[i]["disponible"] = r.get("disponible", True)
                old[i]["foto"] = r.get("foto") or old[i].get("foto")
                if r.get("sku"):
                    old[i]["sku"] = r["sku"]
                if r.get("modelo"):
                    old[i]["modelo"] = r["modelo"]
            actualizados += 1
            if e:
                vistos_ean.add(e)
        else:
            old.append(r)
            agregados += 1

    json.dump(old, open(BASE / "decathlon_ar.json", "w", encoding="utf-8"),
              ensure_ascii=False)
    print(f"merge: {actualizados} actualizados, {agregados} nuevos -> "
          f"{len(old)} filas", flush=True)


if __name__ == "__main__":
    scrape()
    merge_ar()
