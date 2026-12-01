import os
import sys
import time
import logging
import sqlite3
import json
import csv
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_FILE = os.path.join(BASE_DIR, "daily_update.log")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE, encoding="utf-8"),
        logging.StreamHandler(sys.stdout)
    ]
)
log = logging.getLogger("daily_update")

def main():
    log.info("=" * 60)
    log.info("INICIANDO ACTUALIZACION DIARIA AUTOMATICA - SUPERCOMPARADOR")
    log.info("=" * 60)
    start_total = time.time()

    # 1. Actualizar histórico desde GitHub (GALLEBOT)
    log.info("[1/3] Descargando y sincronizando histórico de precios desde GitHub...")
    try:
        import update_history
        update_history.main(skip_download=False)
        log.info("[OK] Histórico de precios sincronizado.")
    except Exception as e:
        log.error(f"[ERROR] Error al sincronizar histórico: {e}", exc_info=True)

    # 2. Scrapear precios frescos de COTO Digital
    log.info("[2/4] Scrapeando precios actualizados de COTO Digital...")
    try:
        import scraper_coto
        scraper_coto.main()
        log.info("[OK] Precios de COTO Digital actualizados y comparados.")
    except Exception as e:
        log.error(f"[ERROR] Error al scrapear COTO: {e}", exc_info=True)

    # 3. Scrapear e importar precios de Carrefour
    log.info("[3/4] Scrapeando precios actualizados de Carrefour...")
    try:
        import carrefour_scraper
        carrefour_scraper.main()
        log.info("[OK] Precios de Carrefour actualizados y sincronizados en DB.")
    except Exception as e:
        log.error(f"[ERROR] Error al scrapear Carrefour: {e}", exc_info=True)

    # 4. Exportar catálogo actualizado a CSV y JSON
    log.info("[4/5] Exportando catálogo completo a JSON y CSV...")
    try:
        from db import get_connection
        conn = get_connection()
        c = conn.cursor()
        c.execute("""
        SELECT id, ean, name, category, category_id, brand, price_regular, price_promo, is_promo, discount_pct, image_url, url, supermarket, updated_at
        FROM products
        ORDER BY category, name
        """)
        rows = [dict(r) for r in c.fetchall()]
        conn.close()

        json_path = os.path.join(BASE_DIR, "lagallega_products.json")
        csv_path = os.path.join(BASE_DIR, "lagallega_products.csv")

        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(rows, f, ensure_ascii=False, indent=2)

        if rows:
            keys = list(rows[0].keys())
            with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.DictWriter(f, fieldnames=keys)
                writer.writeheader()
                writer.writerows(rows)
        log.info(f"[OK] Archivos exportados exitosamente ({len(rows)} productos).")
    except Exception as e:
        log.error(f"[ERROR] Error al exportar archivos: {e}", exc_info=True)

    # 5. Limpieza automática de base de datos (mantener solo 6 meses)
    log.info("[5/5] Ejecutando limpieza automática de base de datos...")
    try:
        import cleanup_db
        cleanup_db.main()
        log.info("[OK] Limpieza de base de datos completada.")
    except Exception as e:
        log.error(f"[ERROR] Error en limpieza de base de datos: {e}", exc_info=True)

    elapsed = round(time.time() - start_total, 1)
    log.info("=" * 60)
    log.info(f"ACTUALIZACION DIARIA FINALIZADA EXITOSAMENTE EN {elapsed}s")
    log.info("=" * 60)

if __name__ == "__main__":
    main()
