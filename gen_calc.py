"""Genera calc_importacion.html embebiendo markup_dataset.json.
Version multi-pais: AR / CL / BR con motores de impuestos propios."""
import json
import unicodedata
from pathlib import Path

BASE = Path(__file__).parent
data = json.load(open(BASE / "markup_dataset.json", encoding="utf-8"))
modelo = json.load(open(BASE / "modelo_paises.json", encoding="utf-8"))

# Clasificador categoria -> grupo arancelario BR.
# BR II 35%: textil (61/62), calzado (64), bolsas/articulos viaje (42).
# BR II ~18%: deportes cap.95, cascos/chapel cap.65, camping y demas no-textiles.
# AR DI ~20-21% medido real para casi todo el catalogo -> se mantiene plano.
_N18 = ["balon","pelota","raqueta","pala","aro","hula","diana","flecha","dardo",
        "casco","gorra","gorro","gafa","protector","rodillera","espinillera",
        "magnesio","pedal","cadena","plato","pastilla","pinza","maneta",
        "desviador","eslabon","rueda","camara","manguera","llanta",
        "tienda","campana","saco de dormir","sabanas","esterilla","bloque de yoga",
        "colchon","colchoneta","alfombra","alfombrilla","hamaca","paracaidas",
        "cuerda","mosqueton","cordino","cinta","elastico","junco","dinamo",
        "linterna","lampara","luz","bateria","pila","reloj","candado","llave",
        "herramienta","extractor","desengrasante","limpiador","lubricante",
        "pegatina","portabici","soporte","tripode","bomba",
        "casette","mango","fusta","riendas","espuela","jaquima","montura",
        "sillín","sillin","cabezada","cincha","freno","horquilla","manillar",
        "tija","timbre","espejo","basket","ball","diana","diana",
        "potencia","glute","banda elastica","stepper","roller","proteccion",
        "protector dental","tapones","tapones de oidos","antifaz","mascara",
        "funda","cubre","porta","kit de","juego de","accesorio","accesorios",
        "soga","cuerda dinamica","viento","anemometro","brujula","gps","walkie",
        "toalla","manta","almohada","paraguas","pesas","mancuerna","tennis",
        "trainer","badminton","ping pong","squash","hockey","patin"]

def grupo_br(cat):
    t = "".join(c for c in unicodedata.normalize("NFD", cat.lower())
                if unicodedata.category(c) != "Mn")
    for kw in _N18:
        if kw in t:
            return "n"  # II ~18%
    return "t"        # II 35% (default conservador: textil/calzado/bolsas)

slim = [{"m": p["modelo"], "n": p["nombre"], "c": p["cat"],
         "ar": p["ar_usd"], "mp": p["mejor_pais"], "mu": p["mejor_usd"],
         "mk": p["markup_pct"], "pa": p["paises"], "f": p.get("fob_est"),
         "mg": p.get("mg"), "g": grupo_br(p["cat"])}
        for p in data
        if p["paises"].get("CL") or p["paises"].get("BR")]
js = json.dumps(slim, ensure_ascii=False, separators=(",", ":"))
modjs = json.dumps(modelo, ensure_ascii=False, separators=(",", ":"))

