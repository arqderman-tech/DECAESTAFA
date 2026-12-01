# DecaEstaFa

Comparador de precios Decathlon Argentina vs. el mundo.

**Web:** https://arqderman-tech.github.io/DECAESTAFA/compare_v2.html

## Qué tiene

- `compare_v2.html` — página principal: 1.400+ productos con precio AR vs. el exterior más barato, filtro por país, buscador, panel fiscal/margen por producto y **escáner de código de barras** (fotografiá la etiqueta EAN desde el celu).
- `build_compare.py` + `gen_compare_v2.py` — regeneran la página desde los datos scrapeados.
- `watchdog_eu.py`, `scrape_es_fast.py`, `repair_prices.py` — scrapers y reparador de precios.
- `decathlon_ar.json`, `*_fast_progress.json`, `markup_dataset.json` — base de datos de precios por país.

Los precios son públicos y esta página solo busca informar.
