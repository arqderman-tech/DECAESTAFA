"""Crea decathlon.db (SQLite) a partir de decathlon_ar.json.

Tabla `products`: una fila por variante (sku/ean), con nombre, categoria,
precio ARS, foto, url y disponibilidad. Listo para cruzar con decathlon.es
por sku/ean/modelo.
"""
import json
import sqlite3
import os

BASE = os.path.dirname(os.path.abspath(__file__))
JSON_IN = os.path.join(BASE, "decathlon_ar.json")
DB_OUT = os.path.join(BASE, "decathlon.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pais TEXT NOT NULL DEFAULT 'AR',
    sku TEXT,
    ean TEXT,
    modelo TEXT,
    nombre TEXT,
    variante TEXT,
    categoria TEXT,
    precio REAL,
    moneda TEXT DEFAULT 'ARS',
    foto TEXT,
    url TEXT,
    disponible INTEGER DEFAULT 0,
    scraped_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_p_ean ON products(ean);
CREATE INDEX IF NOT EXISTS idx_p_sku ON products(sku);
CREATE INDEX IF NOT EXISTS idx_p_modelo ON products(modelo);
CREATE INDEX IF NOT EXISTS idx_p_cat ON products(categoria);
"""


def norm(s):
    return (s or "").strip() or None


def main():
    filas = json.load(open(JSON_IN, encoding="utf-8"))
    if os.path.exists(DB_OUT):
        os.remove(DB_OUT)
    conn = sqlite3.connect(DB_OUT)
    conn.executescript(SCHEMA)
    rows = [(
        f.get("pais") or "AR",
        norm(f.get("sku")),
        norm(f.get("ean")),
        norm(f.get("modelo")),
        (f.get("nombre") or "").strip(),
        norm(f.get("variante")),
        norm(f.get("cat")) or norm(f.get("categoria")),
        f.get("precio"),
        f.get("moneda") or "ARS",
        norm(f.get("foto")),
        norm(f.get("url")),
        1 if f.get("disponible") else 0,
    ) for f in filas]
    conn.executemany(
        """INSERT INTO products
           (pais, sku, ean, modelo, nombre, variante, categoria, precio,
            moneda, foto, url, disponible)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
        rows)
    conn.commit()
    n = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    con_ean = conn.execute("SELECT COUNT(*) FROM products WHERE ean IS NOT NULL").fetchone()[0]
    con_sku = conn.execute("SELECT COUNT(*) FROM products WHERE sku IS NOT NULL").fetchone()[0]
    conn.close()
    print(f"{DB_OUT}: {n} variantes | ean: {con_ean} | sku: {con_sku}")


if __name__ == "__main__":
    main()
