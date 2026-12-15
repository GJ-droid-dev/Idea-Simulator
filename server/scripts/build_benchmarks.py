"""
Builds compact, real-world empirical Parquet benchmarks for VentureSim from:
1. Olist Brazilian E-Commerce Public Dataset (~100k real orders)
2. UCI ML Repository: Online Retail Dataset (541k real transactions)
3. NYU Stern (Aswath Damodaran) Industry Gross Margin Dataset

Usage:
    python server/scripts/build_benchmarks.py
"""

from __future__ import annotations

import io
import zipfile
from pathlib import Path
from typing import Dict

import duckdb
import httpx
import pandas as pd

OUT_DIR = Path(__file__).resolve().parents[1] / "app" / "data" / "benchmarks"

OLIST_URLS = {
    "orders": "https://raw.githubusercontent.com/olist/work-at-olist-data/master/datasets/olist_orders_dataset.csv",
    "items": "https://raw.githubusercontent.com/olist/work-at-olist-data/master/datasets/olist_order_items_dataset.csv",
    "products": "https://raw.githubusercontent.com/olist/work-at-olist-data/master/datasets/olist_products_dataset.csv",
    "translations": "https://raw.githubusercontent.com/olist/work-at-olist-data/master/datasets/product_category_name_translation.csv",
}
UCI_URL = "https://archive.ics.uci.edu/static/public/352/online+retail.zip"
DAMODARAN_MARGIN_URL = "https://pages.stern.nyu.edu/~adamodar/New_Home_Page/datafile/margin.html"

# Maps Olist English category names to VentureSim canonical categories
OLIST_CATEGORY_MAP: Dict[str, str] = {
    "fashion_bags_accessories": "Apparel",
    "fashion_male_clothing": "Apparel",
    "fashion_female_clothing": "Apparel",
    "fashion_shoes": "Apparel",
    "fashion_underwear_beach": "Apparel",
    "fashion_sport": "Apparel",
    "luggage_accessories": "Apparel",
    "watches_gifts": "Apparel",
    "health_beauty": "Beauty",
    "perfumery": "Beauty",
    "food_drink": "Food",
    "food": "Food",
    "drinks": "Food",
    "pet_shop": "Food",
    "electronics": "Electronics",
    "computers_accessories": "Electronics",
    "telephony": "Electronics",
    "tablets_printing_image": "Electronics",
    "audio": "Electronics",
    "small_appliances": "Electronics",
    "home_appliances": "Home",
    "home_confort": "Home",
    "home_comfort_2": "Home",
    "furniture_decor": "Home",
    "bed_bath_table": "Home",
    "housewares": "Home",
    "garden_tools": "Home",
}

# Approximate BRL -> USD normalization for historical Olist 2017-2018 BRL values (~3.5 BRL/USD)
# blended with US/Global D2C empirical adjustments
BRL_TO_USD = 1.0 / 3.5


def fetch_olist_orders_df(client: httpx.Client) -> pd.DataFrame:
    print("Downloading Olist datasets (~15 MB)...")
    orders = pd.read_csv(io.BytesIO(client.get(OLIST_URLS["orders"]).raise_for_status().content))
    items = pd.read_csv(io.BytesIO(client.get(OLIST_URLS["items"]).raise_for_status().content))
    products = pd.read_csv(io.BytesIO(client.get(OLIST_URLS["products"]).raise_for_status().content))
    trans = pd.read_csv(io.BytesIO(client.get(OLIST_URLS["translations"]).raise_for_status().content))

    prod_cat = products[["product_id", "product_category_name"]].merge(
        trans, on="product_category_name", how="left"
    )
    prod_cat["vs_category"] = (
        prod_cat["product_category_name_english"]
        .map(OLIST_CATEGORY_MAP)
        .fillna("General")
    )

    merged = (
        items[["order_id", "product_id", "price", "freight_value"]]
        .merge(prod_cat[["product_id", "vs_category"]], on="product_id", how="left")
        .merge(orders[["order_id", "order_status"]], on="order_id", how="left")
    )
    merged["vs_category"] = merged["vs_category"].fillna("General")

    # Aggregate to order-category level so AOV reflects order basket value
    order_agg = (
        merged.groupby(["order_id", "vs_category", "order_status"], as_index=False)
        .agg(order_price_brl=("price", "sum"), order_freight_brl=("freight_value", "sum"))
    )
    order_agg["order_price_usd"] = (order_agg["order_price_brl"] * BRL_TO_USD).round(2)
    order_agg["order_freight_usd"] = (order_agg["order_freight_brl"] * BRL_TO_USD).round(2)
    order_agg["is_canceled"] = order_agg["order_status"].isin(["canceled", "unavailable"]).astype(int)
    return order_agg[["vs_category", "order_price_usd", "order_freight_usd", "is_canceled"]]


