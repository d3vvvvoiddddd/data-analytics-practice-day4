import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).with_name("shop.db")

def show(title, query, params=()):
    print(f"\\n{'=' * 60}\\n{title}\\n{'=' * 60}")
    with sqlite3.connect(DB_PATH) as conn:
        rows = conn.execute(query, params).fetchall()
    for row in rows:
        print(row)
    if not rows:
        print("Нет данных.")
    return rows

def main():
    if not DB_PATH.exists():
        print("Файл shop.db не найден. Сначала запустите: python setup_db.py")
        return
    show("Все продажи", """
        SELECT id, product, category, price, quantity, sale_date
        FROM sales ORDER BY id
    """)
    show("Товары дороже 20 000 тенге", """
        SELECT product, category, price FROM sales
        WHERE price > ? ORDER BY price DESC
    """, (20000,))
    show("Товары категории «Техника»", """
        SELECT product, price, quantity FROM sales
        WHERE category = ? ORDER BY product
    """, ("Техника",))
    show("Сортировка по цене: от дорогих к дешёвым", """
        SELECT product, price FROM sales ORDER BY price DESC
    """)
    result = show("Количество записей", "SELECT COUNT(*) FROM sales")
    print(f"Итого записей: {result[0][0]}")
    show("Все категории", "SELECT DISTINCT category FROM sales ORDER BY category")

if __name__ == "__main__":
    main()
