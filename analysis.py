import sqlite3
from pathlib import Path

import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "shop.db"
BACKUP_PATH = BASE_DIR / "shop_backup_day3.db"
CHARTS_DIR = BASE_DIR / "charts"
DUPLICATE_COLUMNS = ["product", "category", "price", "quantity", "sale_date"]


def load_data():
    if not DB_PATH.exists():
        raise FileNotFoundError("Не найдена shop.db. Поместите её рядом с analysis.py.")
    with sqlite3.connect(DB_PATH) as conn:
        return pd.read_sql_query("SELECT * FROM sales", conn)


def inspect_quality(df):
    print("\\n" + "=" * 60)
    print("1. ПРОВЕРКА КАЧЕСТВА ДАННЫХ")
    print("=" * 60)
    missing = df.isna().sum()
    print("Пропуски по столбцам:")
    print(missing.to_string())
    duplicate_count = int(df.duplicated(subset=DUPLICATE_COLUMNS).sum())
    print(f"Повторяющиеся продажи без учёта ID: {duplicate_count}")
    return missing, duplicate_count


def test_outlier_without_changing_database():
    """Создаёт резервную копию и тестирует выброс в отдельной транзакции с откатом."""
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("SAVEPOINT outlier_test")
        before = pd.read_sql_query("SELECT price FROM sales", conn)["price"]
        mean_before = float(before.mean())
        median_before = float(before.median())

        conn.execute("""
            INSERT INTO sales (product, category, price, quantity, sale_date)
            VALUES (?, ?, ?, ?, ?)
        """, ("ТЕСТОВЫЙ ВЫБРОС — удалить", "Тест", 15000000, 1, "2026-11-11"))

        after = pd.read_sql_query("SELECT price FROM sales", conn)["price"]
        mean_after = float(after.mean())
        median_after = float(after.median())

        conn.execute("ROLLBACK TO outlier_test")
        conn.execute("RELEASE outlier_test")

    print("\\n" + "=" * 60)
    print("2. ИССЛЕДОВАНИЕ ВЫБРОСА")
    print("=" * 60)
    print(f"Средняя цена до теста: {mean_before:,.2f} ₸")
    print(f"Средняя цена после теста: {mean_after:,.2f} ₸")
    print(f"Медиана до теста: {median_before:,.2f} ₸")
    print(f"Медиана после теста: {median_after:,.2f} ₸")
    print("Тестовая запись отменена через ROLLBACK; shop.db осталась без тестовой ошибки.")
    return mean_before, mean_after, median_before, median_after