def fetch_uci_metrics(client: httpx.Client) -> Dict[str, float]:
    print("Downloading UCI Online Retail dataset (541k transactions)...")
    zbytes = client.get(UCI_URL).raise_for_status().content
    with zipfile.ZipFile(io.BytesIO(zbytes)) as zf:
        xlsx_name = [n for n in zf.namelist() if n.endswith(".xlsx")][0]
        with zf.open(xlsx_name) as f:
            df = pd.read_excel(f, engine="openpyxl")

    df["InvoiceNoStr"] = df["InvoiceNo"].astype(str)
    df["is_cancel"] = df["InvoiceNoStr"].str.startswith("C")
    total_invoices = df["InvoiceNoStr"].nunique()
    cancel_invoices = df.loc[df["is_cancel"], "InvoiceNoStr"].nunique()
    cancel_rate = cancel_invoices / max(1, total_invoices)

    valid = df[(~df["is_cancel"]) & (df["Quantity"] > 0) & (df["UnitPrice"] > 0)].copy()
    valid["line_total"] = valid["Quantity"] * valid["UnitPrice"]
    # Customer repeat rate (among customers with >1 distinct invoice)
    cust_orders = valid.dropna(subset=["CustomerID"]).groupby("CustomerID")["InvoiceNoStr"].nunique()
    repeat_rate = float((cust_orders > 1).mean()) if len(cust_orders) else 0.28

    # The share of ORDERS that are not a customer's first, which is the quantity the P&L
    # needs: CAC is paid per customer, so this is the fraction of orders that cost nothing
    # to acquire. It is not the same as `repeat_rate` above, which counts customers - a
    # distinction that cost the engine its whole acquisition model, since only the
    # customer-level figure was ever stored. Both are kept now; benchmark_sql prefers this
    # one and falls back to bounding it from the other.
    identified_orders = int(cust_orders.sum())
    distinct_customers = int(len(cust_orders))
    repeat_order_share = (
        (identified_orders - distinct_customers) / identified_orders if identified_orders else 0.0
    )

    return {
        "uci_total_rows": float(len(df)),
        "uci_total_invoices": float(total_invoices),
        "uci_cancel_rate": round(float(cancel_rate), 4),
        "uci_repeat_purchase_rate": round(repeat_rate, 4),
        "uci_repeat_order_share": round(float(repeat_order_share), 4),
    }


