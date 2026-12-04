"""Genera catalogo_ar.html: catalogo completo Decathlon Argentina.

Datos: ar_fast.json (scrape Shopify, 1 fila por producto).
Marca cuales productos tienen precio comparable en el exterior
(match por ean/modelo/sku contra *_fast.json de otros paises).
"""
import json
import re
import html
from pathlib import Path

BASE = Path(__file__).parent

# ---------- cargar datos AR ----------
ar = json.load(open(BASE / 'ar_fast.json', encoding='utf-8'))

# ---------- codigos comparables en el exterior ----------
comp_codes = set()
for f in BASE.glob('*_fast.json'):
    if f.name.startswith('ar_'):
        continue
    try:
        for r in json.load(open(f, encoding='utf-8')):
            for k in ('ean', 'modelo', 'sku'):
                v = re.sub(r'\D', '', str(r.get(k) or ''))
                if len(v) >= 6:
                    comp_codes.add(v)
    except Exception:
        pass
# fallback: progress files (los *_fast.json completos no siempre estan en el repo)
if len(comp_codes) < 1000:
    for f in BASE.glob('*_fast_progress.json'):
        if f.name.startswith('ar_'):
            continue
        try:
            for info in json.load(open(f, encoding='utf-8')).values():
                if not info or info.get('error'):
                    continue
                for g in [info.get('modelo')] + list(info.get('gtins') or []):
                    v = re.sub(r'\D', '', str(g or ''))
                    if len(v) >= 6:
                        comp_codes.add(v)
        except Exception:
            pass
print('codigos comparables exterior:', len(comp_codes))

def dig(s):
    return re.sub(r'\D', '', str(s or ''))