def main():
    CHARTS_DIR.mkdir(exist_ok=True)
    if not BACKUP_PATH.exists():
        with sqlite3.connect(DB_PATH) as source, sqlite3.connect(BACKUP_PATH) as target:
            source.backup(target)
        print(f"Создана резервная копия: {BACKUP_PATH.name}")

    df = load_data()
    if df.empty:
        print("Таблица sales пуста.")
        return

    missing, duplicate_count = inspect_quality(df)
    mean_before, mean_after, median_before, median_after = test_outlier_without_changing_database()

    df["revenue"] = df["price"] * df["quantity"]
    df["sale_date"] = pd.to_datetime(df["sale_date"], errors="coerce")
    daily_revenue = df.groupby("sale_date")["revenue"].sum().sort_index()
    daily_quantity = df.groupby("sale_date")["quantity"].sum().sort_index()

    mean_price = float(df["price"].mean())
    median_price = float(df["price"].median())
    max_day = daily_revenue.idxmax()
    min_day = daily_revenue.idxmin()
    max_revenue = int(daily_revenue.max())
    min_revenue = int(daily_revenue.min())
    max_quantity_day = daily_quantity.idxmax()

    print("\\n" + "=" * 60)
    print("3. СТАТИСТИКА И ПРОДАЖИ ПО ДНЯМ")
    print("=" * 60)
    print(f"Средняя цена: {mean_price:,.2f} ₸")
    print(f"Медианная цена: {median_price:,.2f} ₸")
    print(f"День максимальной выручки: {max_day.date()} — {max_revenue:,} ₸")
    print(f"День минимальной выручки: {min_day.date()} — {min_revenue:,} ₸")
    print(f"Больше всего единиц продано: {max_quantity_day.date()} — {int(daily_quantity.max())} шт.")

    # День 2 charts are regenerated from the current database.
    product_revenue = df.groupby("product")["revenue"].sum().sort_values(ascending=False)
    category_revenue = df.groupby("category")["revenue"].sum().sort_values(ascending=False)
    product_quantity = df.groupby("product")["quantity"].sum().sort_values(ascending=False)

    plt.figure(figsize=(12, 6))
    product_revenue.sort_values().plot(kind="barh")
    plt.title("Выручка по товарам")
    plt.xlabel("Выручка, тенге")
    plt.ylabel("Товар")
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "revenue_by_product.png", dpi=150)
    plt.close()

    plt.figure(figsize=(8, 8))
    category_revenue.plot(kind="pie", autopct="%1.1f%%", startangle=90)
    plt.title("Распределение выручки по категориям")
    plt.ylabel("")
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "revenue_by_category.png", dpi=150)
    plt.close()

    plt.figure(figsize=(12, 6))
    product_quantity.sort_values().plot(kind="barh")
    plt.title("Количество проданных товаров")
    plt.xlabel("Количество, шт.")
    plt.ylabel("Товар")
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "quantity_by_product.png", dpi=150)
    plt.close()

    # Day 3 chart 1: revenue by date.
    plt.figure(figsize=(10, 5))
    daily_revenue.plot(kind="line", marker="o")
    plt.title("Динамика выручки по датам")
    plt.xlabel("Дата продажи")
    plt.ylabel("Выручка, тенге")
    plt.xticks(rotation=45)
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "daily_revenue.png", dpi=150)
    plt.close()

    # Day 3 chart 2: quantity by date.
    plt.figure(figsize=(10, 5))
    daily_quantity.plot(kind="bar")
    plt.title("Количество проданных товаров по дням")
    plt.xlabel("Дата продажи")
    plt.ylabel("Количество, шт.")
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "daily_quantity.png", dpi=150)
    plt.close()

    # Five evidence-based findings.
    top_product = product_revenue.index[0]
    top_category = category_revenue.index[0]
    top_category_share = category_revenue.iloc[0] / category_revenue.sum() * 100
    total_revenue = int(df["revenue"].sum())
    total_quantity = int(df["quantity"].sum())

    findings = [
        f"В базе находится {len(df)} записей о продажах; пропусков в таблице: {int(missing.sum())}.",
        f"Найдено повторяющихся продаж без учёта ID: {duplicate_count}; автоматически они не удалялись.",
        f"Средняя цена ({mean_price:,.2f} ₸) и медиана ({median_price:,.2f} ₸) показывают типичный уровень цен; медиана менее чувствительна к экстремальным значениям.",
        f"Тестовая цена 15 000 000 ₸ подняла среднее с {mean_before:,.2f} до {mean_after:,.2f} ₸, тогда как медиана изменилась с {median_before:,.2f} до {median_after:,.2f} ₸.",
        f"Максимальная дневная выручка была {max_day.date()} ({max_revenue:,} ₸), минимальная — {min_day.date()} ({min_revenue:,} ₸).",
        f"Самый доходный товар — «{top_product}», а лидирующая категория — «{top_category}» ({top_category_share:.1f}% выручки).",
        f"Всего получено {total_revenue:,} ₸ выручки и продано {total_quantity} единиц товара."
    ]

    print("\\n" + "=" * 60)
    print("4. АНАЛИТИЧЕСКИЕ ВЫВОДЫ")
    print("=" * 60)
    for number, finding in enumerate(findings[:5], start=1):
        print(f"{number}. {finding}")

    report = [
        "# День 3 — Отчёт по качеству данных и аналитике продаж",
        "",
        "## Проверка качества",
        f"- Количество записей: **{len(df)}**.",
        f"- Общее количество пропусков: **{int(missing.sum())}**.",
        f"- Дубликаты по полям товара, категории, цене, количеству и дате (без ID): **{duplicate_count}**.",
        "- Автоматическое удаление совпадающих продаж не выполнялось: одинаковые продажи могут быть реальными.",
        "",
        "## Статистические показатели",
        f"- Средняя цена: **{mean_price:,.2f} ₸**.",
        f"- Медианная цена: **{median_price:,.2f} ₸**.",
        f"- Общая выручка: **{total_revenue:,} ₸**.",
        f"- Всего продано единиц: **{total_quantity}**.",
        "",
        "## Эксперимент с выбросом",
        "Для проверки использовалась временная тестовая продажа с ценой **15 000 000 ₸**. "
        "Она добавлялась внутри транзакции, после сравнения показателей транзакция была отменена (`ROLLBACK`). "
        "Поэтому тестовая запись не осталась в `shop.db`.",
        f"- Среднее до теста: **{mean_before:,.2f} ₸**.",
        f"- Среднее после теста: **{mean_after:,.2f} ₸**.",
        f"- Медиана до теста: **{median_before:,.2f} ₸**.",
        f"- Медиана после теста: **{median_after:,.2f} ₸**.",
        "Необычно большая цена может сильно увеличить среднее и исказить представление о типичной цене. "
        "Медиана обычно устойчивее к единичным экстремальным значениям.",
        "",
        "## Анализ по датам",
        f"- Максимальная выручка: **{max_day.date()} — {max_revenue:,} ₸**.",
        f"- Минимальная выручка: **{min_day.date()} — {min_revenue:,} ₸**.",
        f"- Больше всего единиц продано: **{max_quantity_day.date()} — {int(daily_quantity.max())} шт.**.",
        "",
        "## Аналитические выводы",
    ] + [f"{i}. {item}" for i, item in enumerate(findings[:5], start=1)] + [
        "",
        "## Графики",
        "- `charts/daily_revenue.png` — динамика выручки по датам.",
        "- `charts/daily_quantity.png` — количество проданных товаров по дням.",
        "- Также обновляются три графика второго дня в папке `charts/`.",
        "",
        "## Воспроизводимость",
        "Отчёт и графики пересчитываются из актуальных данных SQLite при каждом запуске `analysis.py`."
    ]
    (BASE_DIR / "day3_report.md").write_text("\\n".join(report), encoding="utf-8")

    print("\\nОтчёт сохранён: day3_report.md")
    print("Графики сохранены в папке charts/.")


if __name__ == "__main__":
    main()
