from db import get_connection

CATEGORY_MAP = {
    '03': 'Almacén',
    '07': 'Bebidas',
    '05': 'Hogar y Jardín',
    '13': 'Carnicería',
    '15': 'Congelados',
    '06': 'Desayuno y Merienda',
    '04': 'Electro',
    '19': 'Frutas y Verduras',
    '23': 'Indumentaria y Calzado',
    '08': 'Lácteos y Frescos',
    '16': 'Limpieza',
    '18': 'Mascotas',
    '17': 'Mundo Bebé',
    '14': 'Panificados',
    '20': 'Perfumería'
}

conn = get_connection()
c = conn.cursor()

for cid, name in CATEGORY_MAP.items():
    c.execute("UPDATE products SET category = ? WHERE category_id = ?", (name, cid))

conn.commit()
conn.close()
print("Categories normalized successfully in DB!")