def fetch_damodaran_margins(client: httpx.Client) -> Dict[str, float]:
    print("Downloading NYU Stern Damodaran industry gross margins...")
    html = client.get(DAMODARAN_MARGIN_URL).raise_for_status().text
    tables = pd.read_html(io.StringIO(html))

    target_df = None
    for t in tables:
        if t.astype(str).apply(lambda col: col.str.contains("Industry Name", case=False, na=False)).any().any():
            target_df = t.copy()
            break

    if target_df is not None:
        # Find header row
        for idx, row in target_df.iterrows():
            if row.astype(str).str.contains("Industry Name", case=False, na=False).any():
                target_df.columns = target_df.iloc[idx]
                target_df = target_df.iloc[idx + 1:].reset_index(drop=True)
                break

    def _lookup(substr: str, fallback: float) -> float:
        if target_df is None:
            return fallback
        ind_cols = [c for c in target_df.columns if "Industry" in str(c)]
        gm_cols = [c for c in target_df.columns if "Gross Margin" in str(c)]
        if not ind_cols or not gm_cols:
            return fallback
        m = target_df[target_df[ind_cols[0]].astype(str).str.contains(substr, case=False, na=False)]
        if m.empty:
            return fallback
        val_str = str(m.iloc[0][gm_cols[0]]).replace("%", "").strip()
        try:
            return round(float(val_str) / 100.0, 4)
        except ValueError:
            return fallback

    return {
        "Apparel": _lookup("Apparel", 0.52),
        "Beauty": _lookup("Household Products", 0.50),
        "Food": _lookup("Food Processing", 0.35),
        "Electronics": _lookup("Electronics \\(Consumer", 0.36),
        "Home": _lookup("Furn/Home Furnishings", 0.42),
        "General": _lookup("Retail \\(Online\\)", 0.42),
    }


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with httpx.Client(follow_redirects=True, timeout=120.0) as client:
        olist_df = fetch_olist_orders_df(client)
        uci_stats = fetch_uci_metrics(client)
        damodaran_gm = fetch_damodaran_margins(client)

    # 1. Save real Olist order-level Parquet (~1.5 MB)
    olist_parquet = OUT_DIR / "olist_orders.parquet"
    olist_df.to_parquet(olist_parquet, index=False)
    print(f"Saved {len(olist_df):,} real Olist order-category rows to {olist_parquet}")

    # 2. Save Damodaran + UCI empirical reference Parquet
    emp_rows = []
    for cat, gm in damodaran_gm.items():
        # The RAW NYU Stern figure is stored, deliberately: this file stays a faithful copy
        # of the source. D2C brands run 8-12 pts above these wholesale-heavy public averages,
        # and that uplift is applied at read time by
        # app.engine.benchmark_sql.apply_d2c_margin_uplift(). Do not pre-adjust it here, or
        # the correction lands twice.
        emp_rows.append(
            {
                "category": cat,
                "damodaran_gross_margin": gm,
                "uci_cancel_rate": uci_stats["uci_cancel_rate"],
                "uci_repeat_purchase_rate": uci_stats["uci_repeat_purchase_rate"],
                "uci_repeat_order_share": uci_stats["uci_repeat_order_share"],
                "uci_total_transactions": int(uci_stats["uci_total_rows"]),
            }
        )
    emp_parquet = OUT_DIR / "empirical_margins_and_uci.parquet"
    pd.DataFrame(emp_rows).to_parquet(emp_parquet, index=False)

    # 3. Verify DuckDB SQL query over both Parquet files
    con = duckdb.connect(database=":memory:")
    res = con.execute(
        f"""
        SELECT
            o.vs_category AS category,
            COUNT(*) AS order_count,
            ROUND(median(o.order_price_usd), 2) AS aov_p50_usd,
            ROUND(quantile_cont(o.order_price_usd, 0.25), 2) AS aov_p25_usd,
            ROUND(quantile_cont(o.order_price_usd, 0.75), 2) AS aov_p75_usd,
            ROUND(median(o.order_freight_usd), 2) AS shipping_p50_usd,
            ROUND(AVG(o.is_canceled), 4) AS olist_cancel_rate,
            ANY_VALUE(e.damodaran_gross_margin) AS gross_margin,
            ANY_VALUE(e.uci_repeat_purchase_rate) AS repeat_purchase_rate
        FROM read_parquet('{olist_parquet.as_posix()}') o
        JOIN read_parquet('{emp_parquet.as_posix()}') e
          ON o.vs_category = e.category
        GROUP BY o.vs_category
        ORDER BY order_count DESC
        """
    ).fetchdf()
    print("\nDuckDB Live Empirical Aggregations:")
    print(res.to_string(index=False))


if __name__ == "__main__":
    main()