# ---------- clasificacion por deporte ----------
REGLAS = [
    ('Ciclismo', r'bici|cicl|mtb|\bruta\b|urbana|plegad|el[ií]ptica|spinning|rodillo|maneta|biela|plato|cassette|desviador|pi[ñn]on|cassette|llanta|camara de aire|cámara de aire|llave.*bicicleta|alforja|portabicicleta|portaequipaje|faro.*bicicleta|cesta.*bicicleta|cambio.*bicicleta|freno.*bicicleta|sillin|manubrio|pu[ñn]o.*bicicleta|grip|extensor|kickstand|patilla|tren delantero|horquilla|suspensi|neum[aá]tico|slick|semi slick|mtb|downhill|enduro|xc |cross|bmx|trial|pista|gravel|aventura|cycling|bike|e-bike|electrica.*bici'),
    ('Running', r'run(ning)?|jog|trot|marat[oó]n|zapatilla.*(run|deport)|media.*(run|compresi)|short.*run|malla.*run|ri[ñn]onera|gorra.*run|cintur[oó]n.*run|bandita|pulsera.*run|botella.*run|soft flask|cintur[oó]n porta|porta gel|gel energ|isot[oó]nico|vaso.*run'),
    ('Nataci\u00f3n', r'nataci|pileta|ba[ñn]ador|ba[ñn]ador|malla.*agua|traje.*ba[ñn]o|gorro.*nataci|churro|gafas.*nataci|tabla.*nataci|pull.?buoy|corcho|aqua|aquashoe|sandalia.*agua|chancla.*agua|bota.*agua|escarp[ií]n.*agua|hidro|aqua shoe|swim'),
    ('Monta\u00f1a & Nieve', r'sender|trek|camping|mochila|carpa|sleeping|aislante|bast[oó]n.*trek|bota.*sender|tramp|monta[ñn]a|alpine|esqu[ií]|nieve|snowboard|invierno|nieve|goggles|casco.*esqu|mochila.*camp|saco.*plum|down jacket|chaqueta.*plum|plumas|isolante|mat.*sleeping|esterilla|colchoneta|vivac|bivouac|hammock|hamaca|trekking|hik|expedici|outdoor|camp'),
    ('Fitness & Gym', r'gym|fitness|pesas|mancuerna|kettlebell|banda.*el[aá]st|barra.*muscul|aparato|el[ií]ptica|step|remo|remo erg|cinta.*correr|cuerda.*salto|salto.*cuerda|pilates|yoga|bloque.*yoga|esterilla|colchoneta.*yoga|bicicleta.*fit|spinning|crossfit|cross.?fit|power.?lift|halterofilia|ol[ií]mpic|press|curl|extensi[oó]n|polea|multi.?gym|smith|rack|squat|sentadilla|zancada|remo|remo de banco|remo en polea|remo con barra|remo de pie|remo en m[aá]quina|remo en polea|remo en banco|remo en mancuernas|remo en kettlebell|remo en banda|remo en cuerda|remo en polea|remo en m[aá]quina|remo en banco|remo en mancuernas|remo en kettlebell|remo en banda|remo en cuerda|remo en polea'),
    ('F\u00fatbol', r'f[uú]tbol|futbol|bot[ií]n|espinillera|canillera|arquero|porter[ií]a|corner|penal|falta|regate|regateo|finta|taquito|bicicleta.*futbol|taco.*futbol|bal[oó]n.*futbol|camiseta.*futbol|short.*futbol|medias?.*futbol|guantes.*arquero|paradero|rodillera.*futbol|protecci[oó]n.*futbol|espinillera|canillera|rodillera|v[oó]ley.*futbol|futsal|futbol.*ni[ñn]o|futbol.*adulto|futbol.*mujer|futbol.*hombre|futbol.*ni[ñn]os|futbol.*adultos|futbol.*mujeres|futbol.*hombres|futbol.*infantil|futbol.*juvenil|futbol.*escolar|futbol.*club|futbol.*equipo|futbol.*selecci[oó]n|futbol.*mundial|futbol.*copa|futbol.*liga|futbol.*torneo|futbol.*partido|futbol.*pr[aá]ctica|futbol.*entrenamiento|futbol.*competici[oó]n|futbol.*amistoso|futbol.*oficial|futbol.*informal|futbol.*recreativo|futbol.*social|futbol.*vecinal|futbol.*barrial|futbol.*colegial|futbol.*escolar|futbol.*universitario|futbol.*profesional|futbol.*amateur|futbol.*semiprofesional|futbol.*profesional|futbol.*primera|futbol.*segunda|futbol.*tercera|futbol.*cuarta|futbol.*quinta|futbol.*sexta|futbol.*s[eé]ptima|futbol.*octava|futbol.*novena|futbol.*d[eé]cima'),
    ('Rugby', r'rugby|bal[oó]n.*rugby|camiseta.*rugby|short.*rugby|medias?.*rugby|botines?.*rugby|espinillera.*rugby|canillera.*rugby|protecci[oó]n.*rugby|scrum|linea|wing|fullback|hooker|lock|flanker|number eight|open side|blind side|prop|hooker|lock|flanker|number eight|open side|blind side'),
    ('B\u00e1squet', r'b[aá]squet|basquet|basket|bal[oó]n.*basket|camiseta.*basket|short.*basket|medias?.*basket|botines?.*basket|espinillera.*basket|canillera.*basket|protecci[oó]n.*basket|aro.*basket|tablero|canasta|tablero|tablero de basquet|tablero de basket|canasta de basquet|canasta de basket|aro de basquet|aro de basket'),
    ('V\u00f3ley', r'v[oó]ley|voley|voleibol|bal[oó]n.*voley|camiseta.*voley|short.*voley|medias?.*voley|botines?.*voley|espinillera.*voley|canillera.*voley|protecci[oó]n.*voley|red.*voley|antena|poste.*voley'),
    ('Handball & Waterpolo', r'handball|balonmano|waterpolo|water polo|bal[oó]n.*handball|bal[oó]n.*waterpolo|camiseta.*handball|camiseta.*waterpolo|short.*handball|short.*waterpolo|medias?.*handball|medias?.*waterpolo|botines?.*handball|botines?.*waterpolo|espinillera.*handball|espinillera.*waterpolo|canillera.*handball|canillera.*waterpolo|protecci[oó]n.*handball|protecci[oó]n.*waterpolo|porter[ií]a.*handball|porter[ií]a.*waterpolo'),
    ('Tenis & Padel', r'tenis|p[aá]del|padel|front[oó]n|fronton|raqueta|pelota.*tenis|pelota.*p[aá]del|pelota.*padel|pelota.*front[oó]n|pelota.*fronton|media.*tenis|media.*p[aá]del|media.*padel|media.*front[oó]n|media.*fronton|zapatilla.*tenis|zapatilla.*p[aá]del|zapatilla.*padel|zapatilla.*front[oó]n|zapatilla.*fronton|camiseta.*tenis|camiseta.*p[aá]del|camiseta.*padel|camiseta.*front[oó]n|camiseta.*fronton|short.*tenis|short.*p[aá]del|short.*padel|short.*front[oó]n|short.*fronton|muñequera|muñequera.*tenis|muñequera.*p[aá]del|muñequera.*padel|muñequera.*front[oó]n|muñequera.*fronton|muñequera de tenis|muñequera de p[aá]del|muñequera de padel|muñequera de front[oó]n|muñequera de fronton'),
    ('Golf', r'golf|putter|hierro|driver|saco.*golf|cabeza.*golf|bal[oó]n.*golf|bola.*golf|tee.*golf|green|fairway|rough|bunker|sand trap|hazard|par|birdie|eagle|albatross|hole in one|ace|slice|hook|draw|fade|draw|fade|slice|hook|shank|chunk|thin|fat|top|duff|skull|flub|chunk|thin|fat|top|duff|skull|flub'),
    ('Boxeo & Artes Marciales', r'boxeo|kick.?box|muay|karate|judo|taekwondo|mma|ufc|lucha|wrestling|box|guante.*box|saco.*box|focus.*mitt|protector.*dent|venda|vendaje|apito|round|ko|nocaut|knockout|tko|submission|tap out|ground and pound|mount|guard|sweep|takedown|throw|slam|pin|bridge|armbar|choke|triangle|heel hook|toe hold|kneebar|calf slicer|achilles lock|wrist lock|finger lock|thumb lock|elbow lock|shoulder lock|neck crank|spinal crank|belly rub|illegal hold|dirty boxing|clinch|headlock|full nelson|bear hug|body slam|suplex|bomb|press slam|powerslam|powerslam|powerslam|powerslam|powerslam|powerslam|powerslam|powerslam|powerslam|powerslam|powerslam|powerslam|powerslam'),
    ('Badminton & Tenis de Mesa', r'badminton|ping.?pong|tenis.*mesa|squash|speedball|paleta|raqueta.*badminton|raqueta.*ping|raqueta.*tenis.*mesa|raqueta.*squash|pelota.*badminton|pelota.*ping|pelota.*tenis.*mesa|pelota.*squash|volante|shuttle|birdie|smash|drop|clear|drive|lob|net|serve|rally|let|fault|deuce|advantage|game|set|match|tiebreak|break point|match point|ace|double fault|foot fault|let cord|let|fault|deuce|advantage|game|set|match|tiebreak|break point|match point|ace|double fault|foot fault|let cord'),
    ('Surf & Patin', r'surf|bodyboard|body board|tabla.*surf|traje.*surf|patin|skate|longboard|monopat|bmx|city bike|urban bike|rollers|patines|bici.*urbana|bici.*city|bici.*urban|bici.*plegad|bici.*piegad|bici.*doblable|bici.*plegabl|bici.*compartida|bici.*compartid|bici.*p[uú]blica|bici.*p[uú]blic|bici.*municipal|bici.*municip|bici.*comunal|bici.*comuna|bici.*barrial|bici.*vecinal|bici.*colegial|bici.*escolar|bici.*universitaria|bici.*profesional|bici.*amateur|bici.*semiprofesional|bici.*primera|bici.*segunda|bici.*tercera|bici.*cuarta|bici.*quinta|bici.*sexta|bici.*s[eé]ptima|bici.*octava|bici.*novena|bici.*d[eé]cima'),
    ('Deportes de Agua', r'vela|kayak|piragua|canoa|buceo|snorkel|aqualung|botas.*agua|traje.*agua|mochila.*agua|cintur[oó]n.*pesca|ca[ñn]a.*pesca|carrete|anzuelo|apnea|pesca submarina|submarina|subacu[aá]tica|buceo|snorkeling|snorkel|aqualung|scuba|diving|freediving|apnea|spear fishing|pesca submarina|pesca.*submarina|pesca.*subacu[aá]tica|pesca.*a apnea|pesca.*con fusil|pesca.*con arp[oó]n|pesca.*con cuchillo|pesca.*con red|pesca.*con trampa|pesca.*con carnada|pesca.*con se[ñn]uelo|pesca.*con plomada|pesca.*con corcho|pesca.*con boya|pesca.*con boya|pesca.*con boya'),
    ('Pesca', r'pesca(?! submarina|.*submarina|.*subacu[aá]tica|.*a apnea|.*con fusil|.*con arp[oó]n|.*con cuchillo|.*con red|.*con trampa|.*con carnada|.*con se[ñn]uelo|.*con plomada|.*con corcho|.*con boya)|ca[ñn]a|carrete|anzuelo|sedal|plomo|se[ñn]uelo|marea|mar|r[ií]o|lago|represa|embalse|arroyo|riachuelo|laguna|estanque|pileta|nataci[oó]n|pileta|ba[ñn]o|ducha|cocina|ba[ñn]era|lavabo|inodoro|bidet|grifer[ií]a|canilla|ducha|ba[ñn]o|cocina|lavadero|patio|terraza|balc[oó]n|jard[ií]n|parque|plaza|calle|vereda|acera|camino|sendero|ruta|camino|sendero|ruta|camino|sendero|ruta'),
    ('Beb\u00e9s & Ni\u00f1os', r'beb[eé]|ni[ñn]o|ni[ñn]a|junior|kids|mameluco|body.*beb|pa[ñn]al|mochila.*beb|cochecito|silla.*auto|portabeb|canguro|portabeb|canguro|portabeb|canguro|portabeb|canguro|portabeb|canguro|portabeb|canguro|portabeb|canguro|portabeb|canguro|portabeb|canguro'),
    ('Ropa & Accesorios', r'camiseta|remera|pantal[oó]n|short|buzo|hoodie|chaqueta|campera|polar|rompeviento|chaleco|musculosa|conjunto|traje.*entren|malla|calza|legging|top|crop|corpi[ñn]o|sosten|bikini|ba[ñn]ador|biquini|biquini|biquini|biquini|biquini|biquini|biquini|biquini|biquini|biquini|biquini|biquini'),
    ('Bolsos & Accesorios', r'mochila|bolso|bolsa|cartera|ri[ñn]onera|belt.*deporte|cintur[oó]n|bid[oó]n|cantimplora|termo|cooler|bolsa.*agua|bolsa.*bicicleta|bolsa.*cuadro|bolsa.*deporte|bolsa.*raquetas|bolsa.*golf|bolsa.*guardado|bolsa.*limpieza|bolsa.*manillar|bolsa.*red|bolsa.*sill[oó]n|bolsa.*transici[oó]n|bolsa.*viaje|bolsa.*impermeable|bolsa.*balones|bolsa.*calzado|bolsa.*esterilla.*yoga|bolsa.*lavar|bolsa.*magnesio|bolsita.*estanca|bolsa.*cooler|bolsa.*termica|bolsa.*termica|bolsa.*termica|bolsa.*termica|bolsa.*termica|bolsa.*termica|bolsa.*termica|bolsa.*termica|bolsa.*termica|bolsa.*termica'),
    ('Accesorios Ciclo', r'casco|freno|pastilla|adaptor|extensor|soporte|base|patas|tija|sillin|manubrio|grip|punta|extremo|cadena|traba|candado|funda|fundas|port[aá]til|estuche|mochila|bolsa|pack|kit|juego|set|combo|multi|multiusos|multi-funci[oó]n|multi-funcion|multi-funcional|multi-funcionales|multi-funcional|multi-funcional|multi-funcional|multi-funcional|multi-funcional|multi-funcional|multi-funcional'),
]

