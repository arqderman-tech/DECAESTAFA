"""Analisis: markup AR vs exterior en USD usando los mismos datos de build_compare."""
import json, re
from pathlib import Path

BASE = Path(__file__).parent

def digitos(s):
    return re.sub(r"\D", "", s or "")

tasas = json.load(open(BASE / "tasas_pi.json", encoding="utf-8"))
def a_usd(precio, moneda):
    t = tasas.get(moneda)
    return precio / t if t else None

ar = json.load(open(BASE / "decathlon_ar.json", encoding="utf-8"))
ar_ean = {}
ar_modelos = set()
for r in ar:
    e, m = digitos(r.get("ean")), digitos(r.get("modelo"))
    if len(m) == 7:
        ar_modelos.add(m)
        if e:
            ar_ean.setdefault(e, m)

ofertas = {}
USED = ("gebraucht", "occasion", "reacondicionado", "segunda mano",
        "used", "pre-owned", "ex-display")

def agregar(pais, modelo, precio, moneda, nombre="", ean=None):
    if precio is None:
        return
    if any(k in (nombre or "").lower() for k in USED):
        return
    m = digitos(modelo)
    if len(m) != 7 and ean:
        m = ar_ean.get(digitos(ean), "")
    if len(m) != 7:
        return
    usd = a_usd(precio, moneda)
    if usd:
        ofertas.setdefault(m, {}).setdefault(pais, []).append(usd)

for pais in ("es", "fr", "de", "cl", "be", "at", "sk", "ch", "nl", "it", "pt", "uk", "ie"):
    prog = BASE / f"{pais}_fast_progress.json"
    if not prog.exists():
        continue
    for u, info in json.load(open(prog, encoding="utf-8")).items():
        if info and not info.get("error"):
            agregar(pais.upper(), info.get("modelo"), info.get("precio"),
                    info.get("moneda") or "EUR", info.get("nombre"))

# BR de la Pi: EAN primero (como build_compare) - su "modelo" puede no ser global
br = json.load(open(BASE / "br_pi.json", encoding="utf-8"))
for r in br:
    if r.get("disponible") is False:
        continue
    m = ar_ean.get(digitos(r.get("ean")), "")
    if not m:
        mb = digitos(r.get("modelo"))
        m = mb if mb in ar_modelos else ""
    agregar("BR", m, r.get("precio"), "BRL", r.get("nombre"))

# AR: mejor precio por modelo (disponible primero)
ar_por = {}
for r in ar:
    m = digitos(r.get("modelo"))
    if len(m) != 7 or r.get("precio") is None:
        continue
    usd = a_usd(r["precio"], "ARS")
    if not usd:
        continue
    cur = ar_por.setdefault(m, {"usd": usd, "disp": r.get("disponible"),
                                "nombre": r.get("nombre"), "cat": r.get("cat")})
    if cur["disp"] is False and r.get("disponible") is not False:
        cur.update(usd=usd, disp=r.get("disponible"), nombre=r.get("nombre"), cat=r.get("cat"))
    elif cur["usd"] is None or usd < cur["usd"]:
        cur["usd"] = usd

# estadisticas de markup por pais (AR / mejor precio del pais)
import statistics
por_pais = {}
filas = []
for m, g in ar_por.items():
    ext = ofertas.get(m)
    if not ext:
        continue
    ar_usd = g["usd"]
    mejores = {p: min(v) for p, v in ext.items()}
    # exterior mas barato global
    ext_min_p, ext_min = min(mejores.items(), key=lambda kv: kv[1])
    markup = ar_usd / ext_min - 1
    filas.append((markup, ar_usd, ext_min, ext_min_p, mejores, g["nombre"], g["cat"], m))
    for p, v in mejores.items():
        por_pais.setdefault(p, []).append(ar_usd / v - 1)

filas.sort(key=lambda f: f[0])
n = len(filas)
print(f"productos con match AR+exterior: {n}")
print(f"markup AR vs exterior mas barato: min {filas[0][0]*100:.0f}% | "
      f"mediana {statistics.median(f[0] for f in filas)*100:.0f}% | "
      f"prom {statistics.mean(f[0] for f in filas)*100:.0f}% | max {filas[-1][0]*100:.0f}%")
print("\npor pais (mediana markup AR vs ese pais):")
for p in sorted(por_pais, key=lambda p: -len(por_pais[p])):
    v = por_pais[p]
    print(f"  {p}: n={len(v)} mediana={statistics.median(v)*100:.0f}%")

print("\n=== 10 productos con MENOR markup (AR casi igual que afuera) ===")
for f in filas[:10]:
    print(f"  {f[0]*100:5.0f}%  AR ${f[1]:6.0f} vs {f[3]} ${f[2]:6.0f} ({f[4]})  {str(f[5])[:55]} [{f[6]}]")
print("\n=== 10 con MAYOR markup ===")
for f in filas[-10:]:
    print(f"  {f[0]*100:5.0f}%  AR ${f[1]:6.0f} vs {f[3]} ${f[2]:6.0f} ({f[4]})  {str(f[5])[:55]} [{f[6]}]")

# guardar dataset para la calculadora
out = []
for markup, ar_usd, ext_min, ext_p, mejores, nombre, cat, m in filas:
    out.append({"modelo": m, "nombre": nombre, "cat": cat,
                "ar_usd": round(ar_usd, 2), "mejor_pais": ext_p,
                "mejor_usd": round(ext_min, 2),
                "markup_pct": round(markup * 100, 1),
                "paises": {p: round(v, 2) for p, v in mejores.items()}})
json.dump(out, open(BASE / "markup_dataset.json", "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print(f"\nguardado markup_dataset.json ({len(out)} productos)")
