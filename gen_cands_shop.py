"""Genera {pais}_candidatas.json con URLs /products/ desde sitemap Shopify."""
import json
import re
import sys
import time
from pathlib import Path

from curl_cffi import requests as cr

BASE = Path(__file__).parent
DOMINIOS = {"uy": "com.uy", "py": "com.py", "sv": "com.sv", "pa": "com.pa"}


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


def main():
    for pais in sys.argv[1:]:
        dom = DOMINIOS[pais]
        base = f"https://www.decathlon.{dom}"
        print(f"=== {pais} ({base}) ===", flush=True)
        rob = get(f"{base}/robots.txt")
        idx = re.findall(r"(?im)^\s*Sitemap:\s*(\S+)", rob or "")
        if not idx:
            idx = [f"{base}/sitemap.xml"]
        # expandir indice -> sitemaps de productos
        prod_sm = []
        for u in idx:
            t = get(u)
            if not t:
                continue
            locs = [l.replace("&amp;", "&") for l in re.findall(r"<loc>([^<]+)</loc>", t)]
            if "<sitemapindex" in t:
                prod_sm += [l for l in locs if "sitemap_products" in l]
            else:
                prod_sm.append(u)
        print("sitemaps producto:", len(prod_sm), flush=True)
        urls = []
        for i, sm in enumerate(prod_sm):
            t = get(sm)
            if t:
                urls += [u for u in re.findall(r"<loc>([^<]+)</loc>", t) if "/products/" in u]
            if (i + 1) % 3 == 0:
                print(f"  {i+1}/{len(prod_sm)} -> {len(urls)} urls", flush=True)
            time.sleep(0.4)
        urls = list(dict.fromkeys(urls))
        out = BASE / f"{pais}_candidatas.json"
        json.dump(urls, open(out, "w"))
        print(f"{pais}: {len(urls)} urls -> {out.name}", flush=True)


if __name__ == "__main__":
    main()
