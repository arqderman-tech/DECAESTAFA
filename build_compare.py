"""Genera compare_decathlon.html: productos AR comparados con BR/CL/ES/FR/DE en USD.

Match principal: modelo (codigo de articulo global de 7 digitos).
BR ademas tiene EAN - se usa modelo igual para consistencia.
"""
import json
import html
import re
from pathlib import Path

BASE = Path(__file__).parent

def digitos(s):
    return re.sub(r"\D", "", s or "")

# ---------- tasas (unidades de moneda local por 1 USD) ----------
tasas = json.load(open(BASE / "tasas_pi.json", encoding="utf-8"))
def a_usd(precio, moneda):
    t = tasas.get(moneda)
    return precio / t if t else None

# ---------- AR primero: necesitamos mapa ean -> modelo ----------
ar = json.load(open(BASE / "decathlon_ar.json", encoding="utf-8"))
ar_ean = {}   # ean -> modelo
ar_modelos = set()
for r in ar:
    e = digitos(r.get("ean"))
    m = digitos(r.get("modelo"))
    if len(m) == 7:
        ar_modelos.add(m)
        if e:
            ar_ean.setdefault(e, m)

# ---------- ofertas extranjeras: modelo -> {pais: (usd, local, moneda, nombre, url)} ----------
ofertas = {}  # modelo -> pais -> mejor oferta (min usd)

USED_KEYS = ("gebraucht", "occasion", "reacondicionado", "segunda mano",
             "used", "pre-owned", "ex-display")

def agregar(pais, modelo, precio, moneda, nombre="", url="", foto="", gtins=None):
    if precio is None:
        return
    if any(k in (nombre or "").lower() for k in USED_KEYS):
        return
    usd = a_usd(precio, moneda)
    if usd is None:
        return
    # El modelo de la URL es la identidad real del producto.
    # Los GTINs de la pagina son una lista ruidosa (variantes + productos
    # relacionados): solo se usan como fallback cuando la URL no trae
    # modelo, y unicamente si resuelven a UN SOLO modelo AR (no ambiguo).
    ms = set()
    m = digitos(modelo)
    if len(m) == 7:
        ms.add(m)
    elif gtins:
        for g in gtins:
            gm = ar_ean.get(digitos(g))
            if gm:
                ms.add(gm)
        if len(ms) != 1:
            ms = set()
    if not ms:
        return
    for m in ms:
        cur = ofertas.setdefault(m, {}).setdefault(pais, [])
        cur.append({"usd": usd, "local": precio, "moneda": moneda,
                    "nombre": nombre, "url": url, "foto": foto})

# UE + CL: progreso de los scrapers locales
for pais in ("es", "fr", "de", "cl", "be", "at", "sk", "ch", "nl", "it", "pt", "uk", "ie",
             "uy", "co", "pe", "py", "sv", "pa", "mx"):
    prog = BASE / f"{pais}_fast_progress.json"
    if not prog.exists():
        continue
    for u, info in json.load(open(prog, encoding="utf-8")).items():
        if not info or info.get("error"):
            continue
        agregar(pais.upper(), info.get("modelo"), info.get("precio"),
                info.get("moneda") or "EUR",
                info.get("nombre"), info.get("url"), info.get("foto"),
                info.get("gtins"))

# CL viejo de la Pi (precios verificados por el usuario).
# OJO: es_pi.json (scrape viejo ES) se excluye - toma precio de variante
# equivocada en productos con variantes de distinto precio (ej: 8643824).
for pais, moneda in (("cl", "CLP"),):
    f = BASE / f"{pais}_pi.json"
    if f.exists():
        for r in json.load(open(f, encoding="utf-8")):
            agregar(pais.upper(), r.get("modelo"), r.get("precio"), moneda,
                    r.get("nombre"), r.get("url"), r.get("foto"),
                    r.get("gtins") or ([r["ean"]] if r.get("ean") else None))

