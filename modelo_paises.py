"""Modelo estadistico: retail_p = FOB * taxmult_p * margen_p
- precio ajustado = retail/taxmult = FOB*(1+margen)
- ratios por pares de paises (muestras grandes)
- regresion log-log AR ~ exterior (predice precio AR desde precio extranjero)
"""
import json, math, statistics
from pathlib import Path

BASE = Path(__file__).parent
data = json.load(open(BASE / "markup_dataset.json", encoding="utf-8"))

def taxmult(p, flete=0.10):
    """Multiplicador sobre FOB=1, tributos corregidos segun verificacion externa.
    AR: DI 20% + TE 2.5% -> base unica; IVA 21%, IVA adic 20%, Gan 6%, IIBB 3%
    EN PARALELO sobre esa base (no en cascada)."""
    cif = 1 + flete
    if p == "AR":
        b1 = cif * 1.225
        rec = b1 * 0.50
        fin = 0.45/365 * b1 * (0.41*90 + 0.06*270 + 0.03*75)
        return (b1 + fin + rec*0.10) * 1.21
    if p == "CL":
        b1 = cif * 1.06
        return b1 * 1.19
    if p == "BR":
        fu = cif - 1
        ii = cif * 0.35; pis = cif * 0.021; cof = cif * 0.0965
        afr = fu * 0.25  # AFRMM navegacion larga distancia = 25% s/flete
        bic = cif + ii + pis + cof + afr
        return bic + bic * 0.18 / (1 - 0.18)
    if p in ("ES", "FR", "DE", "BE", "AT", "SK", "NL", "IT", "PT", "UK", "IE"):
        return cif * 1.10 * 1.21
    if p == "CH":
        return cif * 1.081
    return None

def costo_no_recuperable(p, fob=1.0, flete=0.10):
    """Solo tributos NO recuperables para importador inscripto (costo real).
    AR: DI + TE. CL: arancel. BR: II + AFRMM. UE: aprox arancel."""
    cif = fob * (1 + flete)
    if p == "AR":
        return cif * 1.225
    if p == "CL":
        return cif * 1.06
    if p == "BR":
        return cif + cif * 0.35 + (cif - fob) * 0.25
    return cif * 1.10

TM = {p: taxmult(p) for p in ("AR", "CL", "BR")}

def precio(d, p):
    return d["ar_usd"] if p == "AR" else d["paises"].get(p)

