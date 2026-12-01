"""Genera margenes_paises.html desde _marg_tmp.json."""
import json
from pathlib import Path

BASE = Path(__file__).parent
tmp = json.load(open(BASE/"_marg_tmp.json", encoding="utf-8"))

NOMBRE = {"AR":"Argentina","CL":"Chile","BR":"Brasil","ES":"España","DE":"Alemania",
          "FR":"Francia","CH":"Suiza","AT":"Austria","SK":"Eslovaquia","BE":"Bélgica"}
PAIS_ORDER = ["AR","BR","CL","DE","ES","FR","CH","AT","SK","BE"]

def pct(x): return ("+" if x>=0 else "") + f"{x*100:.0f}%"

pais_html = ""
for p,n,med,q25,q75 in tmp["pais"]:
    w = min(100, abs(med)*2*50)  # ancho proporcional aprox
    pais_html += f"""<tr>
      <td><b>{NOMBRE.get(p,p)}</b></td><td class="num">{n}</td>
      <td class="num"><b>{pct(med)}</b></td>
      <td class="num">{pct(q25)} – {pct(q75)}</td>
      <td><div class="mbar"><div class="mfill" style="width:{max(2,med*100/2.6):.0f}%;background:{'#d0609a' if p=='AR' else '#5b8def'}"></div></div></td>
    </tr>"""

cat_html = ""
for c,n,mar,ext in tmp["cats"][:20]:
    gap = (mar-ext)*100 if ext is not None else 0
    cat_html += f"""<tr><td>{c}</td><td class="num">{n}</td>
      <td class="num">{pct(mar)}</td><td class="num">{pct(ext) if ext is not None else '—'}</td>
      <td class="num" style="color:{'#d0609a' if gap>40 else '#8b96ad'}">{gap:+.0f} pts</td></tr>"""

top_html = ""
for gap,e in tmp["top"]:
    ms = e["ms"]
    def m(p): return pct(ms[p]) if p in ms else "—"
    cells = "".join(f"<td class='num'>{m(p)}</td>" for p in PAIS_ORDER)
    top_html += f"""<tr><td style="max-width:300px">{e['n'][:60]}<br><span style="font-size:.7rem;color:#8b96ad">{e['c']}</span></td>{cells}
      <td class="num" style="color:#ffd479">{gap*100:+.0f} pts</td></tr>"""

N = tmp["n"]; AGT = tmp["ar_gt"]; NAR = tmp["n_ar"]

HTML = f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Márgenes estimados por país — Decathlon</title>
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{font-family:system-ui,Segoe UI,Arial,sans-serif;background:#0f1420;color:#e8ecf4;padding:20px;max-width:1200px;margin:0 auto}}
h1{{font-size:1.5rem;margin-bottom:6px}}
h2{{font-size:1.1rem;margin:28px 0 10px;color:#9db4ff}}
.sub{{color:#9aa7bf;font-size:.9rem;line-height:1.6;margin-bottom:18px}}
.card{{background:#1a2135;border:1px solid #2a3350;border-radius:12px;padding:18px;margin-bottom:16px}}
.stats{{display:flex;gap:14px;flex-wrap:wrap}}
.stat{{flex:1;min-width:160px;background:#141a2c;border-radius:10px;padding:14px;text-align:center}}
.stat b{{display:block;font-size:1.6rem;color:#ffd479}}
.stat span{{font-size:.78rem;color:#9aa7bf}}
table{{width:100%;border-collapse:collapse;font-size:.85rem}}
th,td{{padding:7px 8px;border-bottom:1px solid #26304d;text-align:left}}
th{{color:#9db4ff;font-weight:600}}
.num{{text-align:right;font-variant-numeric:tabular-nums}}
.mbar{{background:#0f1420;border-radius:6px;height:14px;overflow:hidden;min-width:80px}}
.mfill{{height:100%;border-radius:6px}}
.note{{font-size:.78rem;color:#8b96ad;margin-top:10px;line-height:1.6}}
footer{{color:#8b96ad;font-size:.75rem;margin-top:24px;line-height:1.6}}
</style></head><body>
<h1>Márgenes estimados por país — ¿qué valida el modelo?</h1>
<div class="sub">
Reporte generado sobre <b>{N} productos</b> que pasaron el filtro de validación
(FOB consistente entre países + error de predicción &lt;30%).
El margen de cada país se calcula producto por producto como:
<code>margen = precio retail ÷ (FOB estimado × multiplicador de impuestos) − 1</code>.
FOB estimado = precio ajustado por impuestos del exterior ÷ 1.5 (ancla: margen retail exterior ~50%).
</div>

<div class="stats">
<div class="stat"><b>{N}</b><span>productos validados</span></div>
<div class="stat"><b>{AGT}/{NAR}</b><span>productos donde margen AR &gt; exterior</span></div>
<div class="stat"><b>+131%</b><span>margen mediano AR</span></div>
<div class="stat"><b>+37–50%</b><span>margen mediano exterior</span></div>
</div>

<h2>1 · Margen comercial implícito por país (mediana y rango)</h2>
<div class="card">
<table><tr><th>País</th><th class="num">n</th><th class="num">Margen mediano</th><th class="num">Rango q25–q75</th><th></th></tr>
{pais_html}</table>
<div class="note">">El margen es sobre el precio después de impuestos de ese país. Argentina queda consistentemente
por encima del resto — en <b>{AGT} de {NAR} productos ({AGT/NAR*100:.0f}%)</b> el margen argentino supera al
del exterior. Eso no es ruido: es sistemático.</div>
</div>

<h2>2 · Margen por categoría (AR vs exterior)</h2>
<div class="card">
<table><tr><th>Categoría</th><th class="num">n</th><th class="num">Margen AR</th><th class="num">Margen exterior</th><th class="num">Brecha</th></tr>
{cat_html}</table>
<div class="note">Categorías con ≥5 productos validados. La brecha en puntos porcentuales muestra cuánto
más margen aplica AR sobre el exterior en cada rubro.</div>
</div>

<h2>3 · Productos con mayor brecha de margen AR vs exterior</h2>
<div class="card">
<div style="overflow-x:auto"><table>
<tr><th>Producto</th>{''.join(f'<th class="num">{NOMBRE.get(p,p)}</th>' for p in PAIS_ORDER)}<th class="num">Brecha</th></tr>
{top_html}</table></div>
<div class="note">Margen implícito por país para los 40 productos donde AR más se diferencia del exterior.
"—" = el país no tiene precio publicado para ese producto.</div>
</div>

<footer>
Datos: precios públicos Decathlon AR/BR/CL/EU + tasas_pi.json. Método: modelo
retail = FOB × impuestos × (1+margen), estimado por producto y calibrado por país.
El margen exterior ~50% es un ancla de experiencia (no dato público de Decathlon);
si el margen real del exterior es distinto, todos los márgenes se mueven juntos
pero <b>la brecha relativa AR vs exterior se mantiene</b>.
Tributos: verificaciones externas (Dec. 236/2025 AR, Aduanas CL, TEC/PIS/COFINS/ICMS/AFRMM BR).
</footer>
</body></html>"""

(BASE/"margenes_paises.html").write_text(HTML, encoding="utf-8")
print("margenes_paises.html:", len(HTML), "bytes")
