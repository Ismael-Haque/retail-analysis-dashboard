# Retail Analytics Dashboard

An interactive retail sales analytics application built with **Dash, Plotly, Pandas, PyArrow, Flask and LM Studio**. It provides conventional dashboard analysis with filters and a natural-language analytics workspace powered by a locally hosted LLM.

## Features

- Overview KPIs: revenue, profit, orders, units sold and average order value.
- Sales trends over time.
- Category, product and regional performance.
- Shared date, region and category filters.
- LLM-powered analysis: ask questions in plain English and receive a chart, result table and short explanation.
- Local Parquet storage, generated reproducibly from a seed dataset.
- Safe LLM integration: the model returns a constrained JSON plan; the server validates it and performs the Pandas aggregation. **Model-generated Python is never executed.**

## Technology

- Dash and Dash Bootstrap Components for the UI
- Plotly Express for charts
- Flask for the web server and JSON API
- Pandas for data analysis
- PyArrow for Parquet
- LM Studio's OpenAI-compatible local API
- `uv` for Python environment and dependency management

## Project structure

```text
retail-analytics-dashboard/
├── app.py                    # Application entry point
├── pyproject.toml             # Project metadata and dependencies
├── .env.example               # LM Studio configuration template
├── .gitignore
├── README.md
├── data/
│   └── .gitkeep               # Generated Parquet file is not committed
└── src/
    └── retail_dashboard/
        ├── __init__.py
        ├── config.py          # Environment configuration
        ├── data.py            # Dataset generation and loading
        ├── analytics.py       # Pandas aggregations and chart building
        ├── llm.py             # LLM prompt, parsing and validation
        ├── api.py             # Flask API routes
        └── layout.py          # Dash layout and callbacks
```

## Requirements

- Python 3.10 or newer
- [uv](https://docs.astral.sh/uv/)
- [LM Studio](https://lmstudio.ai/) for natural-language analytics (optional for the regular dashboard)

## 1. Create the environment

Install `uv` if it is not already installed.

Windows PowerShell:

```powershell
irm https://astral.sh/uv/install.ps1 | iex
```

macOS / Linux:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Clone or download this project, then enter its directory:

```bash
cd retail-analytics-dashboard
```

Create a virtual environment and install dependencies:

```bash
uv sync
```

`uv sync` creates `.venv` and installs the dependencies from `pyproject.toml` and `uv.lock` (if present). To activate it manually:

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

macOS / Linux:

```bash
source .venv/bin/activate
```

You can also run commands without activating the environment by prefixing them with `uv run`.

## 2. Generate the dataset

The application automatically generates the dataset on first startup if `data/retail_sales.parquet` does not exist.

To generate it manually:

```bash
uv run python -c "from src.retail_dashboard.data import ensure_dataset; ensure_dataset()"
```

The generated data contains order dates, order and customer identifiers, product details, region, sales, quantity, discount and profit. The seed is fixed, so the generated dataset is reproducible.

The application reads the Parquet file using Pandas with the PyArrow engine.

## 3. Configure LM Studio

The conventional dashboard works without LM Studio. The natural-language analytics feature requires a local model server.

1. Install and open LM Studio.
2. Download a chat/instruct model that fits your machine's available RAM/VRAM.
3. Load the model.
4. Open the **Developer** tab.
5. Start the local server. The default address is `http://localhost:1234`.
6. Confirm that the model is available at `http://localhost:1234/v1/models`.

Copy the environment template:

Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

macOS / Linux:

```bash
cp .env.example .env
```

Edit `.env` and set the model identifier returned by LM Studio. For example:

```env
LM_STUDIO_BASE_URL=http://localhost:1234/v1
LM_STUDIO_API_KEY=lm-studio
LM_STUDIO_MODEL=your-loaded-model-id
```

The API key is a placeholder for local LM Studio setups that do not enforce authentication. Do not expose the local model server to an untrusted network.

## 4. Run the application

```bash
uv run python app.py
```

Open:

```text
http://127.0.0.1:8050
```

The Flask API is available on the same server:

- `GET /api/health` — application health
- `GET /api/filters` — available filter values
- `POST /api/llm-analysis` — natural-language analytics

Example API request:

```bash
curl -X POST http://127.0.0.1:8050/api/llm-analysis \
  -H "Content-Type: application/json" \
  -d '{"question":"Show monthly sales by region","filters":{}}'
```

## 5. Using the dashboard

### Standard analytics

Use the navbar to move between Overview, Sales Trends, Product Analysis, and Regional Analysis. The date, region and category filters are shared across the dashboard. Use **Apply filters** to refresh the views.

### Natural-language analytics

Open **Ask the Data** and enter questions such as:

- "Show monthly sales by region."
- "Which product categories generate the most profit?"
- "Compare average profit across regions."
- "Show the top 10 products by revenue."
- "Which month had the highest sales?"

The model translates the question into a JSON plan with a metric, grouping dimension, aggregation and chart type. The backend checks the plan against an allowlist, applies the active filters and computes the result with Pandas.

If LM Studio is not running or the configured model is unavailable, the regular dashboard continues to work and the LLM page displays an actionable error.

## API plan constraints

The LLM is allowed to select only:

- Metrics: `sales`, `profit`, `quantity`, `order_id`, `customer_id`, `discount`
- Dimensions: `month`, `region`, `category`, `sub_category`, `product_name`, `segment`, `ship_mode`
- Aggregations: `sum`, `mean`, `count`, `nunique`
- Chart types: `bar`, `line`, `pie`, `scatter`

The backend validates every field before processing. Unsupported or malformed plans are rejected. The app does not use `eval`, `exec`, or model-generated source code.

## Development notes

- The default server binds to `127.0.0.1`, keeping it local to your machine.
- The dataset is synthetic and intended for learning, prototyping and portfolio demonstration. Do not present it as actual company sales data.
- For a production deployment, add authentication, request limits, structured logging, CSRF protections where relevant, and stricter network controls.
- For larger datasets, consider loading selected columns and date partitions from Parquet rather than loading the full file into memory.
- The LLM's interpretation may be imperfect. Review the generated chart and result table before drawing business conclusions.

## Troubleshooting

**`Connection refused` on the LLM page**

Make sure the model is loaded and the LM Studio local server is running. Check `LM_STUDIO_BASE_URL`.

**Model not found**

Check the exact model identifier from `http://localhost:1234/v1/models` and update `LM_STUDIO_MODEL`.

**No Parquet file**

Run the manual dataset-generation command or restart the application; it creates the file automatically.

**Port 8050 is already in use**

Change the port in `app.py` or stop the other process using that port.

## License

This project is provided as an educational starter project. Add a license file if you intend to distribute it under a specific open-source license.