# BR de la Pi: su "modelo" no coincide con el global - matchear por EAN primero
def url_limpia(u):
    # los datos de BR vienen con dominio duplicado:
    # "https://www.decathlon.com.brhttps://decathlonstore..." -> la URL final
    # es el path sobre www.decathlon.com.br (el dominio estable de VTEX
    # muestra un interstitial de verificacion de identidad)
    if not u:
        return u
    idx = u.rfind("https://", 8)
    if idx > 0:
        u = u[idx:]
    pref = "https://decathlonstore.vtexcommercestable.com.br"
    if u.startswith(pref):
        return "https://www.decathlon.com.br" + u[len(pref):]
    return u

br = json.load(open(BASE / "br_pi.json", encoding="utf-8"))
for r in br:
    e = digitos(r.get("ean"))
    mb = digitos(r.get("modelo"))
    m = ar_ean.get(e) or (mb if mb in ar_modelos else "")
    agregar("BR", m, r.get("precio"), "BRL",
            r.get("nombre"), url_limpia(r.get("url")), r.get("foto"))

# ---------- filtro de outliers ----------
# Si el mejor precio de un pais esta muy por debajo de la mediana del
# resto de paises para el mismo modelo, probablemente es una variante
# equivocada (accesorio/repuesto). Se descarta la oferta de ese pais.
import statistics
_descartadas = 0
for m, por_pais in ofertas.items():
    best = {}
    for p, lst in por_pais.items():
        if lst:
            best[p] = min(x["usd"] for x in lst)
    if len(best) < 3:
        continue
    todos = list(best.values())
    med = statistics.median(todos)
    if med <= 0:
        continue
    for p in list(best):
        if best[p] < 0.45 * med:
            del ofertas[m][p]
            _descartadas += 1
    ofertas[m] = {p: v for p, v in ofertas[m].items() if v}
print(f'ofertas descartadas por outlier: {_descartadas}')

# ---------- AR agrupado por modelo ----------
ar_por_modelo = {}
for r in ar:
    m = digitos(r.get("modelo"))
    if len(m) != 7 or r.get("precio") is None:
        continue
    usd = a_usd(r["precio"], "ARS")
    if usd is None:
        continue
    g = ar_por_modelo.setdefault(m, {"filas": [], "mejor": None})
    g["filas"].append({"usd": usd, "local": r["precio"], "nombre": r.get("nombre"),
                       "variante": r.get("variante"), "cat": r.get("cat"),
                       "foto": r.get("foto"), "url": r.get("url"),
                       "disponible": r.get("disponible")})
    # preferir variante disponible; entre disponibles, la mas barata
    cur = g["mejor"]
    key = (r.get("disponible") is True, -usd)
    if cur is None or key > (cur["disponible"] is True, -cur["usd"]):
        g["mejor"] = {"usd": usd, "local": r["precio"], "nombre": r.get("nombre"),
                      "variante": r.get("variante"), "cat": r.get("cat"),
                      "foto": r.get("foto"), "url": r.get("url"),
                      "disponible": r.get("disponible")}

# ---------- construir filas comparables ----------
PAISES = ["AR", "ES", "FR", "DE", "BE", "AT", "SK", "CH", "IT", "PT", "UK", "IE",
          "UY", "CO", "PE", "PY", "SV", "PA", "MX", "BR", "CL"]
MONEDA = {"AR": "ARS", "ES": "EUR", "FR": "EUR", "DE": "EUR", "BR": "BRL",
          "CL": "CLP", "BE": "EUR", "AT": "EUR", "SK": "EUR", "CH": "CHF",
          "NL": "EUR", "IT": "EUR", "PT": "EUR", "UK": "GBP", "IE": "EUR",
          "UY": "UYU", "CO": "COP", "PE": "PEN", "PY": "PYG",
          "SV": "USD", "PA": "USD", "MX": "MXN"}
SIMBOLO = {"ARS": "$", "EUR": "€", "BRL": "R$", "CLP": "$CL", "CHF": "CHF", "GBP": "£",
           "USD": "US$", "UYU": "$U", "COP": "$CO", "PEN": "S/", "PYG": "₲", "MXN": "$MX"}

