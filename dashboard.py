import sqlite3
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

# Keep the database next to this file so the app works from any terminal location.
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "shop.db"

st.set_page_config(
    page_title="Аналитика интернет-магазина",
    page_icon="📊",
    layout="wide",
)

st.title("📊 Аналитика интернет-магазина")
st.caption("Интерактивный анализ продаж на основе SQLite, Pandas и Plotly")

@st.cache_data
def load_sales(db_path: str, modified_time: float) -> pd.DataFrame:
    """Load sales from SQLite. The modification time refreshes the cache if DB changes."""
    with sqlite3.connect(db_path) as connection:
        data = pd.read_sql_query(
            """
            SELECT id, product, category, price, quantity, sale_date
            FROM sales
            ORDER BY sale_date, id
            """,
            connection,
        )
    data["sale_date"] = pd.to_datetime(data["sale_date"], errors="coerce")
    data["price"] = pd.to_numeric(data["price"], errors="coerce")
    data["quantity"] = pd.to_numeric(data["quantity"], errors="coerce")
    data["revenue"] = data["price"] * data["quantity"]
    return data


if not DB_PATH.exists():
    st.error(f"Файл базы данных не найден: {DB_PATH.name}")
    st.info("Положите shop.db в ту же папку, что и dashboard.py.")
    st.stop()

try:
    sales = load_sales(str(DB_PATH), DB_PATH.stat().st_mtime)
except (sqlite3.Error, pd.errors.DatabaseError, KeyError) as error:
    st.error(f"Не удалось прочитать базу данных: {error}")
    st.stop()

if sales.empty:
    st.warning("В базе данных пока нет записей о продажах.")
    st.stop()

# Sidebar filters
st.sidebar.header("🔎 Фильтры")

all_categories = sorted(sales["category"].dropna().unique().tolist())
selected_categories = st.sidebar.multiselect(
    "Категории",
    options=all_categories,
    default=all_categories,
    help="Можно выбрать одну, несколько или снять все отметки.",
)

category_rows = sales[sales["category"].isin(selected_categories)]
available_products = sorted(category_rows["product"].dropna().unique().tolist())
selected_products = st.sidebar.multiselect(
    "Товары",
    options=available_products,
    default=available_products,
    help="Список товаров зависит от выбранных категорий.",
)

valid_dates = sales["sale_date"].dropna()
if not valid_dates.empty:
    min_date = valid_dates.min().date()
    max_date = valid_dates.max().date()
    selected_dates = st.sidebar.date_input(
        "Период",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
    )
else:
    selected_dates = ()

filtered = sales[
    sales["category"].isin(selected_categories)
    & sales["product"].isin(selected_products)
].copy()

if isinstance(selected_dates, (tuple, list)) and len(selected_dates) == 2:
    start_date, end_date = selected_dates
    filtered = filtered[
        filtered["sale_date"].dt.date.between(start_date, end_date)
    ]

st.sidebar.divider()
st.sidebar.caption(f"Записей в исходной базе: {len(sales)}")

st.subheader("Ключевые показатели")
metric_cols = st.columns(4)
total_revenue = filtered["revenue"].sum()
total_quantity = filtered["quantity"].sum()
records_count = len(filtered)
average_price = filtered["price"].mean()

metric_cols[0].metric("Общая выручка", f"{total_revenue:,.0f} ₸")
metric_cols[1].metric("Продано единиц", f"{total_quantity:,.0f}")
metric_cols[2].metric("Записей о продажах", f"{records_count:,}")
metric_cols[3].metric(
    "Средняя цена товара",
    f"{average_price:,.0f} ₸" if pd.notna(average_price) else "—",
)

st.divider()

if filtered.empty:
    st.warning("По выбранным фильтрам данных нет. Измените категории, товары или период.")
    st.info("Снимите часть фильтров слева, чтобы снова увидеть аналитику.")
else:
    # Interactive chart 1: revenue by product
    left, right = st.columns(2)

    with left:
        st.subheader("Выручка по товарам")
        product_revenue = (
            filtered.groupby("product", as_index=False)["revenue"]
            .sum()
            .sort_values("revenue", ascending=False)
        )
        fig_products = px.bar(
            product_revenue,
            x="product",
            y="revenue",
            color="product",
            title="Выручка по каждому товару",
            labels={"product": "Товар", "revenue": "Выручка, ₸", "color": "Товар"},
            text_auto=",.0f",
        )
        fig_products.update_layout(showlegend=False, xaxis_tickangle=-25)
        st.plotly_chart(fig_products, use_container_width=True)

    # Interactive chart 2: category share
    with right:
        st.subheader("Доля выручки по категориям")
        category_revenue = (
            filtered.groupby("category", as_index=False)["revenue"].sum()
        )
        fig_categories = px.pie(
            category_revenue,
            names="category",
            values="revenue",
            title="Распределение выручки по категориям",
            hole=0.35,
        )
        fig_categories.update_traces(
            textposition="inside",
            textinfo="percent+label",
            hovertemplate="%{label}<br>Выручка: %{value:,.0f} ₸<br>Доля: %{percent}<extra></extra>",
        )
        st.plotly_chart(fig_categories, use_container_width=True)

    # Interactive chart 3: revenue over time
    st.subheader("Динамика выручки по датам")
    daily_revenue = (
        filtered.dropna(subset=["sale_date"])
        .groupby("sale_date", as_index=False)["revenue"]
        .sum()
        .sort_values("sale_date")
    )
    if daily_revenue.empty:
        st.info("Для выбранных записей нет корректных дат.")
    else:
        fig_daily = px.line(
            daily_revenue,
            x="sale_date",
            y="revenue",
            markers=True,
            title="Ежедневная выручка",
            labels={"sale_date": "Дата", "revenue": "Выручка, ₸"},
        )
        fig_daily.update_traces(
            hovertemplate="Дата: %{x|%d.%m.%Y}<br>Выручка: %{y:,.0f} ₸<extra></extra>"
        )
        st.plotly_chart(fig_daily, use_container_width=True)

st.divider()
st.subheader("Таблица продаж")
if filtered.empty:
    st.info("Таблица пуста: нет строк, соответствующих фильтрам.")
else:
    display_data = filtered.copy()
    display_data["sale_date"] = display_data["sale_date"].dt.strftime("%d.%m.%Y")
    display_data = display_data.rename(
        columns={
            "id": "ID",
            "product": "Товар",
            "category": "Категория",
            "price": "Цена, ₸",
            "quantity": "Количество",
            "sale_date": "Дата",
            "revenue": "Выручка, ₸",
        }
    )
    st.dataframe(display_data, use_container_width=True, hide_index=True)

    csv_data = filtered.copy()
    csv_data["sale_date"] = csv_data["sale_date"].dt.strftime("%Y-%m-%d")
    csv_bytes = csv_data.to_csv(index=False).encode("utf-8-sig")
    st.download_button(
        label="⬇️ Скачать отфильтрованные данные в CSV",
        data=csv_bytes,
        file_name="sales_report.csv",
        mime="text/csv",
    )

st.caption("Источник данных: shop.db · Все показатели и графики пересчитываются при изменении фильтров.")
