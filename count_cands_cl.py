import re, json

ar = json.load(open('decathlon_ar.json', encoding='utf-8'))
modelos_ar = set()
for f in ar:
    for campo in (f.get('modelo'), f.get('variante'), f.get('nombre')):
        for m in re.findall(r'(?<!\d)(\d{7})(?!\d)', campo or ''):
            modelos_ar.add(m)

urls = [u.strip() for u in open('cl_sitemap_urls.txt', encoding='utf-8') if u.strip()]
cands = []
for u in urls:
    if '/p/' not in u:
        continue
    m = re.search(r'/m(\d{7})', u) or re.search(r'c\d*m(\d{7})', u)
    if m and m.group(1) in modelos_ar:
        cands.append(u)

cands = list(dict.fromkeys(cands))
print('candidatas CL:', len(cands))
json.dump(cands, open('cl_candidatas.json', 'w'))
