import sqlite3
import re
import os
from typing import List, Dict, Any, Optional

DB_PATH = os.path.join(os.path.dirname(__file__), "database.db")

def get_connection():
    conn = sqlite3.connect(DB_PATH, timeout=10.0)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA busy_timeout=5000;")
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    c = conn.cursor()
    
    # Products table
    c.execute("""
    CREATE TABLE IF NOT EXISTS products (
        id TEXT PRIMARY KEY,
        ean TEXT,
        name TEXT NOT NULL,
        category TEXT,
        category_id TEXT,
        brand TEXT,
        price_regular REAL,
        price_promo REAL,
        is_promo INTEGER DEFAULT 0,
        discount_pct REAL DEFAULT 0,
        image_url TEXT,
        url TEXT,
        supermarket TEXT DEFAULT 'La Gallega',
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # Indexes
    c.execute("CREATE INDEX IF NOT EXISTS idx_products_ean ON products(ean);")
    c.execute("CREATE INDEX IF NOT EXISTS idx_products_cat ON products(category);")
    c.execute("CREATE INDEX IF NOT EXISTS idx_products_promo ON products(is_promo);")
    c.execute("CREATE INDEX IF NOT EXISTS idx_products_price ON products(price_promo);")
    c.execute("CREATE INDEX IF NOT EXISTS idx_products_disc ON products(discount_pct);")

    # Competitor benchmark prices
    c.execute("""
    CREATE TABLE IF NOT EXISTS competitor_prices (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        product_id TEXT,
        ean TEXT,
        supermarket TEXT NOT NULL,
        price REAL NOT NULL,
        difference_pct REAL,
        regular_price REAL,
        promo_price REAL,
        has_promo INTEGER DEFAULT 0,
        promo_units INTEGER DEFAULT 1,
        promo_detail TEXT,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (product_id) REFERENCES products(id)
    );
    """)
    c.execute("CREATE INDEX IF NOT EXISTS idx_comp_ean ON competitor_prices(ean);")
    c.execute("CREATE INDEX IF NOT EXISTS idx_comp_super ON competitor_prices(supermarket);")
    c.execute("CREATE INDEX IF NOT EXISTS idx_comp_prod_super ON competitor_prices(product_id, supermarket);")

    # Migration for existing competitor_prices table to add promo columns if missing
    c.execute("PRAGMA table_info(competitor_prices);")
    existing_cols = [r[1] for r in c.fetchall()]
    new_cols = [
        ("regular_price", "REAL"),
        ("promo_price", "REAL"),
        ("has_promo", "INTEGER DEFAULT 0"),
        ("promo_units", "INTEGER DEFAULT 1"),
        ("promo_detail", "TEXT")
    ]
    for col_name, col_type in new_cols:
        if col_name not in existing_cols:
            try:
                c.execute(f"ALTER TABLE competitor_prices ADD COLUMN {col_name} {col_type};")
            except Exception:
                pass

    # Scrape run log
    c.execute("""
    CREATE TABLE IF NOT EXISTS scrape_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        status TEXT,
        total_items INTEGER,
        message TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # FTS5 Full-Text Search
    try:
        c.execute("""
        CREATE VIRTUAL TABLE IF NOT EXISTS products_fts USING fts5(
            id,
            ean,
            name,
            category,
            brand,
            content='products',
            content_rowid='rowid'
        );
        """)

        # Triggers to keep FTS5 synchronized
        c.execute("""
        CREATE TRIGGER IF NOT EXISTS products_ai AFTER INSERT ON products BEGIN
            INSERT INTO products_fts(rowid, id, ean, name, category, brand) 
            VALUES (new.rowid, new.id, new.ean, new.name, new.category, new.brand);
        END;
        """)

        c.execute("""
        CREATE TRIGGER IF NOT EXISTS products_ad AFTER DELETE ON products BEGIN
            INSERT INTO products_fts(products_fts, rowid, id, ean, name, category, brand) 
            VALUES('delete', old.rowid, old.id, old.ean, old.name, old.category, old.brand);
        END;
        """)

        c.execute("""
        CREATE TRIGGER IF NOT EXISTS products_au AFTER UPDATE ON products BEGIN
            INSERT INTO products_fts(products_fts, rowid, id, ean, name, category, brand) 
            VALUES('delete', old.rowid, old.id, old.ean, old.name, old.category, old.brand);
            INSERT INTO products_fts(rowid, id, ean, name, category, brand) 
            VALUES (new.rowid, new.id, new.ean, new.name, new.category, new.brand);
        END;
        """)
    except Exception as e:
        print(f"Warning: FTS5 initialization note: {e}")

    conn.commit()
    conn.close()

def extract_brand(name: str) -> str:
    """Heuristic extractor for popular brand names in Argentina"""
    common_brands = [
        "La Serenisima", "La Serenísima", "Sancor", "Ilolay", "Tregar", "Veronica", "Verónica",
        "Arcor", "Bagley", "Terrabusi", "Oreo", "Milka", "Marilaca", "Aguila", "Águila",
        "Coca Cola", "Coca-Cola", "Pepsi", "Sprite", "Fanta", "Manaos", "Villa del Sur", "Villavicencio",
        "Quilmes", "Brahma", "Heineken", "Stella Artois", "Schneider", "Imperial", "Corona",
        "Cocinero", "Natura", "Cañuelas", "Morixe", "Pureza", "Favorita", "Lucchetti", "Matarazzo",
        "Knorr", "Hellmanns", "Hellmann's", "Dánica", "Fanacoa", "Savora",
        "Gallo", "Marolio", "Molto", "Noel", "La Campagnola",
        "Ala", "Ariel", "Skip", "Drive", "Magistral", "Cif", "Ayudin", "Ayudín", "Procénex", "Vivere", "Comfort",
        "Colgate", "Oral-B", "Sedal", "Dove", "Pantene", "Rexona", "Axe", "Nivea", "Gillette", "Pampers", "Huggies",
        "Whiskas", "Pedigree", "Dog Chow", "Cat Chow", "Purina", "Raza"
    ]
    name_lower = name.lower()
    for b in common_brands:
        pattern = r'\b' + re.escape(b.lower()) + r'\b'
        if re.search(pattern, name_lower):
            return b
    # Fallback: first 1 or 2 capitalized words or 'General'
    return ""

def bulk_upsert_products(items: List[Dict[str, Any]]):
    if not items:
        return 0
    conn = get_connection()
    c = conn.cursor()
    
    upsert_query = """
    INSERT INTO products (
        id, ean, name, category, category_id, brand,
        price_regular, price_promo, is_promo, discount_pct,
        image_url, url, supermarket, updated_at
    ) VALUES (
        :id, :ean, :name, :category, :category_id, :brand,
        :price_regular, :price_promo, :is_promo, :discount_pct,
        :image_url, :url, :supermarket, CURRENT_TIMESTAMP
    )
    ON CONFLICT(id) DO UPDATE SET
        ean = COALESCE(excluded.ean, products.ean),
        name = excluded.name,
        category = COALESCE(excluded.category, products.category),
        category_id = COALESCE(excluded.category_id, products.category_id),
        brand = CASE WHEN excluded.brand != '' THEN excluded.brand ELSE products.brand END,
        price_regular = excluded.price_regular,
        price_promo = excluded.price_promo,
        is_promo = excluded.is_promo,
        discount_pct = excluded.discount_pct,
        image_url = excluded.image_url,
        url = excluded.url,
        updated_at = CURRENT_TIMESTAMP;
    """
    
    # Process brands and discount percentages
    cleaned_items = []
    for item in items:
        p_reg = item.get('price_regular') or item.get('price_promo') or 0.0
        p_pro = item.get('price_promo') or p_reg
        is_p = 1 if (item.get('is_promo') or (p_reg > p_pro > 0)) else 0
        disc = 0.0
        if is_p and p_reg > 0 and p_reg > p_pro:
            disc = round(((p_reg - p_pro) / p_reg) * 100, 1)
        
        brand = item.get('brand') or extract_brand(item.get('name', ''))
        
        cleaned_items.append({
            'id': str(item['id']),
            'ean': item.get('ean') or '',
            'name': item.get('name', '').strip(),
            'category': item.get('category') or 'General',
            'category_id': item.get('category_id') or '',
            'brand': brand,
            'price_regular': p_reg,
            'price_promo': p_pro,
            'is_promo': is_p,
            'discount_pct': disc,
            'image_url': item.get('image') or item.get('image_url') or '',
            'url': item.get('url') or f"https://www.lagallega.com.ar/productosdet.asp?Pr={item['id']}",
            'supermarket': 'La Gallega'
        })
        
    c.executemany(upsert_query, cleaned_items)
    conn.commit()
    conn.close()
    return len(cleaned_items)

def clear_simulated_competitors():
    """
    Elimina todos los precios simulados de competidores.
    Solo se mantienen los precios reales de COTO (obtenidos via scraper_coto.py)
    """
    conn = get_connection()
    c = conn.cursor()

    # Eliminar solo supermercados simulados (Día)
    c.execute("DELETE FROM competitor_prices WHERE supermarket IN ('Día', 'Dia')")
    deleted = c.rowcount

    conn.commit()
    conn.close()
    return deleted

def get_stats() -> Dict[str, Any]:
    conn = get_connection()
    c = conn.cursor()
    
    c.execute("SELECT COUNT(*), COUNT(CASE WHEN is_promo = 1 THEN 1 END), AVG(price_promo), MAX(discount_pct) FROM products")
    row = c.fetchone()
    total_prods, promo_count, avg_price, max_disc = row[0], row[1], row[2], row[3]
    
    c.execute("SELECT COUNT(DISTINCT category) FROM products")
    total_cats = c.fetchone()[0]
    
    c.execute("""
    SELECT category, COUNT(*) as count, AVG(price_promo) as avg_price, 
           SUM(CASE WHEN is_promo = 1 THEN 1 ELSE 0 END) as promo_count
    FROM products
    GROUP BY category
    ORDER BY count DESC
    """)
    cat_distribution = [dict(r) for r in c.fetchall()]
    
    c.execute("SELECT MAX(created_at) FROM scrape_logs")
    last_scrape = c.fetchone()[0]

    # Competitor stats
    c.execute("SELECT supermarket, COUNT(*) FROM competitor_prices GROUP BY supermarket")
    comp_stats = {row[0]: row[1] for row in c.fetchall()}

    conn.close()
    return {
        'total_products': total_prods or 0,
        'promo_count': promo_count or 0,
        'promo_pct': round((promo_count / total_prods * 100), 1) if total_prods else 0,
        'avg_price': round(avg_price or 0, 2),
        'max_discount': max_disc or 0,
        'total_categories': total_cats or 0,
        'categories': cat_distribution,
        'last_scrape': last_scrape,
        'competitor_coverage': comp_stats
    }

def search_products(query: str = "", category: str = "", promo_only: bool = False,
                    sort_by: str = "relevance", min_price: float = 0, max_price: float = 0,
                    limit: int = 40, offset: int = 0) -> Dict[str, Any]:
    conn = get_connection()
    c = conn.cursor()
    
    params = []
    where_clauses = ["1=1"]
    
    if category:
        where_clauses.append("category = ?")
        params.append(category)
        
    if promo_only:
        where_clauses.append("is_promo = 1")
        
    if min_price > 0:
        where_clauses.append("price_promo >= ?")
        params.append(min_price)
        
    if max_price > 0:
        where_clauses.append("price_promo <= ?")
        params.append(max_price)
        
    # Search query handling (FTS5 or LIKE fallback)
    use_fts = False
    clean_q = query.strip()
    if clean_q:
        # Check if query is barcode / digits
        if clean_q.isdigit():
            where_clauses.append("(ean LIKE ? OR id = ?)")
            params.extend([f"%{clean_q}%", clean_q])
        else:
            # Tokenize words for LIKE search which is very forgiving with partial matches
            words = [w for w in re.split(r'\s+', clean_q) if len(w) > 1]
            if words:
                for w in words:
                    where_clauses.append("(name LIKE ? OR brand LIKE ? OR category LIKE ?)")
                    params.extend([f"%{w}%", f"%{w}%", f"%{w}%"])
            else:
                where_clauses.append("(name LIKE ? OR brand LIKE ?)")
                params.extend([f"%{clean_q}%", f"%{clean_q}%"])
                
    where_sql = " AND ".join(where_clauses)
    
    # Sorting
    order_sql = "discount_pct DESC, id ASC"
    if sort_by == "price_asc":
        order_sql = "price_promo ASC"
    elif sort_by == "price_desc":
        order_sql = "price_promo DESC"
    elif sort_by == "discount":
        order_sql = "discount_pct DESC, price_promo ASC"
    elif sort_by == "name":
        order_sql = "name ASC"
        
    # Count total
    c.execute(f"SELECT COUNT(*) FROM products WHERE {where_sql}", params)
    total = c.fetchone()[0]
    
    # Fetch rows
    fetch_sql = f"""
    SELECT id, ean, name, category, brand, price_regular, price_promo, 
           is_promo, discount_pct, image_url, url, supermarket, updated_at
    FROM products
    WHERE {where_sql}
    ORDER BY {order_sql}
    LIMIT ? OFFSET ?
    """
    c.execute(fetch_sql, params + [limit, offset])
    items = [dict(r) for r in c.fetchall()]
    
    # Enrich with competitor prices for each item
    if items:
        pids = [i['id'] for i in items]
        placeholders = ','.join(['?'] * len(pids))
        c.execute(f"""
        SELECT product_id, supermarket, price, difference_pct, regular_price, promo_price, has_promo, promo_units, promo_detail
        FROM competitor_prices
        WHERE product_id IN ({placeholders})
        """, pids)
        comp_map = {}
        for row in c.fetchall():
            pid = row['product_id']
            if pid not in comp_map:
                comp_map[pid] = []
            comp_map[pid].append({
                'supermarket': row['supermarket'],
                'price': row['price'],
                'difference_pct': row['difference_pct'],
                'regular_price': row['regular_price'] if 'regular_price' in row.keys() else row['price'],
                'promo_price': row['promo_price'] if 'promo_price' in row.keys() else None,
                'has_promo': bool(row['has_promo']) if 'has_promo' in row.keys() and row['has_promo'] else False,
                'promo_units': row['promo_units'] if 'promo_units' in row.keys() and row['promo_units'] else 1,
                'promo_detail': row['promo_detail'] if 'promo_detail' in row.keys() and row['promo_detail'] else ''
            })
        for item in items:
            item['competitors'] = comp_map.get(item['id'], [])
            
    conn.close()
    return {
        'total': total,
        'limit': limit,
        'offset': offset,
        'items': items
    }

def get_top_deals(limit: int = 12) -> List[Dict[str, Any]]:
    conn = get_connection()
    c = conn.cursor()
    c.execute("""
    SELECT id, ean, name, category, brand, price_regular, price_promo, 
           is_promo, discount_pct, image_url, url
    FROM products
    WHERE is_promo = 1 AND discount_pct > 0
    ORDER BY discount_pct DESC, price_promo ASC
    LIMIT ?
    """, (limit,))
    rows = [dict(r) for r in c.fetchall()]
    conn.close()
    return rows

def compare_basket(product_ids: List[str]) -> Dict[str, Any]:
    """
    Calculate the total cost of a shopping basket across La Gallega and competitors.
    """
    if not product_ids:
        return {'supermarkets': [], 'total_items': 0, 'items': [], 'comparison': []}
        
    conn = get_connection()
    c = conn.cursor()
    placeholders = ','.join(['?'] * len(product_ids))
    
    # La Gallega totals
    c.execute(f"""
    SELECT id, name, price_promo, image_url, category
    FROM products
    WHERE id IN ({placeholders})
    """, product_ids)
    lg_items = [dict(r) for r in c.fetchall()]
    lg_total = sum(i['price_promo'] for i in lg_items)
    total_items = len(lg_items)
    
    # Competitor items
    c.execute(f"""
    SELECT cp.supermarket, cp.product_id, cp.price, p.price_promo as lg_price
    FROM competitor_prices cp
    JOIN products p ON cp.product_id = p.id
    WHERE cp.product_id IN ({placeholders})
    """, product_ids)
    
    comp_map = {}
    for r in c.fetchall():
        s = r['supermarket']
        if s not in comp_map:
            comp_map[s] = {'total': 0.0, 'lg_matched_total': 0.0, 'count': 0}
        comp_map[s]['total'] += r['price']
        comp_map[s]['lg_matched_total'] += r['lg_price']
        comp_map[s]['count'] += 1

    comp_totals = []
    comp_totals.append({
        'supermarket': 'La Gallega',
        'total': round(lg_total, 2),
        'difference_amount': 0.0,
        'difference_pct': 0.0,
        'is_cheapest': False,
        'matched_count': total_items,
        'is_complete': True
    })

    for s_name, data in comp_map.items():
        total = round(data['total'], 2)
        lg_matched = data['lg_matched_total']
        is_complete = (data['count'] == total_items)
        diff_amt = round(total - lg_matched, 2)
        diff_pct = round(((total - lg_matched) / lg_matched) * 100, 1) if lg_matched else 0.0

        comp_totals.append({
            'supermarket': s_name,
            'total': total,
            'difference_amount': diff_amt,
            'difference_pct': diff_pct,
            'is_cheapest': False,
            'matched_count': data['count'],
            'is_complete': is_complete
        })

    # Determine cheapest among complete baskets if any, otherwise among all
    complete_totals = [ct for ct in comp_totals if ct['is_complete']]
    if complete_totals:
        cheapest = min(complete_totals, key=lambda x: x['total'])
        cheapest['is_cheapest'] = True
    elif comp_totals:
        cheapest = min(comp_totals, key=lambda x: x['total'])
        cheapest['is_cheapest'] = True

    conn.close()
    return {
        'total_items': total_items,
        'items': lg_items,
        'comparison': sorted(comp_totals, key=lambda x: (-x['is_cheapest'], x['total']))
    }

def get_product_history(ean: str) -> Dict[str, Any]:
    if not ean:
        return {'history': [], 'stats': None}
        
    conn = get_connection()
    c = conn.cursor()
    c.execute("""
    SELECT fecha, precio
    FROM price_history
    WHERE ean = ?
    ORDER BY fecha ASC
    """, (ean,))
    rows = c.fetchall()
    conn.close()
    
    if not rows:
        return {'history': [], 'stats': None}
        
    # Format date: 20260220 -> 2026-02-20
    history = []
    prices = []
    for r in rows:
        f = str(r['fecha'])
        p = float(r['precio'])
        f_fmt = f"{f[:4]}-{f[4:6]}-{f[6:]}" if len(f) == 8 else f
        history.append({'date': f_fmt, 'price': p})
        prices.append(p)
        
    first_price = prices[0]
    last_price = prices[-1]
    min_price = min(prices)
    max_price = max(prices)
    avg_price = round(sum(prices) / len(prices), 2)
    inflation_pct = round(((last_price - first_price) / first_price) * 100, 1) if first_price > 0 else 0
    
    # Calculate pre-deal baseline (average of first 90% of history or last 30 days)
    recent_prices = prices[-30:] if len(prices) >= 30 else prices
    recent_baseline = round(sum(recent_prices) / len(recent_prices), 2)
    
    return {
        'history': history,
        'stats': {
            'first_date': history[0]['date'],
            'last_date': history[-1]['date'],
            'total_points': len(history),
            'first_price': first_price,
            'current_price': last_price,
            'min_price': min_price,
            'max_price': max_price,
            'avg_price': avg_price,
            'recent_baseline': recent_baseline,
            'inflation_pct': inflation_pct
        }
    }

def audit_product_deal(product: Dict[str, Any], hist_stats: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Audit whether an advertised promo is REAL or INFLATED.
    """
    if not product.get('is_promo') or not hist_stats:
        return {'status': 'NO_PROMO', 'label': 'Precio Regular', 'color': 'slate', 'badge': ''}
        
    price_promo = product.get('price_promo', 0)
    price_reg = product.get('price_regular', 0)
    baseline = hist_stats.get('recent_baseline') or hist_stats.get('avg_price', 0)
    first_price = hist_stats.get('first_price', 0)
    
    if baseline <= 0:
        return {'status': 'UNKNOWN', 'label': 'Sin Historial Suficiente', 'color': 'slate', 'badge': ''}
        
    # Difference vs pre-offer baseline
    savings_vs_history_pct = round(((baseline - price_promo) / baseline) * 100, 1)
    
    # Check if regular price was inflated artificially above historical max
    hist_max = hist_stats.get('max_price', 0)
    inflated_reg = price_reg > (hist_max * 1.15) and price_promo >= baseline
    
    if savings_vs_history_pct >= 10:
        return {
            'status': 'VERIFIED_DEAL',
            'label': 'Oferta Real Verificada',
            'detail': f'Ahorro real del {savings_vs_history_pct}% vs promedio histórico (${baseline:,.0f})',
            'color': 'emerald',
            'badge': 'bg-emerald-100 text-emerald-800 border-emerald-300',
            'savings_pct': savings_vs_history_pct
        }
    elif savings_vs_history_pct <= -5 or inflated_reg:
        return {
            'status': 'INFLATED_DEAL',
            'label': 'Alerta: Oferta Cuestionable',
            'detail': f'El precio de oferta (${price_promo:,.0f}) supera o iguala el promedio histórico (${baseline:,.0f})',
            'color': 'rose',
            'badge': 'bg-rose-100 text-rose-800 border-rose-300',
            'savings_pct': savings_vs_history_pct
        }
    else:
        return {
            'status': 'MODERATE_DEAL',
            'label': 'Oferta Leve / Mantiene Precio',
            'detail': f'Precio similar al histórico (${baseline:,.0f})',
            'color': 'amber',
            'badge': 'bg-amber-100 text-amber-800 border-amber-300',
            'savings_pct': savings_vs_history_pct
        }

if __name__ == "__main__":
    init_db()
    print("Database initialized successfully at", DB_PATH)
