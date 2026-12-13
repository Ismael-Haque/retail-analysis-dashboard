import pandas as pd
import plotly.express as px
from dash import Dash, Input, Output, State, dcc, html, dash_table, no_update
import dash_bootstrap_components as dbc
import requests

from .analytics import get_filtered_data, kpis, monthly_sales_chart, category_chart, region_chart, product_chart
from .config import PARQUET_PATH
from .data import load_data

NAV_ITEMS = [
    ("Overview", "overview"),
    ("Sales Trends", "trends"),
    ("Product Analysis", "products"),
    ("Regional Analysis", "regions"),
    ("Ask the Data", "llm"),
]

def money(value):
    return f"${value:,.2f}"

def create_dash_app(server):
    app = Dash(__name__, server=server, url_base_pathname="/", external_stylesheets=[dbc.themes.FLATLY],
               suppress_callback_exceptions=True, title="Retail Analytics")

    df = load_data()
    min_date, max_date = df["order_date"].min().date(), df["order_date"].max().date()

    navbar = dbc.Navbar(
        dbc.Container([
            dbc.NavbarBrand("Retail Insights", href="/", className="fw-bold"),
            dbc.Nav([
                dbc.NavLink(label, href=f"/{page}", active="exact")
                for label, page in NAV_ITEMS
            ], navbar=True, className="ms-auto flex-wrap"),
        ], fluid=True),
        color="dark", dark=True, className="mb-4"
    )

    sidebar = dbc.Card([
        dbc.CardHeader("Dashboard filters", className="fw-bold"),
        dbc.CardBody([
            dbc.Label("Date range"),
            dcc.DatePickerRange(id="date-filter", min_date_allowed=min_date, max_date_allowed=max_date,
                                start_date=min_date, end_date=max_date, display_format="YYYY-MM-DD",
                                className="mb-3"),
            dbc.Label("Region"),
            dcc.Dropdown(id="region-filter", options=[{"label": x, "value": x} for x in sorted(df.region.unique())],
                         value=sorted(df.region.unique()), multi=True, className="mb-3"),
            dbc.Label("Category"),
            dcc.Dropdown(id="category-filter", options=[{"label": x, "value": x} for x in sorted(df.category.unique())],
                         value=sorted(df.category.unique()), multi=True, className="mb-3"),
            dbc.Button("Apply filters", id="apply-filters", color="primary", className="w-100"),
            html.Div(id="filter-status", className="small text-muted mt-2"),
        ])
    ], className="h-100")

    content = html.Div(id="page-content")
    app.layout = html.Div([
        dcc.Location(id="url"),
        navbar,
        dbc.Container([
            dbc.Row([
                dbc.Col(sidebar, md=3, className="mb-3"),
                dbc.Col(content, md=9),
            ], className="g-3")
        ], fluid=True, className="pb-4"),
        dcc.Store(id="active-filters", data={}),
    ])

    def filter_payload(start, end, regions, categories):
        return {"start_date": start, "end_date": end, "region": regions or [], "category": categories or []}

    @app.callback(
        Output("active-filters", "data"),
        Output("filter-status", "children"),
        Input("apply-filters", "n_clicks"),
        State("date-filter", "start_date"), State("date-filter", "end_date"),
        State("region-filter", "value"), State("category-filter", "value"),
        prevent_initial_call=True,
    )
    def apply_filters(_, start, end, regions, categories):
        return filter_payload(start, end, regions, categories), "Filters applied."

    @app.callback(Output("page-content", "children"), Input("url", "pathname"),
                  Input("active-filters", "data"))
    def render_page(pathname, filters):
        filters = filters or {}
        page = (pathname or "/").strip("/").lower() or "overview"
        data = get_filtered_data(filters)
        if page not in {x[1] for x in NAV_ITEMS}:
            page = "overview"

        if page == "llm":
            return dbc.Card([
                dbc.CardHeader("Ask the Data", className="fw-bold"),
                dbc.CardBody([
                    html.P("Describe the analysis you want in plain English. The local model will create a validated analysis plan."),
                    dbc.Label("Your question"),
                    dbc.Textarea(id="llm-question", placeholder="e.g. Show monthly sales by region",
                                 rows=3, className="mb-3"),
                    dbc.Button("Generate analysis", id="run-llm", color="primary"),
                    dbc.Spinner(html.Div(id="llm-output", className="mt-4")),
                ])
            ])
        if page == "trends":
            return html.Div([html.H3("Sales Trends"), dcc.Graph(figure=monthly_sales_chart(data)),
                             dcc.Graph(figure=px.area(data.groupby(data.order_date.dt.to_period("M").astype(str), as_index=False)
                                                     .sales.sum(), x="order_date", y="sales",
                                                     title="Revenue over time").update_xaxes(title="Month"))])
        if page == "products":
            return html.Div([html.H3("Product Analysis"), dcc.Graph(figure=category_chart(data)),
                             dcc.Graph(figure=product_chart(data))])
        if page == "regions":
            return html.Div([html.H3("Regional Analysis"), dcc.Graph(figure=region_chart(data)),
                             dcc.Graph(figure=px.box(data, x="region", y="profit", color="region",
                                                     title="Profit distribution by region"))])

        metrics = kpis(data)
        cards = [
            ("Total Revenue", money(metrics["sales"])),
            ("Total Profit", money(metrics["profit"])),
            ("Unique Orders", f'{metrics["orders"]:,}'),
            ("Units Sold", f'{metrics["units"]:,}'),
            ("Average Order Value", money(metrics["aov"])),
        ]
        return html.Div([
            html.H3("Retail Performance Overview", className="mb-3"),
            dbc.Row([dbc.Col(dbc.Card(dbc.CardBody([
                html.Div(label, className="text-muted small"),
                html.H4(value, className="mt-2 mb-0")
            ]), className="shadow-sm"), xs=12, sm=6, lg=4, className="mb-3") for label, value in cards]),
            dbc.Row([
                dbc.Col(dcc.Graph(figure=monthly_sales_chart(data)), lg=7),
                dbc.Col(dcc.Graph(figure=category_chart(data)), lg=5),
            ]),
            dbc.Row([
                dbc.Col(dcc.Graph(figure=region_chart(data)), lg=6),
                dbc.Col(dcc.Graph(figure=product_chart(data)), lg=6),
            ]),
            html.H5("Recent order lines"),
            dash_table.DataTable(
                data=data.sort_values("order_date", ascending=False).head(12).to_dict("records"),
                columns=[{"name": c.replace("_", " ").title(), "id": c} for c in
                         ["order_date", "order_id", "region", "category", "product_name", "quantity", "sales", "profit"]],
                page_size=8, style_table={"overflowX": "auto"},
                style_cell={"textAlign": "left", "padding": "8px"},
                style_header={"fontWeight": "bold", "backgroundColor": "#f1f3f5"},
            )
        ])

    @app.callback(Output("llm-output", "children"),
                  Input("run-llm", "n_clicks"),
                  State("llm-question", "value"),
                  State("active-filters", "data"),
                  prevent_initial_call=True)
    def run_llm(_, question, filters):
        if not question or not question.strip():
            return dbc.Alert("Enter a question first.", color="warning")
        try:
            response = requests.post(
                "http://127.0.0.1:8050/api/llm-analysis",
                json={"question": question.strip(), "filters": filters or {}},
                timeout=120,
            )
            payload = response.json()
            if response.status_code != 200:
                return dbc.Alert(payload.get("error", "Analysis failed."), color="danger")
            table = dash_table.DataTable(
                data=payload["table"],
                columns=[{"name": c.replace("_", " ").title(), "id": c} for c in payload["table"][0].keys()],
                page_size=15, style_table={"overflowX": "auto"},
                style_cell={"padding": "8px", "textAlign": "left"},
            )
            return html.Div([
                dbc.Alert(payload["plan"]["explanation"], color="info"),
                dcc.Graph(figure=payload["figure"]),
                html.H5("Result data"), table,
                html.Details([html.Summary("View generated analysis plan"),
                              html.Pre(str(payload["plan"]))], className="mt-3"),
            ])
        except requests.RequestException:
            return dbc.Alert("Could not reach the local analytics API. Is the application running?", color="danger")
        except Exception as exc:
            return dbc.Alert(f"Could not display the analysis: {exc}", color="danger")

    return app