HTML = r"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>¿Por qué Decathlon sale caro? — Calculadora de costos de importación AR / CL / BR</title>
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:system-ui,Segoe UI,Arial,sans-serif;background:#0f1420;color:#e8ecf4;padding:18px;max-width:1150px;margin:0 auto}
h1{font-size:1.5rem;margin-bottom:6px}
h2{font-size:1.1rem;margin:26px 0 10px;color:#9db4ff}
.sub{color:#9aa7bf;font-size:.9rem;margin-bottom:18px;line-height:1.5}
.card{background:#1a2135;border:1px solid #2a3350;border-radius:12px;padding:18px;margin-bottom:16px}
.stats{display:flex;gap:14px;flex-wrap:wrap}
.stat{flex:1;min-width:150px;background:#141a2c;border-radius:10px;padding:14px;text-align:center}
.stat b{display:block;font-size:1.7rem;color:#ffd479}
.stat span{font-size:.78rem;color:#9aa7bf}
table{width:100%;border-collapse:collapse;font-size:.85rem}
th,td{padding:7px 8px;border-bottom:1px solid #26304d;text-align:left}
th{color:#9db4ff;font-weight:600}
tr:hover td{background:#1e2740}
.plist{max-height:400px;overflow-y:auto;border:1px solid #26304d;border-radius:8px}
.prow{display:grid;grid-template-columns:1fr 72px 72px 72px 78px 62px 78px;gap:6px;padding:8px 12px;border-bottom:1px solid #1e2740;cursor:pointer;font-size:.82rem;align-items:center}
.prow:hover{background:#1e2740}
.prow.sel{background:#2a3a6e}
.prow.phead{position:sticky;top:0;background:#141a2c;color:#9db4ff;font-weight:600;font-size:.75rem;cursor:pointer;z-index:2;border-bottom:1px solid #3a4568}
.prow.phead:hover{background:#1e2740}
.prow.phead .pc:hover{color:#fff}
.prow .nm{overflow:hidden}
.prow .nm small{color:#8b96ad;font-size:.72rem}
.prow .pc{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
select,input[type=number]{background:#0f1420;color:#e8ecf4;border:1px solid #3a4568;border-radius:8px;padding:8px;font-size:.9rem;width:100%}
label{font-size:.78rem;color:#9aa7bf;display:block;margin:10px 0 4px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px}
.pais-tabs{display:flex;gap:8px;margin-bottom:14px}
.ptab{flex:1;padding:10px;border-radius:10px;border:1px solid #3a4568;background:#141a2c;cursor:pointer;text-align:center;font-weight:600}
.ptab.on{background:#2a3a6e;border-color:#5b8def;color:#fff}
.ptab small{display:block;font-weight:400;font-size:.7rem;color:#9aa7bf;margin-top:2px}
.bar{display:flex;height:34px;border-radius:8px;overflow:hidden;font-size:.72rem;color:#fff;margin:14px 0}
.seg{display:flex;align-items:center;justify-content:center;min-width:2px;white-space:nowrap;overflow:hidden}
.legend{display:flex;flex-wrap:wrap;gap:8px;font-size:.75rem;margin-top:8px}
.chip{display:inline-flex;align-items:center;gap:5px;padding:3px 8px;border-radius:20px;background:#1a2135;border:1px solid #2a3350}
.dot{width:10px;height:10px;border-radius:3px;display:inline-block}
.verdict{font-size:1.05rem;line-height:1.6;padding:14px;border-radius:10px;margin-top:12px}
.ok{background:#12331f;border:1px solid #2a7a4b;color:#b8f5cd}
.warn{background:#33230f;border:1px solid #8a6a2a;color:#ffe1a8}
.bad{background:#33141a;border:1px solid #8a2a3a;color:#ffc4cd}
.note{font-size:.78rem;color:#8b96ad;margin-top:8px;line-height:1.5}
.num{text-align:right;font-variant-numeric:tabular-nums}
footer{color:#8b96ad;font-size:.75rem;margin-top:24px;line-height:1.6}
</style>
</head>
<body>
<h1>¿Por qué Decathlon sale caro? — comparador de carga fiscal por país</h1>
<div class="sub">
Calculadora con <b>datos reales</b>: 382 productos que matchean entre Argentina y precios publicados en
España, Francia, Alemania, Chile, Bélgica, Austria, Eslovaquia, Suiza y Brasil.
Los precios son <b>retail de cada país</b>, no FOB de fábrica — eso importa para leer los resultados.
Elegí el país destino y simulá cuánto costaría importar el mismo producto ahí vs lo que paga el consumidor.
</div>

<div class="stats">
<div class="stat"><b id="sMed">—</b><span>mediana sobreprecio AR vs exterior más barato</span></div>
<div class="stat"><b id="sN">—</b><span>productos con match</span></div>
<div class="stat"><b id="sBR">—</b><span>sobreprecio AR vs Brasil (mediana)</span></div>
<div class="stat"><b id="sCL">—</b><span>sobreprecio AR vs Chile (mediana)</span></div>
</div>

<h2>1 · Elegí un producto real del dataset</h2>
<div class="card">
<input type="text" id="psearch" placeholder="🔍 Buscar por producto, categoría o modelo…" style="margin-bottom:4px">
<div id="plist"></div>
<div class="note" id="pall" style="cursor:pointer;color:#9db4ff"></div>
<div class="note" id="prodInfo"></div>
</div>

<h2>2 · Simulá la importación — elegí el país</h2>
<div class="card">
<div class="pais-tabs">
<div class="ptab on" data-p="AR">🇦🇷 Argentina<small>arancel + IVA + percepciones + IIBB</small></div>
<div class="ptab" data-p="CL">🇨🇱 Chile<small>arancel 6% + IVA 19%</small></div>
<div class="ptab" data-p="BR">🇧🇷 Brasil<small>II + IPI + PIS/COFINS + ICMS + AFRMM</small></div>
</div>

<div class="grid">
<div><label>Valor base (USD) — proxy de costo, NO es FOB real</label><input type="number" id="fob" step="0.01" min="0"></div>
<div><label>Flete + seguro internacional (%)</label><input type="number" id="flete" step="0.5" value="10"></div>
<div data-g="AR"><label>Derecho de importación textil (%) — 20% desde 31/03/2025 (antes 35%)</label><input type="number" id="die" step="0.5" value="20"></div>
<div data-g="AR"><label>Tasa estadística (%)</label><input type="number" id="te" step="0.5" value="3"></div>
<div data-g="CL"><label>Arancel aduanero (%) — general 6% sobre CIF</label><input type="number" id="arc" step="0.5" value="6"></div>
<div data-g="BR"><label>Impuesto de Importación II (%) — confecção/textil 35%</label><input type="number" id="ii" step="0.5" value="35"></div>
<div data-g="BR"><label>IPI (%) — vestuário TIPI = 0%; otros rubros varían</label><input type="number" id="ipi" step="0.5" value="0"></div>
<div data-g="AR CL"><label>IVA (%)</label><input type="number" id="iva" step="0.5" value="21"></div>
<div data-g="AR"><label>IVA adicional / percepción consumo (%)</label><input type="number" id="ivadic" step="0.5" value="20"></div>
<div data-g="BR"><label>PIS-Importação (%)</label><input type="number" id="pis" step="0.1" value="2.1"></div>
<div data-g="BR"><label>COFINS-Importação (%)</label><input type="number" id="cofins" step="0.1" value="9.65"></div>
<div data-g="AR"><label>Percepción Ganancias (%)</label><input type="number" id="gan" step="0.5" value="6"></div>
<div data-g="BR"><label>ICMS estadual (%) — varía por estado (SP 18%)</label><input type="number" id="icms" step="0.5" value="18"></div>
<div data-g="AR"><label>IIBB provincial (%)</label><input type="number" id="iibb" step="0.5" value="3"></div>
<div data-g="BR"><label>AFRMM — adicional flete larga distancia (% s/ flete, era 8% cabotaje)</label><input type="number" id="afrmm" step="0.5" value="8"></div>
<div><label>Gastos fijos por operación (USD)</label><input type="number" id="gastos" step="10" value="700"></div>
<div><label>Unidades por operación</label><input type="number" id="unid" step="100" value="1000"></div>
<div><label>Margen comercial local sobre costo aduana (%)</label><input type="number" id="margen" step="1" value="50"></div>
<div data-g="AR BR"><label>Perfil del importador</label><select id="perfil"><option value="cons">Consumidor final (paga todo)</option><option value="ins" selected>Importador inscripto (recupera créditos)</option></select></div>
<div data-g="ARINS"><label>TNA financiamiento (%) — costo de oportunidad del crédito</label><input type="number" id="tna" step="1" value="45"></div>
<div data-g="ARINS"><label>Días p/ recuperar IVA + IVA adicional</label><input type="number" id="d_iva" step="10" value="90"></div>
<div data-g="ARINS"><label>Días p/ recuperar Ganancias</label><input type="number" id="d_gan" step="10" value="270"></div>
<div data-g="ARINS"><label>Días p/ recuperar IIBB</label><input type="number" id="d_iibb" step="10" value="75"></div>
<div data-g="ARINS"><label>% de crédito recuperado efectivo (haircut)</label><input type="number" id="recup" step="5" value="90"></div>
<div data-g="BRINS"><label>TNA financiamiento BR (%)</label><input type="number" id="tna_b" step="1" value="45"></div>
<div data-g="BRINS"><label>Días p/ recuperar créditos (PIS/COFINS/ICMS/IPI)</label><input type="number" id="d_b" step="10" value="90"></div>
<div data-g="BRINS"><label>% de crédito recuperado efectivo BR</label><input type="number" id="recup_b" step="5" value="90"></div>
</div>
<div class="note" id="paisNote"></div>
</div>

<h2>3 · Resultado</h2>
<div class="card">
<div id="bars"></div>
<div class="legend" id="legend"></div>
<table id="detalle" style="margin-top:14px"></table>
<div class="verdict" id="verdict"></div>
<div class="note" id="verdictNote"></div>
</div>

<h2>4 · Lectura global por país</h2>
<div class="card">
<div class="note" style="margin-bottom:10px">
Para cada país se calculó el <b>costo de aduana estimado</b> con los defaults de arriba usando como base el
precio retail de <b>ese mismo país</b> (techo conservador del FOB). Si el precio retail real queda muy por
debajo del costo de aduana estimado, o muy por encima, hay algo más que impuestos.
</div>
<table id="global"></table>
<div class="note" id="conclusion"></div>
</div>

<h2>5 · Modelo estadístico + ejemplos reales (AR / Chile / Brasil)</h2>
<div class="card">
<div class="note" style="margin-bottom:10px">
<b>El modelo:</b> precio retail = FOB × multiplicador de impuestos × (1+margen local).
Si dividimos cada precio retail por el multiplicador fiscal estimado de su país,
obtenemos <b>FOB×(1+margen)</b> — el "precio fiscalmente ajustado". Si los márgenes
fueran iguales entre países, los ajustados coincidirían. La mediana del ratio
<b>AR ajustado / país ajustado</b> estima cuánto más caro es el costo+margen implícito
en Argentina vs ese país (1.0 = igual).
</div>
<table id="modeloStats"></table>
<table id="regTable" style="margin-top:14px"></table>
<div class="note" id="modeloConc" style="margin-top:10px"></div>
</div>

<div class="card">
<label id="ejLabel">Productos reales presentes en los TRES países</label>
<div style="max-height:420px;overflow-y:auto;margin-top:8px">
<table id="ejemplos"></table>
</div>
<div class="note">Columna "ajustado" = retail USD ÷ multiplicador fiscal del país = FOB×(1+margen) estimado.
Cuanto más parecidos sean los 3 ajustados de una fila, más explica el modelo; cuanto más difieran, más margen/precio local pesa.</div>
</div>

<footer>
Datos: precios públicos Decathlon AR/ES/FR/DE/BE/AT/SK/CH/CL/BR + tasas_pi.json.
Fuentes fiscales: Argentina — Decreto 236/2025 (textil 20%), tasa estadística 3%, IVA 21%, IVA adicional ~20%,
Ganancias ~6%, IIBB ~2.5–3%. Chile — Aduanas/SII: arancel 6% CIF + IVA 19% (compras &gt;US$500; menores solo IVA).
Brasil — TEC/Res. Gecex 272/2021: II 35% confecção sobre valor aduaneiro, PIS 2.1% + COFINS 9.65% idem,
IPI según TIPI (0% vestuário), ICMS 17–20% por estado sobre todo lo anterior, AFRMM 8% sobre flete marítimo.
Es una <b>estimación educativa</b>, no cotización aduanera — la NCM exacta, el estado destino y la condición
fiscal del importador cambian los números.
</footer>

<script>
const DATA = __DATA__;
const $ = id => document.getElementById(id);
const fmt = n => "$" + n.toLocaleString("es-AR", {maximumFractionDigits: 2});
const fmt0 = n => "$" + Math.round(n).toLocaleString("es-AR");
const PAIS = {AR:"Argentina",CL:"Chile",BR:"Brasil"};
const PAIS_KEY = {Argentina:"AR",Chile:"CL",Brasil:"BR"};
const BANDERA = {AR:"🇦🇷",BR:"🇧🇷",CL:"🇨🇱",ES:"🇪🇸",FR:"🇫🇷",DE:"🇩🇪",BE:"🇧🇪",
  AT:"🇦🇹",SK:"🇸🇰",CH:"🇨🇭",IT:"🇮🇹",PT:"🇵🇹",UK:"🇬🇧",IE:"🇮🇪",HU:"🇭🇺"};

// defaults por pais
const DEF = {
 AR:{flete:10,die:20,te:2.5,iva:21,ivadic:20,gan:6,iibb:3,arc:6,ii:35,ipi:0,pis:2.1,cofins:9.65,icms:18,afrmm:25,gastos:700,unid:1000,margen:161},
 CL:{flete:10,arc:6,iva:19,gastos:300,unid:1000,margen:49},
 BR:{flete:10,ii:35,ipi:0,pis:2.1,cofins:9.65,icms:18,afrmm:25,gastos:900,unid:1000,margen:37}
};
let pais = "AR";

// ---- stats ----
(function(){
  const mk = DATA.map(d => d.mk).sort((a,b)=>a-b);
  $("sMed").textContent = "+" + mk[Math.floor(mk.length/2)].toFixed(0) + "%";
  $("sN").textContent = DATA.length;
  const br = DATA.map(d=>(d.pa.BR?(d.ar/d.pa.BR-1)*100:null)).filter(x=>x!==null).sort((a,b)=>a-b);
  const cl = DATA.map(d=>(d.pa.CL?(d.ar/d.pa.CL-1)*100:null)).filter(x=>x!==null).sort((a,b)=>a-b);
  $("sBR").textContent = br.length ? "+"+br[Math.floor(br.length/2)].toFixed(0)+"% (n="+br.length+")" : "sin datos";
  $("sCL").textContent = cl.length ? "+"+cl[Math.floor(cl.length/2)].toFixed(0)+"% (n="+cl.length+")" : "sin datos";
})();

// ---- selector: tabla buscable ----
let curIdx = Math.max(0, DATA.findIndex(d => d.mk > 100));
const sel = { get selectedIndex(){ return curIdx; } };
const plist = $("plist");
// header ordenable
const phead = document.createElement("div");
phead.className = "prow phead";
phead.innerHTML = "<span>Producto</span>"+
  '<span class="pc" data-k="ar">🇦🇷 AR ⇅</span>'+
  '<span class="pc" data-k="cl">🇨🇱 CL ⇅</span>'+
  '<span class="pc" data-k="br">🇧🇷 BR ⇅</span>'+
  '<span class="pc" data-k="ext">Más barato ⇅</span>'+
  '<span class="pc" data-k="mk">Markup ⇅</span>'+
  '<span class="pc" data-k="mg">Margen AR ⇅</span>';
plist.appendChild(phead);
const prowEls = [];
DATA.forEach((d,i)=>{
  const tr = document.createElement("div");
  tr.className = "prow" + (i===curIdx ? " sel" : "");
  tr.innerHTML =
    "<span class='nm'><b>"+d.n.slice(0,60)+"</b><br><small>"+d.c+" · "+d.m+"</small></span>"+
    "<span class='pc'><b>"+(BANDERA.AR||"AR")+" "+fmt0(d.ar)+"</b></span>"+
    "<span class='pc'>"+(d.pa.CL?"🇨🇱 "+fmt0(d.pa.CL):"—")+"</span>"+
    "<span class='pc'>"+(d.pa.BR?"🇧🇷 "+fmt0(d.pa.BR):"—")+"</span>"+
    "<span class='pc'>"+(BANDERA[d.mp]||d.mp)+" "+fmt0(d.mu)+"</span>"+
    "<span class='pc' style='color:"+(d.mk>100?"#ffc4cd":d.mk>50?"#ffe1a8":"#b8f5cd")+"'>+"+d.mk.toFixed(0)+"%</span>"+
    "<span class='pc' style='color:#9db4ff'>"+(d.mg&&d.mg.AR!=null?"+"+(d.mg.AR*100).toFixed(0)+"%":"—")+"</span>";
  tr.onclick = ()=>{
    curIdx = i;
    prowEls.forEach(x=>x.classList.remove("sel"));
    tr.classList.add("sel");
    setProd();
  };
  plist.appendChild(tr);
  prowEls.push(tr);
});
let allShown = false;
const TOPN = 40;
const topIdx = DATA.map((d,i)=>i).sort((a,b)=>DATA[b].mk-DATA[a].mk).slice(0,TOPN);
const topSet = new Set(topIdx);
let sortKey = "mk", sortDir = -1;
const SORTV = {
  ar: d=>d.ar, cl: d=>d.pa.CL||null, br: d=>d.pa.BR||null,
  ext: d=>d.mu, mk: d=>d.mk,
  mg: d=> (d.mg&&d.mg.AR!=null ? d.mg.AR : null)
};
function reordenar(){
  DATA.map((d,i)=>i).sort((a,b)=>{
    const va=SORTV[sortKey](DATA[a]), vb=SORTV[sortKey](DATA[b]);
    if(va==null&&vb==null) return 0;
    if(va==null) return 1; if(vb==null) return -1;
    return (va-vb)*sortDir;
  }).forEach(i=> plist.appendChild(prowEls[i]));
  applyVis();
}
function applyVis(){
  const q = $("psearch").value.toLowerCase();
  const searching = q !== "";
  prowEls.forEach((tr,i)=>{
    const match = !searching || (DATA[i].n+" "+DATA[i].c+" "+DATA[i].m).toLowerCase().includes(q);
    tr.style.display = match && (searching || allShown || topSet.has(i)) ? "" : "none";
  });
  $("pall").textContent = searching ? "" :
    (allShown ? "▲ Mostrar solo los "+TOPN+" de mayor sobreprecio" :
      "▼ Ver los "+DATA.length+" productos (por ahora: top "+TOPN+" por sobreprecio)");
}
$("psearch").addEventListener("input", applyVis);
$("pall").onclick = ()=>{ allShown = !allShown; applyVis(); };
phead.querySelectorAll(".pc").forEach(h=>{
  h.onclick = ()=>{
    const k = h.dataset.k;
    if(sortKey===k) sortDir*=-1;
    else { sortKey=k; sortDir = (k==="ar"||k==="ext"||k==="cl"||k==="br") ? 1 : -1; }
    phead.querySelectorAll(".pc").forEach(x=>x.textContent=x.textContent.replace(/ [⇅↑↓]$/,"")+" ⇅");
    h.textContent = h.textContent.replace(/ [⇅↑↓]$/,"") + (sortDir<0?" ↓":" ↑");
    reordenar();
  };
});
reordenar();

function paisesTxt(d){
  return Object.keys(d.pa).sort((a,b)=>d.pa[a]-d.pa[b])
    .map(p=>p+" "+fmt0(d.pa[p])).join(" · ");
}
function setInfo(){
  const d = DATA[sel.selectedIndex];
  // precios publicos por pais, ordenados de menor a mayor
  const todos = Object.assign({}, d.pa);
  if(d.ar) todos.AR = d.ar;
  const line = Object.keys(todos).sort((a,b)=>todos[a]-todos[b])
    .map(p=>{const t=(BANDERA[p]||p)+" "+fmt(todos[p]);return p===pais?"<b>"+t+"</b>":t;}).join(" &nbsp;·&nbsp; ");
  $("prodInfo").innerHTML = "<b>"+d.c+"</b> · modelo "+d.m+
    "<br><span style='font-size:.85rem'>Precios públicos relevados: "+line+"</span>"+
    "<br>AR real: <b>"+fmt(d.ar)+"</b> USD &nbsp;|&nbsp; más barato afuera: <b>"+d.mp+" "+fmt(d.mu)+"</b> &nbsp;|&nbsp; markup: <b>"+(d.mk>=0?"+":"")+d.mk.toFixed(0)+"%</b>"+
    "<br><span style='font-size:.75rem'>"+paisesTxt(d)+(d.g?" · grupo BR: "+(d.g==="n"?"II 18% (deportes/accesorios)":"II 35% (textil/calzado/bolsas)"):"")+"</span>";
}

// ---- tabs ----
document.querySelectorAll(".ptab").forEach(t=>{
  t.onclick = ()=>{
    document.querySelectorAll(".ptab").forEach(x=>x.classList.remove("on"));
    t.classList.add("on");
    pais = t.dataset.p;
    aplicarDefaults();
  };
});

function aplicarDefaults(){
  const d = DEF[pais];
  for(const k in d){
    const el = $(k);
    if(el) el.value = d[k];
  }
  mostrarCampos();
}

function esInscripto(){
  return (pais==="AR" || pais==="BR") && $("perfil") && $("perfil").value==="ins";
}

function mostrarCampos(){
  const ins = esInscripto();
  document.querySelectorAll("[data-g]").forEach(el=>{
    const g = el.dataset.g.split(" ");
    el.style.display = (g.includes(pais) || (g.includes(pais+"INS") && ins)) ? "" : "none";
  });
  const notas = {
    AR:"Argentina: DI+TE sobre CIF dan base unica; IVA, IVA adicional, Ganancias e IIBB se aplican EN PARALELO sobre esa base (verificado). Arancel 20% textil/calzado (Dec. 236/2025; cap. 95 tiene tabla propia). IVA adicional/Ganancias/IIBB son percepciones — un importador inscripto las recupera como credito fiscal (costo financiero, no costo real); IIBB varia por padron, puede ser 0%.",
    CL:"Chile: arancel 6% sobre CIF + IVA 19% sobre CIF+arancel. Compras de particulares menores a US$500 tributan solo 19% IVA sin arancel. Despachante obligatorio sobre ~US$1000.",
    BR:"Brasil: sistema acumulativo. II según NCM del producto — el campo se ajusta solo por categoría: 35% textil/calzado/bolsas (cap. 61/62/64/42), ~18% deportes/cascos/accesorios (cap. 95/65/etc). PIS 2.1% + COFINS 9.65% idem, IPI según TIPI (0% vestuário; 6.5% artículos de cuero/plástico cap.42), ICMS 17-20% por estado, AFRMM 25% sobre flete de larga distancia. Tasa Siscomex ~US$40 incluida en gastos."
  };
  $("paisNote").textContent = notas[pais] + (ins ?
    (pais==="BR"
      ? " MODO INSCRIPTO: PIS/COFINS/ICMS/IPI son crédito fiscal recuperable — solo cuentan el costo financiero por demora y la parte no recuperada. II y AFRMM son costo real."
      : " MODO INSCRIPTO: IVA/percepciones se toman como crédito fiscal — solo cuentan el costo financiero por demora (monto × TNA × días/365) y la parte no recuperada.") : "");
  setProd();
}

// ---- calculadora ----
function calc(){
  const fob=+$("fob").value||0, fle=(+$("flete").value||0)/100,
        gastos=+$("gastos").value||0, unid=Math.max(1,+$("unid").value||1),
        margen=(+$("margen").value||0)/100;
  const cif = fob*(1+fle);
  const fleteUsd = cif-fob;
  let partes, total;

  if(pais==="AR"){
    const die=(+$("die").value||0)/100, te=(+$("te").value||0)/100,
          iva=(+$("iva").value||0)/100, ivad=(+$("ivadic").value||0)/100,
          gan=(+$("gan").value||0)/100, iibb=(+$("iibb").value||0)/100;
    const trib=cif*(die+te), b1=cif+trib;
    const iv=b1*iva, ivd=b1*ivad, ga=b1*gan, ib=b1*iibb;
    const recTot = iv+ivd+ga+ib;
    if(esInscripto()){
      const tna=(+$("tna").value||45)/100/365,
            ddIva=+$("d_iva").value||90, ddGan=+$("d_gan").value||270,
            ddIibb=+$("d_iibb").value||75, rec=(+$("recup").value||90)/100;
      const fin = tna*((iv+ivd)*ddIva + ga*ddGan + ib*ddIibb);
      const noRec = recTot*(1-rec);
      partes=[["FOB/base",fob,"#5b8def"],["Flete+seg.",fleteUsd,"#38b6a0"],
        ["Der. importación",cif*die,"#e0a13c"],["Tasa estadística",cif*te,"#c97b4a"],
        ["Costo financ. créditos",fin,"#e07b39"],["Crédito no recuperado",noRec,"#b03060"]];
      total=b1+fin+noRec;
      window._arMemo = recTot; // memo: credito fiscal total (no es costo)
    } else {
      partes=[["FOB/base",fob,"#5b8def"],["Flete+seg.",fleteUsd,"#38b6a0"],
        ["Der. importación",cif*die,"#e0a13c"],["Tasa estadística",cif*te,"#c97b4a"],
        ["IVA",iv,"#8a5cf6"],["IVA adicional",ivd,"#d0609a"],["Ganancias",ga,"#6aa84f"],
        ["IIBB",ib,"#7a8ba8"]];
      total=b1+recTot;
      window._arMemo = null;
    }
  } else if(pais==="CL"){
    const arc=(+$("arc").value||0)/100, iva=(+$("iva").value||0)/100;
    const ar=cif*arc, b1=cif+ar, iv=b1*iva;
    partes=[["FOB/base",fob,"#5b8def"],["Flete+seg.",fleteUsd,"#38b6a0"],
      ["Arancel 6%",ar,"#e0a13c"],["IVA 19%",iv,"#8a5cf6"]];
    total=b1+iv;
  } else { // BR
    const ii=(+$("ii").value||0)/100, ipi=(+$("ipi").value||0)/100,
          pis=(+$("pis").value||0)/100, cof=(+$("cofins").value||0)/100,
          icms=(+$("icms").value||0)/100, afr=(+$("afrmm").value||0)/100;
    const iiA=cif*ii, ipiA=(cif+iiA)*ipi, pisA=cif*pis, cofA=cif*cof;
    const afrA=fleteUsd*afr;
    const baseIcms=cif+iiA+ipiA+pisA+cofA+afrA;
    const icmsA=baseIcms*icms/(1-icms); // ICMS "por dentro": se incluye en la base
    if(esInscripto()){
      const tna=(+$("tna_b").value||45)/100/365,
            dd=(+$("d_b").value||90), rec=(+$("recup_b").value||90)/100;
      const creditos=pisA+cofA+ipiA+icmsA;
      const fin=tna*creditos*dd, noRec=creditos*(1-rec);
      partes=[["FOB/base",fob,"#5b8def"],["Flete+seg.",fleteUsd,"#38b6a0"],
        ["II importación",iiA,"#e0a13c"],["AFRMM",afrA,"#7a8ba8"],
        ["Costo financ. créditos",fin,"#e07b39"],["Crédito no recuperado",noRec,"#b03060"]];
      total=cif+iiA+afrA+fin+noRec;
      window._arMemo=creditos;
    } else {
      partes=[["FOB/base",fob,"#5b8def"],["Flete+seg.",fleteUsd,"#38b6a0"],
        ["II importación",iiA,"#e0a13c"],["IPI",ipiA,"#c97b4a"],
        ["PIS",pisA,"#38b6a0"],["COFINS",cofA,"#5b8def"],["AFRMM",afrA,"#7a8ba8"],
        ["ICMS",icmsA,"#d0609a"]];
      total=baseIcms+icmsA;
      window._arMemo=null;
    }
  }
  const gf=gastos/unid;
  partes.push(["Gastos fijos/unit",gf,"#555f7d"]);
  const costoUnit=total+gf;
  // margen residual: se resuelve para que precio estimado == retail real del pais
  const _d=DATA[sel.selectedIndex];
  const retailNow=_d?(pais==="AR"?(_d.ar||0):((_d.pa&&_d.pa[pais])||0)):0;
  let margenEff=margen;
  if(retailNow>0){
    margenEff=retailNow/costoUnit-1;
    $("margen").value=(margenEff*100).toFixed(1);
    $("margen").readOnly=true;
  } else {
    $("margen").readOnly=false;
  }
  const precioEst=costoUnit*(1+margenEff);
  partes.push(["Margen local",costoUnit*margenEff,"#ffd479"]);

  const suma=partes.reduce((s,p)=>s+p[1],0)||1;
  let htmlB='<div class="bar">',htmlL='<div class="legend">';
  partes.forEach(p=>{
    const w=Math.max(0.5,p[1]/suma*100);
    if(p[1]>0.005) htmlB+='<div class="seg" style="width:'+w+'%;background:'+p[2]+'" title="'+p[0]+': '+fmt(p[1])+'">'+(w>6?p[0]:"")+'</div>';
    htmlL+='<span class="chip"><span class="dot" style="background:'+p[2]+'"></span>'+p[0]+" "+fmt(p[1])+"</span>";
  });
  $("bars").innerHTML=htmlB+'</div>';
  $("legend").innerHTML=htmlL;

  const filas=[["Valor base (FOB proxy)",fob],["Flete + seguro",fleteUsd]];
  if(pais==="AR"){
    const die=(+$("die").value||0)/100,te=(+$("te").value||0)/100,iva=(+$("iva").value||0)/100,
          ivad=(+$("ivadic").value||0)/100,gan=(+$("gan").value||0)/100,iibb=(+$("iibb").value||0)/100;
    const trib=cif*(die+te),b1=cif+trib,iv=b1*iva,ivd=b1*ivad,ga=b1*gan,ib=b1*iibb;
    if(esInscripto()){
      const tna=(+$("tna").value||45)/100/365,
            ddIva=+$("d_iva").value||90, ddGan=+$("d_gan").value||270,
            ddIibb=+$("d_iibb").value||75, rec=(+$("recup").value||90)/100;
      const fin=tna*((iv+ivd)*ddIva+ga*ddGan+ib*ddIibb), noRec=(iv+ivd+ga+ib)*(1-rec);
      filas.push(["Derecho de importación",cif*die],["Tasa estadística",cif*te],
        ["(memo) IVA+percepciones = crédito fiscal",iv+ivd+ga+ib],
        ["Costo financiero del crédito",fin],["Crédito no recuperado ("+((1-rec)*100).toFixed(0)+"%)",noRec]);
    } else {
      filas.push(["Derecho de importación",cif*die],["Tasa estadística",cif*te],["IVA",iv],
        ["IVA adicional",ivd],["Percepción Ganancias",ga],["IIBB",ib]);
    }
  } else if(pais==="CL"){
    const arc=(+$("arc").value||0)/100,iva=(+$("iva").value||0)/100,ar=cif*arc,b1=cif+ar;
    filas.push(["Arancel aduanero",ar],["IVA 19%",b1*iva]);
  } else {
    const ii=(+$("ii").value||0)/100,ipi=(+$("ipi").value||0)/100,pis=(+$("pis").value||0)/100,
          cof=(+$("cofins").value||0)/100,icms=(+$("icms").value||0)/100,afr=(+$("afrmm").value||0)/100;
    const iiA=cif*ii,ipiA=(cif+iiA)*ipi,pisA=cif*pis,cofA=cif*cof,afrA=fleteUsd*afr;
    const bic=cif+iiA+ipiA+pisA+cofA+afrA,icmsA=bic*icms/(1-icms);
    if(esInscripto()){
      const tna=(+$("tna_b").value||45)/100/365,
            dd=(+$("d_b").value||90), rec=(+$("recup_b").value||90)/100;
      const creditos=pisA+cofA+ipiA+icmsA;
      const fin=tna*creditos*dd, noRec=creditos*(1-rec);
      filas.push(["Impuesto de Importación",iiA],["AFRMM",afrA],
        ["(memo) PIS+COFINS+ICMS+IPI = crédito fiscal",creditos],
        ["Costo financiero del crédito",fin],
        ["Crédito no recuperado ("+((1-rec)*100).toFixed(0)+"%)",noRec]);
    } else {
      filas.push(["Impuesto de Importación",iiA],["IPI",ipiA],["PIS-Importação",pisA],
        ["COFINS-Importação",cofA],["AFRMM",afrA],["ICMS",icmsA]);
    }
  }
  filas.push(["<b>Costo en aduana</b>",total],["Gastos fijos prorrateados",gf],
    ["Margen local "+(margenEff*100).toFixed(1)+"%",costoUnit*margenEff],
    ["<b>Precio de venta estimado</b>",precioEst]);
  $("detalle").innerHTML="<tr><th>Componente (USD/unidad)</th><th class='num'>USD</th><th class='num'>%</th></tr>"+
    filas.map(r=>"<tr><td>"+r[0]+"</td><td class='num'>"+fmt(r[1])+"</td><td class='num'>"+
    (suma?r[1]/suma*100:0).toFixed(1)+"%</td></tr>").join("");

  // comparacion con precio retail real de ESE pais
  const d=DATA[sel.selectedIndex];
  const retail=pais==="AR"?(d.ar||0):((d.pa&&d.pa[pais])||0);
  const margenImp=retail>0?(retail/costoUnit-1)*100:null;
  const explica=costoUnit>0?Math.min(100,costoUnit/retail*100):0;

  let cls,txt;
  if(margenImp===null){cls="warn";txt="Cargá un valor base para comparar.";}
  else if(margenImp<0){cls="ok";
    txt="El precio retail de "+PAIS[pais]+" ("+fmt(retail)+") queda <b>por debajo</b> del costo de aduana estimado ("+fmt(costoUnit)+"). Con estos supuestos el consumidor pagaría menos que el costo de importación: o el FOB real es mucho menor que el proxy, o hay producción local / régimen especial.";}
  else if(margenImp<60){cls="ok";
    txt="En "+PAIS[pais]+", el precio retail ("+fmt(retail)+") implica un margen de solo <b>"+margenImp.toFixed(0)+"%</b> sobre el costo de aduana estimado. Los tributos + margen local explican casi todo el precio.";}
  else if(margenImp<150){cls="warn";
    txt="El precio en "+PAIS[pais]+" ("+fmt(retail)+") implica un margen de <b>"+margenImp.toFixed(0)+"%</b> sobre el costo de aduana estimado ("+fmt(costoUnit)+"). Los tributos pesan, pero queda margen comercial relevante.";}
  else{cls="bad";
    txt="El precio en "+PAIS[pais]+" ("+fmt(retail)+") implica un margen de <b>"+margenImp.toFixed(0)+"%</b> sobre el costo de aduana estimado. Los tributos NO explican el precio: la diferencia es mayormente margen/precios.";}
  $("verdict").className="verdict "+cls;
  $("verdict").innerHTML=txt;
  $("verdictNote").textContent="El costo de aduana estimado representa ~"+explica.toFixed(0)+
    "% del precio retail de "+PAIS[pais]+" para este producto. Recordá: la base es retail extranjero (techo del FOB), así que el costo real es menor.";
}
["fob","flete","die","te","iva","ivadic","gan","iibb","arc","ii","ipi","pis","cofins","icms","afrmm","gastos","unid","margen","tna","d_iva","d_gan","d_iibb","recup","tna_b","d_b","recup_b"].forEach(id=>{
  $(id).addEventListener("input",calc);
});
$("perfil").addEventListener("change",mostrarCampos);

function setProd(){
  const d=DATA[sel.selectedIndex];
  $("fob").value=(d.f||d.mu).toFixed(2);
  $("fob").readOnly=!!d.f; // FOB global fijo e identico para todos los paises
  // alicuota II segun grupo arancelario del producto (BR)
  if(d.g!==undefined) $("ii").value = d.g==="n" ? 18 : 35;
  // margen por producto: el implicito del pais seleccionado (calza con retail real)
  if(d.mg && d.mg[pais]!==undefined){
    let m = d.mg[pais];
    // AR inscripto: el costo base no lleva el IVA trasladado -> margen mayor
    if(pais==="AR" && esInscripto()) m = m*1.21 + 0.21;
    $("margen").value=(m*100).toFixed(1);
  }
  setInfo();calc();
}
// ---- tabla global por pais ----
(function(){
  const rows=[];
  ["AR","CL","BR"].forEach(p=>{
    const d=DEF[p], stats={neg:0,bajo:0,alto:0,n:0,sum:0};
    DATA.forEach(prod=>{
      const retail=prod.pa[p]; if(!retail) return;
      const fob=retail, fle=d.flete/100, cif=fob*(1+fle), fu=cif-fob;
      let costo=0;
      if(p==="AR"){
        const trib=cif*(d.die+d.te)/100, b1=cif+trib;
        const iv=b1*d.iva/100, ivd=b1*d.ivadic/100, ga=b1*d.gan/100, ib=b1*d.iibb/100;
        costo=b1+iv+ivd+ga+ib+d.gastos/d.unid;
      } else if(p==="CL"){
        const ar=cif*d.arc/100, b1=cif+ar, iv=b1*d.iva/100;
        costo=b1+iv+d.gastos/d.unid;
      } else {
        const iiA=cif*d.ii/100, ipiA=(cif+iiA)*d.ipi/100, pisA=cif*d.pis/100, cofA=cif*d.cofins/100, afrA=fu*d.afrmm/100;
        const bic=cif+iiA+ipiA+pisA+cofA+afrA, icmsA=bic*d.icms/100/(1-d.icms/100);
        costo=bic+icmsA+d.gastos/d.unid;
      }
      const mi=retail/costo-1;
      stats.n++; stats.sum+=mi;
      if(mi<0)stats.neg++; else if(mi<0.6)stats.bajo++; else if(mi>1.5)stats.alto++;
    });
    rows.push({p,n:stats.n,med:null,mi:stats.sum/Math.max(1,stats.n),neg:stats.neg/n*100,bajo:stats.bajo/n*100,alto:stats.alto/n*100,mixt:stats});
  });
  // mediana real por AR vs cada pais
  function medMark(p){
    const v=DATA.map(d=>d.pa[p]?(d.ar/d.pa[p]-1)*100:null).filter(x=>x!==null).sort((a,b)=>a-b);
    return v.length?v[Math.floor(v.length/2)]:null;
  }
  $("global").innerHTML=
    "<tr><th>País</th><th class='num'>n</th><th class='num'>sobreprecio AR mediana</th><th class='num'>costo aduana &lt; retail</th><th class='num'>margen implícito bajo (&lt;60%)</th><th class='num'>margen implícito alto (&gt;150%)</th><th>Lectura</th></tr>"+
    rows.map(r=>{
      const mm=medMark(r.p);
      let lec;
      if(r.p==="AR") lec="Referencia: el precio AR comparado contra su propio costo de aduana estimado";
      else lec="Si el costo de aduana estimado de "+PAIS[r.p]+" es menor que su retail, el margen local de "+PAIS[r.p]+" también es alto — o el FOB real es menor";
      return "<tr><td><b>"+PAIS[r.p]+"</b></td><td class='num'>"+r.n+"</td><td class='num'>"+(mm===null?"—":"+"+mm.toFixed(0)+"%")+
        "</td><td class='num'>"+r.neg.toFixed(0)+"%</td><td class='num'>"+r.bajo.toFixed(0)+"%</td><td class='num'>"+r.alto.toFixed(0)+"%</td><td style='font-size:.78rem'>"+lec+"</td></tr>";
    }).join("");

  const ar=rows[0];
  $("conclusion").innerHTML=
    "<b>Lo que dicen los números:</b> "+
    "Compará la fila Argentina con Chile y Brasil. Si el costo de aduana estimado de Chile/Brasil queda " +
    "muy por debajo de su precio retail (pocas filas con 'costo &lt; retail' y muchos con margen implícito alto), " +
    "significa que <b>esos países también tienen margen comercial alto</b> — los impuestos no son el único factor en ningún lado. "+
    "La comparacion clave es <b>carga fiscal total</b> (corregida tras verificacion): Argentina ~1.8x el FOB en tributos totales (pero solo ~1.23x NO recuperables para un importador inscripto), Brasil ~1.9x (II+AFRMM no recuperables ~1.4x), Chile ~1.26x (arancel 6% no recuperable, IVA credito). Para un importador inscripto que recupera creditos, la diferencia AR vs BR se achica mucho: el peso real esta en aranceles no recuperables + margen. <b>Conclusion:</b> los impuestos explican que AR sea mas caro que Chile de forma estructural; vs Brasil la brecha fiscal es menor del que parece; y el modelo de margenes de la seccion 5 muestra que AR aplica el margen comercial mas alto de la region (~+131% implicito vs ~+50% Europa/CL/BR). O sea: impuestos + margen — y el margen es donde AR se diferencia de verdad.";
})();

aplicarDefaults();

// ---- seccion 5: modelo estadistico ----
const MOD = __MOD__;
(function(){
  $("ejLabel").textContent = "Productos reales presentes en los TRES países (AR + Chile + Brasil) — " + MOD.ejemplos.length + " encontrados";

  // tabla de ratios ajustados
  const order = Object.keys(MOD.stats).sort((a,b)=>MOD.stats[b].n-MOD.stats[a].n);
  $("modeloStats").innerHTML =
    "<tr><th>País</th><th class='num'>n</th><th class='num'>AR ajustado ÷ país ajustado (mediana)</th><th class='num'>rango q25–q75</th><th>Lectura</th></tr>"+
    order.map(p=>{
      const s=MOD.stats[p];
      let lec;
      if(s.med<0.9) lec="tras ajustar impuestos, el costo+margen en "+PAIS_KEY[p]+" es MENOR que en AR";
      else if(s.med>1.1) lec="tras ajustar impuestos, AR sigue más caro que "+PAIS_KEY[p]+" — margen/precio local extra";
      else lec="tras ajustar impuestos, AR y "+PAIS_KEY[p]+" quedan parejos — impuestos lo explican casi todo";
      return "<tr><td><b>"+(PAIS_KEY[p]||p)+"</b></td><td class='num'>"+s.n+"</td><td class='num'>"+s.med.toFixed(3)+"</td><td class='num'>"+s.q25.toFixed(2)+" – "+s.q75.toFixed(2)+"</td><td style='font-size:.78rem'>"+lec+"</td></tr>";
    }).join("");

  // regresiones
  const rp = Object.keys(MOD.reg).sort((a,b)=>MOD.reg[b].n-MOD.reg[a].n);
  $("regTable").innerHTML =
    "<tr><th>Regresión log(precio AR) = a + b·log(precio país)</th><th class='num'>n</th><th class='num'>pendiente b</th><th class='num'>R²</th><th>Lectura</th></tr>"+
    rp.map(p=>{
      const r=MOD.reg[p];
      const lec = r.b>0.9&&r.b<1.1 ? "precio AR proporcional al de "+PAIS_KEY[p] : "AR no escala 1:1 con "+PAIS_KEY[p]+" (b="+r.b.toFixed(2)+")";
      return "<tr><td>vs <b>"+(PAIS_KEY[p]||p)+"</b></td><td class='num'>"+r.n+"</td><td class='num'>"+r.b.toFixed(3)+"</td><td class='num'>"+r.r2.toFixed(3)+"</td><td style='font-size:.78rem'>"+lec+"</td></tr>";
    }).join("");

  $("modeloConc").innerHTML =
    "<b>Cómo leerlo:</b> pendiente b≈1 y R² alto significa que el precio argentino <b>se mueve proporcionalmente</b> " +
    "con el precio del otro país (misma lógica de pricing global). Los ratios ajustados >1 significan que, " +
    "incluso quitando la diferencia de impuestos estimada, Argentina queda con un costo+margen implícito mayor. " +
    "<b>Caveat honesto:</b> si el multiplicador fiscal real de AR es mayor al estimado (otros tributos, percepciones " +
    "no contempladas, flete real más caro), parte de ese ratio se explica por subestimar impuestos — no todo es margen.";

  // FOB implicito: test "de atras para adelante"
  if(MOD.fob_imp){
    const fi = MOD.fob_imp;
    let h = "<h2 style='font-size:1rem;margin-top:16px'>¿Existe un FOB global? — test de consistencia</h2>"+
      "<div class='note' style='margin-bottom:8px'>Para cada producto se calculó el FOB implícito por país " +
      "(<code>retail ÷ (taxmult × (1+margen calibrado))</code>). Si Decathlon paga el mismo FOB a todos los países, " +
      "los valores implícitos deberían coincidir.</div>"+
      "<table><tr><th>Resultado</th><th class='num'>Valor</th></tr>"+
      "<tr><td>Productos testeados (≥2 países)</td><td class='num'>"+fi.n+"</td></tr>"+
      "<tr><td>FOB consistente (&lt;25% dispersión entre países)</td><td class='num'>"+fi.consistentes.toFixed(0)+"%</td></tr>"+
      "<tr><td>Dispersión FOB mediana</td><td class='num'>x"+fi.disp_med.toFixed(2)+"</td></tr></table>";
    const pp = Object.keys(fi.por_pais).sort((a,b)=>fi.por_pais[b].n-fi.por_pais[a].n);
    h += "<table style='margin-top:10px'><tr><th>País</th><th class='num'>n</th><th class='num'>FOB implícito relativo</th><th>Lectura</th></tr>"+
      pp.map(p=>{
        const s=fi.por_pais[p];
        const lec = s.med>1.05 ? "FOB implícito más alto — paga más por la mercadería o el margen está subestimado" :
                  s.med<0.95 ? "FOB implícito más bajo — posiblemente produce local o importa más barato" :
                  "FOB consistente con el promedio del producto";
        return "<tr><td><b>"+(PAIS_KEY[p]||p)+"</b></td><td class='num'>"+s.n+"</td><td class='num'>"+s.med.toFixed(2)+"</td><td style='font-size:.78rem'>"+lec+"</td></tr>";
      }).join("") + "</table>";
    h += "<div class='note'>Conclusión del test: para ~la mitad del catálogo los precios de todos los países son " +
      "explicables con <b>un solo FOB global</b>. En el resto, el FOB difiere por país (volumen de compra, origen, " +
      "o variante de producto) — eso es normal en retail global y también es decisión comercial, no error del modelo.</div>";
    $("modeloConc").insertAdjacentHTML("afterend", h);
  }

  // margen implicito por pais (ajustado por el modelo)
  if(MOD.margenes){
    const mp = Object.keys(MOD.margenes).sort((a,b)=>MOD.margenes[b].med-MOD.margenes[a].med);
    let h = "<h2 style='font-size:1rem;margin-top:16px'>Margen comercial implícito por país (ajustado por el modelo)</h2>"+
      "<table><tr><th>País</th><th class='num'>n</th><th class='num'>Margen s/todos los tributos</th><th class='num'>Margen s/costo inscripto*</th><th>Lectura</th></tr>";
    mp.forEach(p=>{
      const m=MOD.margenes[p], nr=(MOD.marg_ins||{})[p];
      let lec="";
      if(p==="AR") lec="el más alto de la región — decisión comercial + menor poder de compra local";
      else if((m.med||0)<0.05) lec="margen casi nulo tras impuestos — precio = costo + impuestos";
      else lec="margen comercial normal de retail";
      h += "<tr><td><b>"+(PAIS_KEY[p]||p)+"</b></td><td class='num'>"+m.n+"</td>"+
        "<td class='num'>"+(m.med*100).toFixed(0)+"%</td>"+
        "<td class='num'>"+(nr? (nr.med*100).toFixed(0)+"%" : "—")+"</td>"+
        "<td style='font-size:.78rem'>"+lec+"</td></tr>";
    });
    h += "</table><div class='note'>*Costo inscripto = tributos NO recuperables + costo financiero del crédito (TNA 45% anual, días por tributo: IVA 90 / Ganancias 270 / IIBB 75, 90% de crédito recuperado efectivo) — escenario importador formal que recupera créditos fiscales.</div>";
    $("modeloConc").insertAdjacentHTML("afterend", h);
  }

  // ejemplos triples
  const tm = MOD.tm;
  $("ejemplos").innerHTML =
    "<tr><th>Producto</th><th class='num'>AR retail</th><th class='num'>AR ajust.</th>"+
    "<th class='num'>CL retail</th><th class='num'>CL ajust.</th>"+
    "<th class='num'>BR retail</th><th class='num'>BR ajust.</th><th class='num'>dispersión</th></tr>"+
    MOD.ejemplos.map(e=>{
      const vals=Object.values(e.adj), disp=Math.max(...vals)/Math.min(...vals);
      const cls = disp<1.3?"#b8f5cd":disp<1.8?"#ffe1a8":"#ffc4cd";
      return "<tr><td style='max-width:280px'>"+e.n.slice(0,55)+"<br><span style='font-size:.7rem;color:#8b96ad'>"+e.c+" · "+e.m+"</span></td>"+
        "<td class='num'>"+fmt(e.pa.AR)+"</td><td class='num'>"+fmt(e.adj.AR)+"</td>"+
        "<td class='num'>"+fmt(e.pa.CL)+"</td><td class='num'>"+fmt(e.adj.CL)+"</td>"+
        "<td class='num'>"+fmt(e.pa.BR)+"</td><td class='num'>"+fmt(e.adj.BR)+"</td>"+
        "<td class='num' style='color:"+cls+"'>x"+disp.toFixed(2)+"</td></tr>";
    }).join("");
})();
</script>
</body>
</html>
"""

out = HTML.replace("__DATA__", js).replace("__MOD__", modjs)
(BASE / "calc_importacion.html").write_text(out, encoding="utf-8")
print("calc_importacion.html:", len(out), "bytes,", len(slim), "productos")
