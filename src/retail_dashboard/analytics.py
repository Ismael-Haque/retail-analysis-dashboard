import pandas as pd
import plotly.express as px

from .data import load_data

def filter_data(df: pd.DataFrame, filters: dict | None = None) -> pd.DataFrame:
    filters = filters or {}
    result = df.copy()
    start, end = filters.get("start_date"), filters.get("end_date")
    if start:
        result = result[result["order_date"] >= pd.to_datetime(start)]
    if end:
        result = result[result["order_date"] < pd.to_datetime(end) + pd.Timedelta(days=1)]
    for column in ("region", "category"):
        values = filters.get(column)
        if values:
            result = result[result[column].isin(values)]
    return result

def get_filtered_data(filters=None):
    return filter_data(load_data(), filters)

def kpis(df):
    return {
        "sales": df["sales"].sum(),
        "profit": df["profit"].sum(),
        "orders": df["order_id"].nunique(),
        "units": int(df["quantity"].sum()),
        "aov": df.groupby("order_id")["sales"].sum().mean() if not df.empty else 0,
    }

def monthly_sales_chart(df):
    if df.empty:
        return px.line(title="No data for selected filters")
    data = df.assign(month=df["order_date"].dt.to_period("M").dt.to_timestamp())
    grouped = data.groupby("month", as_index=False)["sales"].sum()
    return px.line(grouped, x="month", y="sales", markers=True, title="Monthly Revenue")

def category_chart(df, metric="sales"):
    grouped = df.groupby("category", as_index=False)[metric].sum().sort_values(metric, ascending=False)
    return px.bar(grouped, x="category", y=metric, title=f"{metric.title()} by Category")

def region_chart(df, metric="profit"):
    grouped = df.groupby("region", as_index=False)[metric].sum().sort_values(metric, ascending=False)
    return px.bar(grouped, x="region", y=metric, color="region", title=f"{metric.title()} by Region")

def product_chart(df):
    grouped = (df.groupby("product_name", as_index=False)["sales"].sum()
               .nlargest(10, "sales").sort_values("sales"))
    return px.bar(grouped, x="sales", y="product_name", orientation="h",
                  title="Top 10 Products by Revenue")
