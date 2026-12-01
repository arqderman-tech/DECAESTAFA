"""Cuantos productos AR coinciden con los scrapeados de UE (por EAN y modelo)."""
import json, re

def digitos(s):
    return re.sub(r"\D", "", s or "")

ar = json.load(open('decathlon_ar.json', encoding='utf-8'))
ar_ean = {}
ar_mod = {}
for i, f in enumerate(ar):
    e = digitos(f.get('ean'))
    if len(e) in (8, 13, 14):
        ar_ean.setdefault(e, []).append(i)
    m = digitos(f.get('modelo'))
    if len(m) == 7:
        ar_mod.setdefault(m, []).append(i)

union = set()

for pais in ('es', 'fr', 'de'):
    prog = json.load(open(f'{pais}_fast_progress.json', encoding='utf-8'))
    ok = {u: v for u, v in prog.items() if v and not v.get('error')}
    match_ean = set()
    match_mod = set()
    total_gtins = 0
    for u, info in ok.items():
        for g in info.get('gtins') or []:
            total_gtins += 1
            gg = digitos(g)
            if gg in ar_ean:
                match_ean.update(ar_ean[gg])
        m = digitos(info.get('modelo'))
        if len(m) == 7 and m in ar_mod:
            match_mod.update(ar_mod[m])
    ambos = match_ean | match_mod
    union |= ambos
    print(f"{pais.upper()}: {len(ok)} paginas ok | {total_gtins} gtins | "
          f"match EAN: {len(match_ean)} AR | match modelo: {len(match_mod)} AR | "
          f"total AR unicos: {len(ambos)} ({len(ambos)/len(ar)*100:.1f}% del catalogo)")

print(f"\nUNION de los 3 paises: {len(union)} productos AR "
      f"({len(union)/len(ar)*100:.1f}% del catalogo)")
