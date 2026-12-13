from pathlib import Path
import numpy as np
import pandas as pd

from .config import PARQUET_PATH

CATEGORIES = {
    "Technology": ["Phones", "Laptops", "Accessories"],
    "Furniture": ["Chairs", "Tables", "Bookcases"],
    "Office Supplies": ["Paper", "Binders", "Storage"],
}
PRODUCTS = {
    "Phones": ["Nova X", "Pixelate Pro", "Orion Mini"],
    "Laptops": ["WorkBook 14", "Creator 16", "AirLite 13"],
    "Accessories": ["USB-C Hub", "Wireless Mouse", "Keyboard"],
    "Chairs": ["Ergo Chair", "Task Chair", "Lounge Chair"],
    "Tables": ["Standing Desk", "Meeting Table", "Side Table"],
    "Bookcases": ["Oak Shelf", "Modular Shelf", "Compact Case"],
    "Paper": ["Copy Paper", "Premium Paper", "Notepad"],
    "Binders": ["Ring Binder", "Presentation Folder", "Document Wallet"],
    "Storage": ["Desk Organizer", "Storage Box", "Filing Cabinet"],
}

def generate_dataset(n_rows: int = 5000, seed: int = 42) -> pd.DataFrame:
    """Create a deterministic, realistic-looking synthetic retail order-line dataset."""
    rng = np.random.default_rng(seed)
    dates = pd.to_datetime(rng.choice(pd.date_range("2023-01-01", "2025-12-31"), n_rows))
    regions = rng.choice(["North", "South", "East", "West", "Central"], n_rows)
    segments = rng.choice(["Consumer", "Corporate", "Home Office"], n_rows, p=[.55, .28, .17])
    subcats = list(PRODUCTS)
    sub_category = rng.choice(subcats, n_rows)
    category = [next(k for k, v in CATEGORIES.items() if s in v) for s in sub_category]
    product_names = [rng.choice(PRODUCTS[s]) for s in sub_category]
    quantity = rng.integers(1, 11, n_rows)
    base_price = rng.uniform(8, 450, n_rows)
    discount = rng.choice([0, .05, .10, .15, .20, .30], n_rows,
                          p=[.30, .10, .20, .15, .15, .10])
    sales = np.round(base_price * quantity * (1 - discount), 2)
    cost_rate = rng.uniform(.55, .88, n_rows) + discount * .35
    profit = np.round(sales * (1 - cost_rate), 2)
    order_ids = [f"ORD-{x:06d}" for x in rng.integers(1, 1801, n_rows)]
    customer_ids = [f"CUS-{x:05d}" for x in rng.integers(1, 901, n_rows)]
    ship_mode = rng.choice(["Standard", "Second Class", "First Class", "Same Day"],
                           n_rows, p=[.52, .25, .18, .05])
    df = pd.DataFrame({
        "order_date": dates, "order_id": order_ids, "customer_id": customer_ids,
        "region": regions, "segment": segments, "category": category,
        "sub_category": sub_category, "product_name": product_names,
        "ship_mode": ship_mode, "quantity": quantity, "discount": discount,
        "sales": sales, "profit": profit,
    })
    return df.sort_values("order_date").reset_index(drop=True)

def ensure_dataset(path: Path = PARQUET_PATH) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        generate_dataset().to_parquet(path, engine="pyarrow", index=False)
    return path

def load_data() -> pd.DataFrame:
    path = ensure_dataset()
    df = pd.read_parquet(path, engine="pyarrow")
    df["order_date"] = pd.to_datetime(df["order_date"])
    return df
