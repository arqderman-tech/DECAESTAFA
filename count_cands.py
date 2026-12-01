import re, json

ar = json.load(open('decathlon_ar.json', encoding='utf-8'))
modelos_ar = set()
for f in ar:
    for campo in (f.get('modelo'), f.get('variante'), f.get('nombre')):
        for m in re.findall(r'(?<!\d)(\d{7})(?!\d)', campo or ''):
            modelos_ar.add(m)

cands = []
for sm in ('es_sitemap0.xml', 'es_sitemap1.xml'):
    d = open(sm, encoding='utf-8').read()
    for u in re.findall(r'<loc>(https://www\.decathlon\.es/[^<]+)</loc>', d):
        if '/es/p/' not in u:
            continue
        m = re.search(r'/m(\d{7})', u) or re.search(r'c\d*m(\d{7})', u)
        if m and m.group(1) in modelos_ar:
            cands.append(u)

# dedup
cands = list(dict.fromkeys(cands))
print('candidatas totales:', len(cands))
json.dump(cands, open('es_candidatas.json', 'w'))