filas = []
for m, g in ar_por_modelo.items():
    ext = ofertas.get(m)
    if not ext:
        continue
    # sin stock en AR no es comparable (ej: variante descontinuada barata)
    if not any(f["disponible"] for f in g["filas"]):
        continue
    ar_usd = g["mejor"]["usd"]
    por_pais = {}
    for pais in PAISES:
        if pais == "AR":
            por_pais[pais] = {"usd": ar_usd, "local": g["mejor"]["local"],
                              "nombre": g["mejor"]["nombre"], "url": g["mejor"]["url"],
                              "foto": g["mejor"]["foto"], "variante": g["mejor"]["variante"],
                              "disponible": g["mejor"]["disponible"]}
        elif pais in ext:
            best = min(ext[pais], key=lambda x: x["usd"])
            por_pais[pais] = best
    precios = {p: v["usd"] for p, v in por_pais.items()}
    if len(precios) < 2:
        continue
    min_pais = min(precios, key=precios.get)
    min_usd = precios[min_pais]
    ar_no_es_min = min_pais != "AR"
    dif_pct = (ar_usd - min_usd) / min_usd * 100 if ar_no_es_min else 0
    ahorro_usd = ar_usd - min_usd if ar_no_es_min else 0
    filas.append({
        "modelo": m, "nombre": g["mejor"]["nombre"], "cat": g["mejor"]["cat"],
        "variante": g["mejor"]["variante"], "url": g["mejor"]["url"],
        "foto": g["mejor"]["foto"], "n_variantes": len(g["filas"]),
        "por_pais": por_pais, "min_pais": min_pais, "dif_pct": dif_pct,
        "ahorro": ahorro_usd, "ar_usd": ar_usd,
    })

# ordenar: mayor diferencial primero
filas.sort(key=lambda f: -f["dif_pct"])

# ---------- HTML ----------
def celda(pais, info):
    if not info:
        return f'<td class="na" data-p="{pais}">—</td>'
    usd = info["usd"]
    local = info.get("local")
    moneda = MONEDA[pais]
    disp = ""
    if pais == "AR" and info.get("disponible") is False:
        disp = ' <span class="nostock" title="sin stock en AR">∅</span>'
    return (f'<td class="precio{" min" if False else ""}" data-p="{pais}">'
            f'<a href="{html.escape(info.get("url") or "#")}" target="_blank">'
            f'${usd:,.2f}</a>{disp}'
            f'<div class="local">{SIMBOLO[moneda]}{local:,.2f} {moneda}</div></td>')

cards = []
for f in filas:
    min_pais = f["min_pais"]
    tds = []
    for p in PAISES:
        info = f["por_pais"].get(p)
        es_min = p == min_pais
        td = celda(p, info)
        if es_min and info:
            td = td.replace('<td class="precio" data-p', '<td class="precio min" data-p')
        tds.append(td)
    badge = ""
    if min_pais != "AR":
        badge = (f'<span class="badge ext">{min_pais} es {f["dif_pct"]:.0f}% más barato '
                 f'(~${f["ahorro"]:,.0f} USD menos)</span>')
    else:
        badge = '<span class="badge ar">🇦🇷 Argentina es el más barato</span>'
    foto = (f'<img src="{html.escape(f["foto"] or "")}" loading="lazy" '
            f'onerror="this.style.display=\'none\'">') if f["foto"] else '<div class="nofoto">—</div>'
    cards.append(f"""
<tr data-dif="{f['dif_pct']:.1f}" data-armin="{1 if min_pais == 'AR' else 0}" data-arusd="{f['ar_usd']:.2f}" data-ahorro="{f['ahorro']:.2f}">
  <td class="foto">{foto}</td>
  <td class="prod">
    <a href="{html.escape(f['url'] or '#')}" target="_blank"><b>{html.escape(f['nombre'] or '')}</b></a>
    <div class="sub">{html.escape(f['cat'] or '')} · modelo {f['modelo']} · {f['n_variantes']} variantes AR</div>
    {badge}
  </td>
  {''.join(tds)}
</tr>""")

n_ar_min = sum(1 for f in filas if f["min_pais"] == "AR")
n_ext = len(filas) - n_ar_min
avg_dif = sum(f["dif_pct"] for f in filas if f["dif_pct"]) / max(1, n_ext)

