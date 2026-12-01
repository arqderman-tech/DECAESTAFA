import os
import json
import csv
import time
from db import init_db, bulk_upsert_products, get_stats, get_connection
import scraper

init_db()
s = scraper.create_session()

REMAINING_CATS = [
    ('14', 'Panificados'),
    ('20', 'Perfumería')
]

print("=== Descargando categorías restantes ===")
total_added = 0
for cid, cname in REMAINING_CATS:
    print(f"\nExtrayendo: {cname} (ID {cid})...")
    prods = scraper.scrape_category(s, cid, cname, max_pages_per_cat=50)
    if prods:
        saved = bulk_upsert_products(prods)
        total_added += saved
        print(f"Guardados {saved} productos de {cname}.")
    time.sleep(0.3)

# Now export full JSON and CSV from DB
print("\nExportando catálogo completo a JSON y CSV...")
conn = get_connection()
c = conn.cursor()
c.execute("""
SELECT id, ean, name, category, category_id, brand, price_regular, price_promo, is_promo, discount_pct, image_url, url
FROM products
ORDER BY category, name
""")
all_rows = [dict(r) for r in c.fetchall()]
conn.close()

project_dir = os.path.dirname(__file__)
json_path = os.path.join(project_dir, "lagallega_products.json")
csv_path = os.path.join(project_dir, "lagallega_products.csv")

with open(json_path, "w", encoding="utf-8") as f:
    json.dump(all_rows, f, ensure_ascii=False, indent=2)

if all_rows:
    keys = list(all_rows[0].keys())
    with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=keys)
        writer.writeheader()
        writer.writerows(all_rows)

print(f"\n==========================================")
print(f"CATÁLOGO COMPLETO FINALIZADO")
print(f"Total productos en base de datos: {len(all_rows)}")
print(f"JSON: {json_path}")
print(f"CSV:  {csv_path}")
print(f"==========================================")