def med(v):
    v = sorted(v); return v[len(v)//2] if v else None

def q(v, f):
    v = sorted(v); return v[int(len(v)*f)] if v else None

# ---- ratios ajustados AR vs cada pais (muestras completas por par) ----
stats = {}
for p in ("CL", "BR", "ES", "DE", "FR", "CH", "AT", "SK", "BE"):
    tm_p = taxmult(p)
    if tm_p is None:
        # UE/EUR: approximar carga fiscal UE ~ IVA 21% + arancel medio ~8% => ~1.30
        tm_p = 1.30 if p in ("ES","FR","DE","BE","AT","SK") else 1.20  # CH IVA 8.1%
    ratios = []
    for d in data:
        pr = precio(d, p)
        if pr and d["ar_usd"]:
            ratios.append((d["ar_usd"] / TM["AR"]) / (pr / tm_p))
    if len(ratios) >= 15:
        stats[p] = {"n": len(ratios), "med": med(ratios), "q25": q(ratios,.25), "q75": q(ratios,.75)}

print("=== AR ajustado / pais ajustado (mediana; 1.0=mismo FOB+margen) ===")
for p in sorted(stats, key=lambda k: -stats[k]["n"]):
    s = stats[p]
    print(f"  {p}: n={s['n']:4d}  mediana={s['med']:.3f}  [{s['q25']:.3f} - {s['q75']:.3f}]")

# ---- regresion log-log: log(AR) = a + b*log(ext) por pais ----
def ols(xs, ys):
    n = len(xs)
    mx, my = sum(xs)/n, sum(ys)/n
    sxy = sum((x-mx)*(y-my) for x,y in zip(xs,ys))
    sxx = sum((x-mx)**2 for x in xs)
    syy = sum((y-my)**2 for y in ys)
    b = sxy/sxx if sxx else 0
    a = my - b*mx
    # R2
    ss_res = sum((y-(a+b*x))**2 for x,y in zip(xs,ys))
    r2 = 1 - ss_res/syy if syy else 0
    return a, b, r2

print("\n=== regresion log(AR_usd) = a + b*log(precio_pais_usd) ===")
reg = {}
for p in ("CL","BR","ES","DE","FR"):
    xs, ys = [], []
    for d in data:
        pr = precio(d, p)
        if pr and d["ar_usd"] and pr > 0 and d["ar_usd"] > 0:
            xs.append(math.log(pr)); ys.append(math.log(d["ar_usd"]))
    if len(xs) >= 15:
        a,b,r2 = ols(xs,ys)
        reg[p] = {"a":a,"b":b,"r2":r2,"n":len(xs)}
        print(f"  {p}: n={len(xs):4d}  b={b:.3f}  R2={r2:.3f}  (b=1 => proporcional)")

# ---- triples AR+CL+BR con detalle para ejemplos ----
completos = [d for d in data if all(precio(d,p) for p in ("AR","CL","BR"))]
ejemplos = []
for d in completos:
    adj = {p: precio(d,p)/TM[p] for p in ("AR","CL","BR")}
    ejemplos.append({"n":d["nombre"],"c":d["cat"],"m":d["modelo"],
        "pa":{p:round(precio(d,p),2) for p in ("AR","CL","BR")},
        "adj":{p:round(adj[p],2) for p in ("AR","CL","BR")}})

# ---- estimador de margen por pais (2 pasos) ----
# paso 1: FOB_est por producto = mediana de (retail_p / taxmult_p) sobre
#         paises distintos de AR, dividida por (1+MARGEN_EXT)
#         MARGEN_EXT = margen retail tipico de Decathlon en el exterior
#         (~50% sobre costo+impuestos — ancla de experiencia, no dato publico)
# paso 2: margen_p = mediana de (retail_p / (FOB_est * taxmult_p) - 1)
MARGEN_EXT = 0.50
fob_est = {}
for d in data:
    adj = [precio(d, p) / taxmult(p) for p in ("CL", "BR", "ES", "DE", "FR", "CH")
           if precio(d, p) and taxmult(p)]
    if len(adj) >= 2:
        fob_est[d["modelo"]] = med(adj) / (1 + MARGEN_EXT)

margenes = {}
for p in ("AR", "CL", "BR", "ES", "DE", "FR", "CH"):
    tm = taxmult(p)
    if tm is None:
        continue
    vals = []
    for d in data:
        pr = precio(d, p)
        fe = fob_est.get(d["modelo"])
        if pr and fe:
            vals.append(pr / (fe * tm) - 1)
    if len(vals) >= 15:
        margenes[p] = {"n": len(vals), "med": med(vals), "q25": q(vals, .25), "q75": q(vals, .75)}

print("\n=== MARGEN IMPLICITO por pais (retail / (FOB_est*taxmult) - 1) ===")
for p in sorted(margenes, key=lambda k: -margenes[k]["med"]):
    m = margenes[p]
    print(f"  {p}: n={m['n']:4d}  margen mediano={m['med']*100:+.0f}%  [{m['q25']*100:+.0f}% - {m['q75']*100:+.0f}%]")

# margen sobre costo REAL de importador inscripto:
# no recuperables + costo financiero de creditos + parte no recuperada
def costo_inscripto(p, fob=1.0, flete=0.10):
    cif = fob * (1 + flete)
    TNA = 0.45  # supuesto conservador explicitado
    if p == "AR":
        b1 = cif * 1.225
        rec = b1 * 0.50           # IVA 21 + IVAadic 20 + Gan 6 + IIBB 3 (paralelo)
        fin = TNA/365 * b1 * (0.41*90 + 0.06*270 + 0.03*75)
        return b1 + fin + rec*0.10   # 90% se recupera
    if p == "CL":
        b1 = cif * 1.06
        rec = b1 * 0.19
        fin = TNA/365 * rec * 90
        return b1 + fin + rec*0.05
    if p == "BR":
        fu = cif - fob
        ii = cif*0.35; afr = fu*0.25
        bic = cif + ii + cif*0.021 + cif*0.0965 + afr
        icms = bic*0.18/0.82
        rec = cif*0.021 + cif*0.0965 + icms   # PIS+COFINS+ICMS recuperables (Lucro Real)
        fin = TNA/365 * rec * 120
        return cif + ii + afr + fin + rec*0.10
    return cif * 1.10

marg_ins = {}
for p in ("AR", "CL", "BR"):
    vals = []
    for d in data:
        pr = precio(d, p)
        fe = fob_est.get(d["modelo"])
        if pr and fe:
            vals.append(pr / (fe * costo_inscripto(p)) - 1)
    if vals:
        marg_ins[p] = {"n": len(vals), "med": med(vals), "q25": q(vals,.25), "q75": q(vals,.75)}
        print(f"  {p}: n={len(vals):4d}  margen s/costo inscripto={marg_ins[p]['med']*100:+.0f}%")

print("\n=== margen sobre costo no recuperable solamente ===")
marg_nr = {}
for p in ("AR", "CL", "BR"):
    vals = []
    for d in data:
        pr = precio(d, p)
        fe = fob_est.get(d["modelo"])
        if pr and fe:
            vals.append(pr / (fe * costo_no_recuperable(p)) - 1)
    if vals:
        marg_nr[p] = {"n": len(vals), "med": med(vals)}
        print(f"  {p}: n={len(vals):4d}  margen s/costo no recup.={marg_nr[p]['med']*100:+.0f}%")

# guardar fob_est dentro del dataset para que la calculadora lo use de base
for d in data:
    d["fob_est"] = round(fob_est[d["modelo"]], 2) if d["modelo"] in fob_est else None
json.dump(data, open(BASE/"markup_dataset.json","w",encoding="utf-8"),
          ensure_ascii=False, indent=1)

# ---- FOB implicito por producto/pais (trabajando de atras para adelante) ----
# fob_imp_p = retail_p / (taxmult_p * (1+margen_p))
# Si el FOB es global y los margenes estan bien, todos los fob_imp de un
# producto deberian coincidir. Desviaciones = FOB distinto por pais o margen mal estimado.
margen_med = {p: max(margenes[p]["med"], 0.0) for p in margenes}
fob_imp_products = []
for d in data:
    imps = {}
    for p in ("AR", "CL", "BR", "ES", "DE", "FR", "CH"):
        pr = precio(d, p)
        tm = taxmult(p)
        if pr and tm:
            imps[p] = pr / (tm * (1 + margen_med.get(p, 0.0)))
    if len(imps) >= 2:
        fob_imp_products.append({"m": d["modelo"], "n": d["nombre"], "imps": imps})

print(f"\n=== FOB implicito por producto ({len(fob_imp_products)} con >=2 paises) ===")
# ratio de cada pais vs la mediana del producto
por_pais_ratio = {}
disp_productos = []
for e in fob_imp_products:
    vals = list(e["imps"].values())
    medp = med(vals)
    disp_productos.append(max(vals)/min(vals))
    for p, v in e["imps"].items():
        por_pais_ratio.setdefault(p, []).append(v/medp)

print("mediana del ratio fob_imp_pais / fob_mediana_producto (1.0 = mismo FOB):")
for p in sorted(por_pais_ratio, key=lambda k: -len(por_pais_ratio[k])):
    v = por_pais_ratio[p]
    print(f"  {p}: n={len(v):4d}  mediana={med(v):.3f}  [{q(v,.25):.2f}-{q(v,.75):.2f}]")
print(f"dispersion FOB dentro del producto: mediana x{med(disp_productos):.2f} "
      f"(1.0 = FOB identico en todos los paises)")
# % productos con FOB consistente (<25% dispersion)
ok = sum(1 for x in disp_productos if x < 1.25)
print(f"productos con FOB consistente (<25% disp): {ok}/{len(disp_productos)} = {ok/len(disp_productos)*100:.0f}%")

# FOB global estimado por producto = mediana de fob_imp -> guardarlo
for e in fob_imp_products:
    pass
fob_global = {}
for d in data:
    imps = []
    for p in ("AR","CL","BR","ES","DE","FR","CH"):
        pr = precio(d,p); tm = taxmult(p)
        if pr and tm:
            imps.append(pr/(tm*(1+margen_med.get(p,0.0))))
    if len(imps) >= 2:
        fob_global[d["modelo"]] = round(med(imps),2)
# actualizar dataset con fob global (mejor que fob_est anterior)
for d in data:
    if d["modelo"] in fob_global:
        d["fob_est"] = fob_global[d["modelo"]]
json.dump(data, open(BASE/"markup_dataset.json","w",encoding="utf-8"),
          ensure_ascii=False, indent=1)

json.dump({"tm": TM, "stats": stats, "reg": reg, "margenes": margenes,
           "marg_nr": marg_nr, "marg_ins": marg_ins, "ejemplos": ejemplos,
           "fob_imp": {"n": len(fob_imp_products),
                       "disp_med": med(disp_productos),
                       "consistentes": ok/len(disp_productos)*100,
                       "por_pais": {p: {"med": med(v), "n": len(v)} for p,v in por_pais_ratio.items()}}},
          open(BASE/"modelo_paises.json","w",encoding="utf-8"),
          ensure_ascii=False,indent=1)
print(f"\nejemplos triples: {len(ejemplos)} | guardado modelo_paises.json")