JS = """<script>
let busqueda='', rango='todo';
function paisesVisibles(){
  const off=new Set([...document.querySelectorAll('.chip.off')].map(c=>c.dataset.f));
  return [...document.querySelectorAll('th[data-p]')].map(t=>t.dataset.p).filter(p=>!off.has(p));
}
function okRango(tr){
  if(rango==='todo')return true;
  const dif=parseFloat(tr.dataset.dif), armin=tr.dataset.armin==='1';
  if(rango==='armin')return armin;
  if(armin)return false;
  if(rango==='100+')return dif>100;
  return dif<=parseFloat(rango.slice(1));
}
function actualizar(){
  const vis=paisesVisibles();
  document.querySelectorAll('tbody tr').forEach(tr=>{
    const celdasPrecio=[...tr.querySelectorAll('td.precio')];
    const n=celdasPrecio.filter(td=>vis.includes(td.dataset.p)).length;
    const okTexto=tr.textContent.toLowerCase().includes(busqueda);
    tr.style.display=(n>=2&&okTexto&&okRango(tr))?'':'none';
  });
}
const chips=document.querySelectorAll('.chip');
chips.forEach(c=>c.onclick=()=>{
  const f=c.dataset.f;
  if(f==='ALL'){chips.forEach(x=>x.classList.remove('off'));document.querySelectorAll('td,th').forEach(e=>e.classList.remove('oculto'));}
  else{
    const off=c.classList.toggle('off');
    document.querySelectorAll(`[data-p="${f}"]`).forEach(e=>e.classList.toggle('oculto',off));
  }
  actualizar();
});
let orden='dif-desc';
function ordenar(){
  const tbody=document.querySelector('tbody');
  const rows=[...tbody.querySelectorAll('tr')];
  const key={
    'dif-desc':tr=>-parseFloat(tr.dataset.dif),
    'dif-asc':tr=>parseFloat(tr.dataset.dif),
    'ar-asc':tr=>parseFloat(tr.dataset.arusd),
    'ar-desc':tr=>-parseFloat(tr.dataset.arusd),
    'ahorro-desc':tr=>-parseFloat(tr.dataset.ahorro),
  }[orden];
  rows.sort((a,b)=>key(a)-key(b));
  rows.forEach(r=>tbody.appendChild(r));
  actualizar();
}
function filtrarFilas(q){busqueda=q.toLowerCase();actualizar();}
</script>"""

