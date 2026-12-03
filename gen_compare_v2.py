"""Genera compare_v2.html — version del mockup con TODOS los productos.

Cruza compare_decathlon.html (precios por pais, fotos, locales) con
calc_importacion.html DATA (fob_est real por modelo) para alimentar el
panel de analisis fiscal solo donde hay FOB validado.
"""
import json
import re
import html as H
from pathlib import Path

BASE = Path(__file__).parent

# ---------- calc DATA: fob real por modelo ----------
src_calc = open(BASE / 'calc_importacion.html', encoding='utf-8').read()
calc = {d['m']: d for d in json.loads(
    re.search(r'DATA = (\[.*?\]);', src_calc, re.S).group(1))}

# ---------- filas del comparador actual ----------
src_cmp = open(BASE / 'compare_decathlon.html', encoding='utf-8').read()
rows = re.findall(r'<tr[^>]*data-[^>]*>.*?</tr>', src_cmp, re.S)

# ---------- EAN y SKU por modelo (catálogo AR) ----------
ean_by_model = {}
skus_by_model = {}
for rec in json.load(open(BASE / 'decathlon_ar.json', encoding='utf-8')):
    m = str(rec.get('modelo') or '')
    e = str(rec.get('ean') or '').strip()
    sk = str(rec.get('sku') or '').strip()
    if m and e.isdigit() and m not in ean_by_model:
        ean_by_model[m] = e
    if m and sk.isdigit():
        skus_by_model.setdefault(m, set()).add(sk)

items = []
for r in rows:
    name = re.search(r'<b>(.*?)</b>', r, re.S)
    dif = re.search(r'data-dif="([\d.-]+)"', r)
    armin = re.search(r'data-armin="(\d)"', r)
    img = re.search(r'<img src="([^"]+)"', r)
    if not name or not dif:
        continue
    sub = re.search(r'<div class="sub">(.*?)</div>', r, re.S)
    cat = ''
    if sub:
        cat = H.unescape(re.sub(r'<[^>]+>', '', sub.group(1))).strip()
        cat = re.sub(r'\s+', ' ', cat)
    prices, locs = {}, {}
    for mm in re.finditer(r'<td class="[^"]*" data-p="(\w+)"[^>]*>(.*?)</td>',
                          r, re.S):
        p, cell = mm.group(1), mm.group(2)
        if 'na' in mm.group(0)[:40]:
            continue
        pr = re.search(r'\$\s*(\d[\d,]*(?:\.\d+)?)', cell)
        lm = re.search(r'class="local">([^<]+)', cell)
        if pr:
            prices[p] = round(float(pr.group(1).replace(',', '')), 2)
        if lm:
            locs[p] = lm.group(1).strip()
    if 'AR' not in prices:
        continue
    mod = (re.search(r'modelo (\d+)', cat or '') or [None, ''])[1]
    fob = calc.get(mod, {}).get('f')
    items.append({
        'm': mod,
        'n': H.unescape(re.sub('<.*?>', '', name.group(1))).strip(),
        'c': cat,
        'dif': float(dif.group(1)),
        'armin': armin.group(1) == '1' if armin else False,
        'p': prices, 'l': locs,
        'fob': fob,
        'ean': ean_by_model.get(mod),
        'skus': sorted(skus_by_model.get(mod, ())) or None,
        'foto': img.group(1) if img else None,
    })

print(f'{len(items)} productos')
con_fob = sum(1 for i in items if i['fob'])
print(f'{con_fob} con FOB validado (panel fiscal)')

# ---------- template: mockup_compare.html con DATA inyectado ----------
tpl = open(BASE / 'mockup_compare.html', encoding='utf-8').read()
start = tpl.index('const DATA=[')
end = tpl.index('];', start) + 2
js_data = 'const DATA=' + json.dumps(items, ensure_ascii=False) + ';\n'
out = tpl[:start] + js_data + tpl[end:]

# ajustar textos del header (stats reales)
out = out.replace('1.411 productos comparables en 15 países.',
                  f'{len(items)} productos comparables en 15 países.')
out = out.replace('<div class="v">1.411</div>',
                  f'<div class="v">{len(items):,}</div>'.replace(',', '.'))
# titulos
out = out.replace('<title>Mockup — Decathlon AR vs Mundo</title>',
                  '<title>Decathlon AR vs Mundo — comparador de precios</title>')
out = out.replace('mockup con datos reales',
                  'precios públicos · solo informativo')

open(BASE / 'compare_v2.html', 'w', encoding='utf-8').write(out)
print('-> compare_v2.html', len(out) // 1024, 'KB')