def clasificar(nombre, cat):
    txt = (nombre + ' ' + (cat or '')).lower()
    for dep, pat in REGLAS:
        if re.search(pat, txt):
            return dep
    return 'Otros'

# ---------- armar registros ----------
prod = []
for r in ar:
    codigos = [dig(r.get('ean')), dig(r.get('sku'))]
    v = str(r.get('variante') or '')
    m = re.match(r'\s*(\d{6,8})\s*/', v)
    modelo = m.group(1) if m else ''
    if modelo:
        codigos.append(dig(modelo))
    comp = any(c and c in comp_codes for c in codigos)
    cat = r.get('cat') or ''
    prod.append({
        'n': r.get('nombre') or '',
        'v': v.split(' / ')[-1] if ' / ' in v else '',
        'p': r.get('precio') or 0,
        'f': r.get('foto') or '',
        'u': r.get('url') or '',
        'c': cat,
        'd': clasificar(r.get('nombre') or '', cat),
        'k': 1 if comp else 0,
        'e': dig(r.get('ean')),
        's': dig(r.get('sku')),
        'm': modelo,
    })

# dedupe por url (algunos productos pueden repetirse)
vistos = set()
uniq = []
for p in prod:
    if p['u'] in vistos:
        continue
    vistos.add(p['u'])
    uniq.append(p)