pagina = f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Decathlon AR vs Mundo — comparador de precios</title>
<style>
 body{{font-family:system-ui,Segoe UI,Arial;background:#f4f6f8;margin:0;color:#222}}
 .wrap{{max-width:1200px;margin:auto;padding:16px}}
 h1{{font-size:22px}} .sub{{color:#666;font-size:13px}}
 table{{width:100%;border-collapse:collapse;background:#fff;border-radius:10px;overflow:hidden;box-shadow:0 1px 4px #0002}}
 th{{background:#1f3a5f;color:#fff;padding:10px 8px;font-size:12px;text-align:center;position:sticky;top:0}}
 th.prod,td.prod{{text-align:left}}
 td{{padding:10px 8px;border-top:1px solid #eee;font-size:14px;text-align:center;vertical-align:middle}}
 td.foto img{{width:64px;height:64px;object-fit:contain}}
 td.prod a{{color:#1f3a5f;text-decoration:none}} td.prod a:hover{{text-decoration:underline}}
 .sub{{font-size:11px;color:#888;margin-top:3px}}
 .local{{font-size:11px;color:#999}}
 td.precio.min{{background:#e8f7e8;font-weight:700}}
 .na{{color:#bbb}}
 .badge{{display:inline-block;margin-top:5px;padding:2px 8px;border-radius:10px;font-size:11px;font-weight:600}}
 .badge.ext{{background:#fdecea;color:#b3261e}}
 .badge.ar{{background:#e8f7e8;color:#1b7f3b}}
 .nostock{{color:#c00}}
 .stats{{display:flex;gap:14px;flex-wrap:wrap;margin:14px 0}}
 .stat{{background:#fff;border-radius:8px;padding:10px 16px;box-shadow:0 1px 3px #0001;font-size:14px}}
 .stat b{{font-size:20px;display:block}}
 .filters{{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin:14px 0}}
 .chip{{border:1px solid #c6d0e0;background:#fff;border-radius:16px;padding:5px 14px;font-size:13px;cursor:pointer;user-select:none}}
 .chip.off{{opacity:.4;text-decoration:line-through}}
 .chip:hover{{background:#eef3fa}}
 #buscar{{padding:8px 12px;border:1px solid #c6d0e0;border-radius:8px;font-size:14px;width:260px}}
 td.oculto,th.oculto{{display:none}}
</style></head><body><div class="wrap">
<h1>Decathlon — Argentina vs el mundo</h1>
<div class="sub">Precios unificados en USD (tasas del 26/11). Match por código de artículo. Verde = país más barato.</div>
<div style="background:#fff3cd;border:1px solid #ffe08a;border-radius:8px;padding:10px 14px;margin:10px 0;font-size:13px">
 ⚠️ <b>Precios UE en verificación:</b> las columnas europeas (ES/FR/DE/BE/AT/SK/CH) están siendo relevadas nuevamente para corregir variantes de precio. BR y CL son confiables. Los diferenciales pueden estar inflados hasta que termine la corrección.
</div>
<div class="filters">
 <b style="font-size:13px">Países:</b>
 <span class="chip" data-f="ALL">Todos</span>
 {''.join(f'<span class="chip" data-f="{p}">{p}</span>' for p in PAISES)}
 <select id="rango" onchange="rango=this.value;actualizar()" style="padding:8px 10px;border:1px solid #c6d0e0;border-radius:8px;font-size:14px">
  <option value="todo">Diferencial AR: todos</option>
  <option value="armin">AR es el más barato</option>
  <option value="u10">AR hasta 10% más caro</option>
  <option value="u20">AR hasta 20% más caro</option>
  <option value="u30">AR hasta 30% más caro</option>
  <option value="u50">AR hasta 50% más caro</option>
  <option value="u60">AR hasta 60% más caro</option>
  <option value="u100">AR hasta 100% más caro</option>
  <option value="100+">AR más de 100% más caro</option>
 </select>
 <select id="orden" onchange="orden=this.value;ordenar()" style="padding:8px 10px;border:1px solid #c6d0e0;border-radius:8px;font-size:14px">
  <option value="dif-desc">Orden: diferencial mayor→menor</option>
  <option value="dif-asc">Orden: diferencial menor→mayor</option>
  <option value="ar-asc">Orden: precio AR menor→mayor</option>
  <option value="ar-desc">Orden: precio AR mayor→menor</option>
  <option value="ahorro-desc">Orden: ahorro mayor→menor</option>
 </select>
 <input id="buscar" placeholder="Buscar producto..." oninput="filtrarFilas(this.value)">
</div>
{JS}
<div class="stats">
 <div class="stat"><b>{len(filas)}</b>productos comparables</div>
 <div class="stat"><b>{n_ext}</b>más baratos afuera</div>
 <div class="stat"><b>{n_ar_min}</b>más baratos en AR</div>
 <div class="stat"><b>{avg_dif:.0f}%</b>diferencial promedio vs el más barato</div>
</div>
<table><thead><tr><th></th><th class="prod">Producto</th>
{''.join(f'<th data-p="{p}">{p}<div style="font-weight:400;font-size:10px">{MONEDA[p]}</div></th>' for p in PAISES)}
</tr></thead><tbody>
{''.join(cards)}
</tbody></table>
<div class="sub" style="margin-top:10px">Generado {__import__('datetime').datetime.now():%d/%m/%Y %H:%M} · precios públicos: AR (Shopify completo), BR (VTEX), CL/ES-PI (parcial), UE (ES/FR/DE/BE/AT/SK/CH en curso). El precio mostrado por país es el menor encontrado entre variantes.</div>
</div></body></html>"""

out = BASE / "compare_decathlon.html"
out.write_text(pagina, encoding="utf-8")
print(f"{len(filas)} productos comparables -> {out}")
print(f"AR mas barato: {n_ar_min} | exterior mas barato: {n_ext} | dif prom: {avg_dif:.1f}%")
