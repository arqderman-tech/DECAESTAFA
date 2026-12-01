"""Cruza decathlon_ar.json con br.json por ean/sku/modelo y reporta matches."""
import json
import re

AR = "decathlon_ar.json"
BR = "br.json"


def digitos(s):
    return re.sub(r"\D", "", s or "")


def keys(f):
    ks = set()
    for campo, pref in (("ean", "ean"), ("sku", "sku"), ("modelo", "mod")):
        v = digitos(f.get(campo))
        if v:
            ks.add(f"{pref}:{v}")
    return ks


def cargar(path):
    filas = json.load(open(path, encoding="utf-8"))
    idx = {}
    for i, f in enumerate(filas):
        for k in keys(f):
            idx.setdefault(k, []).append(i)
    return filas, idx


ar, ar_idx = cargar(AR)
br, br_idx = cargar(BR)

ar_matched = set()
br_matched = set()
pairs = []

for k, ar_is in ar_idx.items():
    if k in br_idx:
        for ai in ar_is:
            for bi in br_idx[k]:
                if ai not in ar_matched or bi not in br_matched:
                    pairs.append((ai, bi, k))
                ar_matched.add(ai)
                br_matched.add(bi)

print(f"AR total: {len(ar)} | BR total: {len(br)}")
print(f"AR con match en BR: {len(ar_matched)} ({len(ar_matched)/len(ar)*100:.1f}%)")
print(f"BR con match en AR: {len(br_matched)} ({len(br_matched)/len(br)*100:.1f}%)")
print(f"pares (ar_idx, br_idx, clave): {len(pairs)}")

# por tipo de clave
from collections import Counter
c = Counter(k.split(":")[0] for _, _, k in pairs)
print("matches por clave:", dict(c))

# muestra de pares con precio para ver conversion
import random
random.seed(1)
for ai, bi, k in random.sample(pairs, min(10, len(pairs))):
    a, b = ar[ai], br[bi]
    print(f"  {k} | AR ${a.get('precio')} {a.get('nombre','')[:45]} || BR R${b.get('precio')} {b.get('nombre','')[:45]}")