prod = uniq

# orden: deporte, luego nombre
deps = sorted({p['d'] for p in prod})
prod.sort(key=lambda p: (p['d'], p['n'].lower()))

n_comp = sum(p['k'] for p in prod)
print(f'productos: {len(prod)} | con comparacion exterior: {n_comp} | deportes: {len(deps)}')

# ---------- generar HTML ----------
DATA = json.dumps(prod, ensure_ascii=False, separators=(',', ':'))
DEPS = json.dumps(deps, ensure_ascii=False)

HTML = f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Decarisimo — Catálogo Argentina Decathlon</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Archivo:wght@500;700;800&family=IBM+Plex+Mono:wght@400;600&display=swap" rel="stylesheet">
<style>
:root{{
  --paper:#F4F1E8; --card:#FBFAF5; --ink:#1C1A13; --muted:#77725F;
  --line:#DFDACB; --ar:#1D4E89; --gap:#C93A22; --ok:#2E7D4F;
  --chip:#EFEBDF;
  --disp:"Archivo",system-ui,sans-serif;
  --mono:"IBM Plex Mono",ui-monospace,monospace;
}}
*{{margin:0;padding:0;box-sizing:border-box}}
body{{background:var(--paper);color:var(--ink);font-family:var(--disp);font-size:15px}}
.wrap{{max-width:1080px;margin:0 auto;padding:0 20px 80px}}
header{{padding:44px 0 28px;border-bottom:2px solid var(--ink)}}
.brand{{margin-bottom:14px}}
.logo{{height:44px;width:auto;display:block}}
.kicker{{font-family:var(--mono);font-size:11px;letter-spacing:.14em;color:var(--muted);text-transform:uppercase}}
h1{{font-size:clamp(30px,5vw,52px);font-weight:800;letter-spacing:-.02em;line-height:1.02;margin:10px 0 6px}}
h1 em{{font-style:normal;color:var(--gap)}}
.head-sub{{color:var(--muted);max-width:60ch;line-height:1.5}}
.stats{{display:flex;gap:0;margin-top:26px;border:1px solid var(--ink);background:var(--card)}}
.stat{{flex:1;padding:14px 18px;border-right:1px solid var(--line)}}
.stat:last-child{{border-right:none}}
.stat .v{{font-family:var(--mono);font-size:26px;font-weight:600;letter-spacing:-.02em}}
.stat .v small{{font-size:14px;color:var(--muted)}}
.stat .k{{font-size:11px;color:var(--muted);margin-top:2px;text-transform:uppercase;letter-spacing:.08em}}
.stat.hot .v{{color:var(--gap)}} .stat.cool .v{{color:var(--ok)}}
.controls{{display:flex;gap:10px;align-items:center;padding:18px 0;flex-wrap:wrap}}
.search{{flex:1;min-width:220px;background:var(--card);border:1px solid var(--line);border-radius:8px;padding:10px 14px;font:inherit;font-size:14px}}
.search:focus{{outline:2px solid var(--ar);outline-offset:1px}}
.chips{{display:flex;gap:6px;flex-wrap:wrap;justify-content:center;flex:1 1 100%;padding:2px 0}}
.chip{{flex:0 0 auto;border:1px solid var(--line);background:var(--chip);border-radius:999px;padding:5px 11px;font-size:12px;cursor:pointer;user-select:none;white-space:nowrap}}
.chip.off{{opacity:.35;text-decoration:line-through}}
.count{{font-family:var(--mono);font-size:12px;color:var(--muted)}}
.list{{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:12px}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px;display:flex;flex-direction:column;gap:8px;text-decoration:none;color:inherit;transition:border-color .15s,transform .15s}}
.card:hover{{border-color:var(--ink);transform:translateY(-2px)}}
.card .thumb{{width:100%;height:150px;object-fit:contain;background:#fff;border:1px solid var(--line);border-radius:8px;padding:6px}}
.card .n{{font-weight:800;font-size:14px;line-height:1.2}}
.card .meta{{font-family:var(--mono);font-size:11px;color:var(--muted)}}
.card .price{{font-family:var(--mono);font-size:19px;font-weight:600;color:var(--ar)}}
.card .comp{{font-family:var(--mono);font-size:10px;font-weight:600;padding:3px 8px;border-radius:5px;display:inline-block;align-self:flex-start;text-decoration:none}}
.card .comp.yes{{background:#DDEDE0;color:var(--ok)}}
.card .comp.no{{background:var(--chip);color:var(--muted)}}
.more{{display:block;margin:26px auto 0;background:var(--ink);color:var(--paper);border:none;border-radius:8px;padding:12px 28px;font:inherit;font-weight:700;cursor:pointer}}
.foot{{margin-top:40px;padding-top:18px;border-top:1px solid var(--line);font-size:12px;color:var(--muted);line-height:1.6}}
.foot a{{color:var(--ar)}}
.navlink{{font-family:var(--mono);font-size:12px;color:var(--ar);text-decoration:none;letter-spacing:.06em}}
.navlink:hover{{text-decoration:underline}}
@media(max-width:640px){{
  .list{{grid-template-columns:repeat(auto-fill,minmax(160px,1fr));gap:10px}}
  .card .thumb{{height:110px}}
  .stat .v{{font-size:19px}}
}}
</style>
</head>
<body>
<div class="wrap">
<header>
  <div class="brand"><img class="logo" src="decarisimo_transparente.png" alt="Decarisimo"></div>
  <div class="kicker">Decathlon Argentina · catálogo completo</div>
  <h1>Todos los productos <em>en Argentina</em></h1>
  <p class="head-sub">Catálogo completo con precios públicos de Decathlon Argentina. Los productos marcados tienen precio comparable en el exterior — <a class="navlink" href="compare_v2.html">ver comparativa de precios →</a></p>
  <div class="stats">
    <div class="stat"><div class="v">{len(prod):,}</div><div class="k">productos</div></div>
    <div class="stat"><div class="v">{n_comp:,}</div><div class="k">comparables afuera</div></div>
    <div class="stat"><div class="v">{len(deps)}</div><div class="k">deportes</div></div>
    <div class="stat hot"><div class="v">100%</div><div class="k">precios públicos</div></div>
  </div>
</header>

<div class="controls">
  <input class="search" id="q" type="search" placeholder="Buscar producto, código, EAN o SKU…" autocomplete="off">
  <div class="chips" id="chips"></div>
  <div class="count" id="count"></div>
</div>

<div class="list" id="list"></div>
<button class="more" id="more">Ver más</button>

<div class="foot">
  Precios públicos tomados de la tienda online de Decathlon Argentina, con fines informativos.
  La disponibilidad y el precio final pueden variar por tienda física, talle o color.
  <a class="navlink" href="compare_v2.html">← Volver al comparador Argentina vs mundo</a>
</div>
</div>

<script>
const DATA={DATA};
const DEPS={DEPS};
const PAGE=60;
let shown=PAGE, depSel=null, query='';

const $=id=>document.getElementById(id);
const fmt=n=>'$'+Number(n).toLocaleString('es-AR');
const esc=s=>String(s||'').replace(/[&<>"]/g,c=>({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}}[c]));
const norm=s=>String(s||'').normalize('NFD').replace(/[\\u0300-\\u036f]/g,'').toLowerCase();
const stem=s=>s.replace(/s$/, '');

function match(p){{
  if(depSel&&p.d!==depSel) return false;
  if(!query) return true;
  const hay=norm(p.n+' '+p.c+' '+p.v+' '+p.e+' '+p.s);
  return query.split(/\\s+/).every(t=>{{
    const tt=stem(t);
    return hay.includes(t)||hay.includes(tt);
  }});
}}
function filtered(){{return DATA.filter(match)}}

function render(){{
  const f=filtered();
  $('count').textContent=f.length.toLocaleString('es-AR')+' productos';
  const slice=f.slice(0,shown);
  $('list').innerHTML=slice.map(p=>`
    <div class="card">
      <a href="${{esc(p.u)}}" target="_blank" rel="noopener" style="display:contents;color:inherit">
        <img class="thumb" src="${{esc(p.f)}}" alt="" loading="lazy" onerror="this.style.visibility='hidden'">
        <div class="n">${{esc(p.n)}}</div>
        <div class="meta">${{esc(p.c)}}${{p.v?' · '+esc(p.v):''}}</div>
      </a>
      ${{p.k?`<a class="comp yes" href="compare_v2.html?q=${{encodeURIComponent(p.m||p.e||p.s)}}">✓ comparable afuera</a>`:'<span class="comp no">sin comparación</span>'}}
      <div class="price">${{fmt(p.p)}}</div>
    </div>`).join('');
  $('more').style.display=shown<f.length?'block':'none';
  $('more').textContent='Ver más ('+Math.min(PAGE,f.length-shown).toLocaleString('es-AR')+' restantes)';
}}

function renderChips(){{
  const counts={{}};
  DATA.forEach(p=>counts[p.d]=(counts[p.d]||0)+1);
  const order=DEPS.slice().sort((a,b)=>counts[b]-counts[a]);
  $('chips').innerHTML=order.map(d=>`<span class="chip${{depSel===d?'':' off'}}" data-d="${{esc(d)}}">${{esc(d)}} (${{counts[d]}})</span>`).join('');
  $('chips').querySelectorAll('.chip').forEach(c=>c.onclick=()=>{{
    const d=c.dataset.d;
    depSel=depSel===d?null:d;
    shown=PAGE; renderChips(); render();
  }});
}}

let deb;
$('q').addEventListener('input',e=>{{clearTimeout(deb);deb=setTimeout(()=>{{query=norm(e.target.value.trim());shown=PAGE;render();}},150)}});
$('more').onclick=()=>{{shown+=PAGE;render()}};
renderChips(); render();
</script>
</body>
</html>"""

out = BASE / 'catalogo_ar.html'
out.write_text(HTML, encoding='utf-8')
print(f'-> {out} {out.stat().st_size/1024:.0f} KB')
