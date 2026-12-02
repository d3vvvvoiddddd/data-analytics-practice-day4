import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).with_name("shop.db")

sales = [
    ("Ноутбук", "Техника", 320000, 2, "2026-11-01"),
    ("Мышь", "Аксессуары", 6500, 8, "2026-11-01"),
    ("Монитор", "Техника", 95000, 3, "2026-11-02"),
    ("Клавиатура", "Аксессуары", 14000, 5, "2026-11-02"),
    ("Наушники", "Аксессуары", 23000, 4, "2026-11-03"),
    ("Смартфон", "Техника", 245000, 2, "2026-11-03"),
    ("Планшет", "Техника", 175000, 1, "2026-11-04"),
    ("Чехол для телефона", "Аксессуары", 4500, 10, "2026-11-04"),
    ("Офисное кресло", "Мебель", 78000, 2, "2026-11-05"),
    ("Письменный стол", "Мебель", 112000, 1, "2026-11-05"),
    ("Настольная лампа", "Освещение", 12500, 4, "2026-11-06"),
    ("LED-лента", "Освещение", 8900, 6, "2026-11-06"),
    ("Веб-камера", "Техника", 28500, 3, "2026-11-07"),
    ("USB-флешка", "Аксессуары", 3500, 12, "2026-11-07"),
    ("Книжная полка", "Мебель", 46000, 2, "2026-11-08"),
    ("Торшер", "Освещение", 39500, 1, "2026-11-08"),
    ("Игровая приставка", "Техника", 210000, 1, "2026-11-09"),
    ("Коврик для мыши", "Аксессуары", 2800, 15, "2026-11-09"),
    ("Комод", "Мебель", 89000, 1, "2026-11-10"),
    ("Потолочный светильник", "Освещение", 27000, 2, "2026-11-10"),
]

def main():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS sales (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product TEXT NOT NULL,
                category TEXT NOT NULL,
                price INTEGER NOT NULL CHECK(price >= 0),
                quantity INTEGER NOT NULL CHECK(quantity > 0),
                sale_date TEXT NOT NULL
            )
        """)
        count = conn.execute("SELECT COUNT(*) FROM sales").fetchone()[0]
        if count == 0:
            conn.executemany("""
                INSERT INTO sales (product, category, price, quantity, sale_date)
                VALUES (?, ?, ?, ?, ?)
            """, sales)
            print(f"Добавлено записей: {len(sales)}")
        else:
            print("Данные уже существуют — повторная вставка пропущена.")
        total = conn.execute("SELECT COUNT(*) FROM sales").fetchone()[0]
    print(f"База данных готова: {DB_PATH.name}. Всего записей: {total}")

if __name__ == "__main__":
    main()
