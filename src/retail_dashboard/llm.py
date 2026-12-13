import json
import re
from openai import OpenAI

from .config import LM_STUDIO_API_KEY, LM_STUDIO_BASE_URL, LM_STUDIO_MODEL
from .analytics import filter_data
from .data import load_data

ALLOWED_METRICS = {"sales", "profit", "quantity", "order_id", "customer_id", "discount"}
ALLOWED_DIMENSIONS = {"month", "region", "category", "sub_category", "product_name", "segment", "ship_mode"}
ALLOWED_AGGS = {"sum", "mean", "count", "nunique"}
ALLOWED_CHARTS = {"bar", "line", "pie", "scatter"}

SYSTEM_PROMPT = """
You are an analytics query planner for a retail dataset. Convert the user's request into
one JSON object only, with keys: metric, dimension, aggregation, chart_type, title, explanation.
Allowed metric values: sales, profit, quantity, order_id, customer_id, discount.
Allowed dimension values: month, region, category, sub_category, product_name, segment, ship_mode.
Allowed aggregation values: sum, mean, count, nunique.
Allowed chart_type values: bar, line, pie, scatter.
Use month for monthly trends. Use sum for total sales/profit/quantity, mean for averages,
count for number of rows, and nunique for unique orders/customers.
For top/bottom requests still choose the relevant dimension and metric; the application
will show up to 15 groups. Do not add filters or SQL or Python. Return valid JSON only.
"""

def create_plan(question: str) -> dict:
    client = OpenAI(base_url=LM_STUDIO_BASE_URL, api_key=LM_STUDIO_API_KEY, timeout=90)
    response = client.chat.completions.create(
        model=LM_STUDIO_MODEL,
        temperature=0.1,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": question},
        ],
    )
    content = response.choices[0].message.content or ""
    content = re.sub(r"^```(?:json)?\s*|\s*```$", "", content.strip(), flags=re.I)
    plan = json.loads(content)
    validate_plan(plan)
    return plan

def validate_plan(plan: dict):
    required = {"metric", "dimension", "aggregation", "chart_type", "title", "explanation"}
    if not isinstance(plan, dict) or not required.issubset(plan):
        raise ValueError("The model returned an incomplete analysis plan.")
    if plan["metric"] not in ALLOWED_METRICS:
        raise ValueError("Unsupported metric returned by the model.")
    if plan["dimension"] not in ALLOWED_DIMENSIONS:
        raise ValueError("Unsupported grouping dimension returned by the model.")
    if plan["aggregation"] not in ALLOWED_AGGS:
        raise ValueError("Unsupported aggregation returned by the model.")
    if plan["chart_type"] not in ALLOWED_CHARTS:
        raise ValueError("Unsupported chart type returned by the model.")

def execute_plan(plan: dict, filters: dict | None = None):
    validate_plan(plan)
    df = filter_data(load_data(), filters)
    metric, dimension, agg = plan["metric"], plan["dimension"], plan["aggregation"]
    if dimension == "month":
        df = df.copy()
        df["month"] = df["order_date"].dt.to_period("M").astype(str)
    if df.empty:
        raise ValueError("No records match the selected filters.")
    grouped = df.groupby(dimension)[metric]
    if agg == "sum":
        result = grouped.sum()
    elif agg == "mean":
        result = grouped.mean()
    elif agg == "count":
        result = grouped.count()
    else:
        result = grouped.nunique()
    result = result.sort_values(ascending=False).head(15).reset_index()
    result.columns = [dimension, "value"]
    if plan["chart_type"] == "line":
        fig = px_line(result, dimension, plan["title"])
    elif plan["chart_type"] == "pie":
        fig = px_pie(result, dimension, plan["title"])
    elif plan["chart_type"] == "scatter":
        fig = px_scatter(result, dimension, plan["title"])
    else:
        fig = px_bar(result, dimension, plan["title"])
    return {
        "plan": plan,
        "figure": json.loads(fig.to_json()),
        "table": json.loads(result.to_json(orient="records"))
    }

def px_bar(df, x, title):
    import plotly.express as px
    return px.bar(df, x=x, y="value", title=title)

def px_line(df, x, title):
    import plotly.express as px
    return px.line(df.sort_values(x), x=x, y="value", markers=True, title=title)

def px_pie(df, x, title):
    import plotly.express as px
    return px.pie(df, names=x, values="value", title=title)

def px_scatter(df, x, title):
    import plotly.express as px
    return px.scatter(df, x=x, y="value", title=title)
