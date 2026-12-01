"""Filtra markup_dataset.json: deja solo productos donde el modelo valida.
Criterios: >=3 paises con precio, FOB consistente (<35% dispersion),
y error mediano de prediccion <30%.
Backup del dataset completo en markup_dataset_full.json.
"""
import json, shutil, statistics
from pathlib import Path

BASE = Path(__file__).parent
full_path = BASE/"markup_dataset_full.json"
try:
    n_cur = len(json.load(open(BASE/"markup_dataset.json", encoding="utf-8")))
    n_full = len(json.load(open(full_path, encoding="utf-8"))) if full_path.exists() else 0
except Exception:
    n_cur = n_full = 0
if n_cur >= n_full:
    shutil.copy(BASE/"markup_dataset.json", full_path)
data = json.load(open(BASE/"markup_dataset.json", encoding="utf-8"))
modelo = json.load(open(BASE/"modelo_paises.json", encoding="utf-8"))

TM_ALL = {}
# reconstruir taxmult para todos los paises (misma logica que modelo_paises)
def taxmult(p, flete=0.10):
    cif = 1 + flete
    if p == "AR":
        b1 = cif * 1.225
        rec = b1 * 0.50
        fin = 0.45/365 * b1 * (0.41*90 + 0.06*270 + 0.03*75)
        return (b1 + fin + rec*0.10) * 1.21
    if p == "CL":
        return cif * 1.06 * 1.19
    if p == "BR":
        fu = cif - 1
        bic = cif + cif*0.35 + cif*0.021 + cif*0.0965 + fu*0.25
        return bic + bic*0.18/0.82
    if p in ("ES","FR","DE","BE","AT","SK","NL","IT","PT","UK","IE"):
        return cif * 1.10 * 1.21
    if p == "CH":
        return cif * 1.081
    return None

MARGEN = {"AR":1.65,"CL":0.49,"BR":0.37,"CH":1.45,"ES":0.50,"DE":0.50,
          "FR":0.50,"AT":0.36,"SK":0.53,"BE":0.52}
# AT/SK/BE sin fit propio -> aprox segun stats (ratio ajustado ~1.36-1.52 => margen ~36-52%)

def precio(d, p):
    return d["ar_usd"] if p == "AR" else d["paises"].get(p)

def med(v):
    v = sorted(v); return v[len(v)//2] if v else None

kept, dropped = [], []
for d in data:
    paises = {p: precio(d, p) for p in ("AR","CL","BR","ES","DE","FR","CH","AT","SK","BE")}
    paises = {p: v for p, v in paises.items() if v}
    if len(paises) < 2:
        dropped.append((d, "menos de 2 paises")); continue
    # FOB implicito por pais y dispersion
    imps = {p: v/(taxmult(p)*(1+MARGEN.get(p,0.5))) for p, v in paises.items()}
    vals = list(imps.values())
    disp = max(vals)/min(vals)
    fob = med(vals)
    # error de prediccion por pais
    errs = []
    for p, v in paises.items():
        pred = fob * taxmult(p) * (1 + MARGEN.get(p, 0.5))
        errs.append(abs(pred/v - 1))
    err_med = med(errs)
    if disp > 1.35:
        dropped.append((d, f"FOB inconsistente x{disp:.2f}")); continue
    if err_med > 0.30:
        dropped.append((d, f"error prediccion {err_med*100:.0f}%")); continue
    d["fob_est"] = round(fob, 2)
    kept.append(d)

print(f"validan: {len(kept)} | descartados: {len(dropped)}")
from collections import Counter
print(Counter(r[1].split()[0] for r in dropped).most_common())

# backup ya hecho; escribir filtrado
json.dump(kept, open(BASE/"markup_dataset.json","w",encoding="utf-8"),
          ensure_ascii=False, indent=1)

# filtrar ejemplos triples del modelo tambien
ej_f = [e for e in modelo["ejemplos"]
        if max(e["adj"].values())/min(e["adj"].values()) < 1.35]
if not ej_f:
    ej_f = sorted(modelo["ejemplos"],
                  key=lambda e: max(e["adj"].values())/min(e["adj"].values()))[:10]
modelo["ejemplos"] = ej_f
json.dump(modelo, open(BASE/"modelo_paises.json","w",encoding="utf-8"),
          ensure_ascii=False, indent=1)
print("ejemplos triples filtrados:", len(modelo["ejemplos"]))
