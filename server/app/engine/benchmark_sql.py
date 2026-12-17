"""Empirical E-Commerce benchmark lookup powered by DuckDB SQL over real Parquet datasets."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Optional

try:
    import duckdb  # type: ignore
    HAS_DUCKDB = True
except ImportError:
    HAS_DUCKDB = False


DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "benchmarks"

# The NYU Stern (Damodaran) gross margins behind `cogs_percentage` are listed-company
# industry averages. Those companies carry wholesale and retail-channel volume that a
# direct-to-consumer brand does not, so their gross margin understates a D2C brand's by
# roughly 8-12 points. Selling the same unit direct keeps the distributor's and the
# retailer's cut, and that difference lands in gross margin.
#
# build_benchmarks.py stores the raw figure, so the adjustment is applied here, once, at
# the point COGS is derived - which also covers the no-Parquet fallback table below. The
# midpoint of the published range is used; it is a stated assumption, not a measurement.
D2C_GROSS_MARGIN_UPLIFT_PTS = 0.10

# Bounds COGS can never leave, whichever source it came from.
MIN_COGS_PCT = 0.15
MAX_COGS_PCT = 0.85


def repeat_order_share_from_customer_rate(customer_repeat_rate: float) -> float:
    """Converts "share of customers who ordered more than once" into "share of orders
    that are not a customer's first".

    These are different quantities, and only the second one belongs in the P&L: CAC is
    paid per new customer, so what matters is how many of this month's orders came from
    someone already acquired.

    The stored UCI figure is customer-level, and the order distribution behind it was not
    kept, so the exact order-level share cannot be recovered. What can be recovered is its
    floor. With `p` the share of customers placing 2+ orders, the fewest orders consistent
    with that is `(1 - p) * 1 + p * 2 = 1 + p` per customer, of which `p` are repeats:

        repeat_order_share >= p / (1 + p)

    UCI's p = 0.6558 gives 0.396 rather than 0.656. Heavy repeat buyers push the true
    value higher, so this understates the saving - the right direction to be wrong in for
    a tool whose job is to stop a founder over-promising.
    """
    p = max(0.0, min(1.0, customer_repeat_rate))
    return round(p / (1.0 + p), 4)


# How often a customer buys, as the founder answers s3_frequency, expressed as
# purchases per customer per year.
#
# Each is the SLOW end of its band, not the middle: "Monthly / Multiple times a month"
# is counted as 12 and not more, "Every 3-6 months" as 2 and not 4. A founder reading
# their own forecast should find the repeat saving understated rather than flattering.
PURCHASES_PER_YEAR: Dict[str, float] = {
    "monthly": 12.0,
    "quarterly": 2.0,
    "yearly": 1.0,
    "one_time": 1.0,
    # The subscription card calls once a year "annual" where the frequency card calls it
    # "yearly". Same business, different spelling, and the id that was missing here fell
    # through to the category benchmark - so an annual membership, which by the horizon
    # below has no repeats at all, was handed a repeat rate as though it billed monthly.
    "annual": 1.0,
}


def repeat_order_share_from_frequency(
    frequency_id: str, category_repeat_rate: float
) -> Optional[float]:
    """What the founder told us about how often a customer comes back, as a share of
    orders that are not someone's first.

    This question was being asked and thrown away. The engine instead used a repeat
    rate from a 2011 UK gift wholesaler, copied unchanged to all six categories, while
    the founder sat there being asked the very thing it was standing in for.

    Over a twelve-month horizon a customer placing `f` purchases a year makes `f - 1`
    repeats IF they come back at all, so the category's own repeat rate scales it:

        repeats  R = r * (f - 1)
        share      = R / (1 + R)

    Twelve months is the horizon, and it is the conservative choice: everything a
    long-lived customer buys in year two and beyond is ignored. It also means "once a
    year" and "one-time purchase" both come out at zero, because within one year they
    genuinely are the same business - the difference only shows up in a model that
    runs longer than this one does.

    Returns None for "not sure yet" and anything unrecognised, which leaves the
    category benchmark in place rather than inventing a number from a non-answer.
    """
    f = PURCHASES_PER_YEAR.get(frequency_id)
    if f is None:
        return None

    # A one-time purchase means no repeats by definition, whatever the category does.
    r = 0.0 if frequency_id == "one_time" else max(0.0, min(1.0, category_repeat_rate))

    repeats = r * (f - 1.0)
    return round(min(0.95, repeats / (1.0 + repeats)), 4)


# Share of a returned unit's product cost recovered by putting it back on the shelf.
#
# A customer return and a COD return-to-origin are physically different events and must
# not share a rate. A returned purchase was delivered, opened and handled; an RTO parcel
# was refused at the door and comes back sealed, so almost all of it resells. What limits
# recovery is the category: hygiene rules stop opened cosmetics being resold at all,
# perishables expire, electronics resell only at open-box prices, apparel mostly resells
# after inspection.
#
# These are reasoned trade assumptions, NOT measurements - neither dataset in this repo
# records what happens to returned stock. They sit in one table so they are easy to find
# and argue with, and both are overridable per store.
RESTOCK_RECOVERY: Dict[str, Dict[str, float]] = {
    #              returned by customer | refused at the door (COD RTO)
    "Apparel":     {"prepaid": 0.70, "rto": 0.92},
    "Beauty":      {"prepaid": 0.15, "rto": 0.90},  # opened cosmetics cannot be resold
    "Food":        {"prepaid": 0.00, "rto": 0.40},  # perishable; even sealed stock ages
    "Electronics": {"prepaid": 0.55, "rto": 0.90},  # open-box markdown
    "Home":        {"prepaid": 0.60, "rto": 0.90},
    "General":     {"prepaid": 0.50, "rto": 0.85},
    "Digital":     {"prepaid": 0.00, "rto": 0.00},
}


# Indicative Indian GST slabs by category (Apparel uses 5% <= ₹1,000, 12% > ₹1,000).
def default_gst_rate_india(category: str, aov: float) -> float:
    norm = BenchmarkService._normalize_category(category)
    if norm == "Apparel":
        return 0.05 if aov <= 1000.0 else 0.12
    if norm == "Food":
        return 0.05
    if norm in ("Beauty", "Electronics", "Home", "General", "Digital"):
        return 0.18
    return 0.18


CATEGORY_WORKING_CAPITAL_DEFAULTS: Dict[str, Dict[str, int]] = {
    "Apparel": {"target_inventory_days": 45, "supplier_lead_time_days": 21, "supplier_credit_days": 15},
    "Beauty": {"target_inventory_days": 45, "supplier_lead_time_days": 21, "supplier_credit_days": 15},
    "Food": {"target_inventory_days": 15, "supplier_lead_time_days": 7, "supplier_credit_days": 7},
    "Electronics": {"target_inventory_days": 30, "supplier_lead_time_days": 21, "supplier_credit_days": 15},
    "Home": {"target_inventory_days": 35, "supplier_lead_time_days": 21, "supplier_credit_days": 15},
    "General": {"target_inventory_days": 30, "supplier_lead_time_days": 14, "supplier_credit_days": 0},
    "Digital": {"target_inventory_days": 0, "supplier_lead_time_days": 0, "supplier_credit_days": 0},
}


def apply_d2c_margin_uplift(cogs_pct: float) -> float:
    """Converts a listed-company COGS share into its D2C equivalent.

    Higher gross margin means lower COGS, so the uplift is subtracted. Clamped, because
    a thin-margin category (Food sits at 65%) must not be pushed somewhere implausible.
    """
    return round(max(MIN_COGS_PCT, min(MAX_COGS_PCT, cogs_pct - D2C_GROSS_MARGIN_UPLIFT_PTS)), 4)


# Fallback D2C funnel/ad metrics (used alongside Parquet SQL results or when Parquet is absent)
# NOTE: `cogs_percentage` here is the RAW listed-company share, matching what the Parquet
# holds. apply_d2c_margin_uplift() is applied to both in get_benchmarks().
# fixed_monthly_bills is the one figure here that is not a rate or a unit price, and
# nothing said what it contained. It is a category average of the overheads that do not
# move with order volume: rent and warehousing, salaries, utilities, store and software
# subscriptions, accounting and compliance. It deliberately excludes product cost,
# shipping, returns handling, payment and marketplace fees, and marketing - the engine
# charges all of those per order, so counting them here would charge them twice.
CATEGORY_BENCHMARKS_USD: Dict[str, Dict[str, Any]] = {
    "Apparel": {
        "monthly_visitors": 25000,
        "site_conversion_rate": 0.022,
        "customer_acquisition_cost": 38.0,
        "cac_min": 22.0,
        "cac_max": 55.0,
        "average_order_value": 78.5,
        "cogs_percentage": 0.43,
        "return_rate": 0.22,
        "daily_packing_limit": 20,
        "fixed_monthly_bills": 3200.0,
        "forward_shipping_cost": 4.59,
        "reverse_shipping_cost": 6.80,
        "sample_size": "Olist + UCI + Damodaran Apparel Benchmark",
    },
    "Beauty": {
        "monthly_visitors": 22000,
        "site_conversion_rate": 0.028,
        "customer_acquisition_cost": 29.0,
        "cac_min": 18.0,
        "cac_max": 45.0,
        "average_order_value": 54.0,
        "cogs_percentage": 0.50,
        "return_rate": 0.07,
        "daily_packing_limit": 30,
        "fixed_monthly_bills": 2600.0,
        "forward_shipping_cost": 4.59,
        "reverse_shipping_cost": 5.50,
        "sample_size": "Olist + UCI + Damodaran Beauty Benchmark",
    },
    "Food": {
        "monthly_visitors": 20000,
        "site_conversion_rate": 0.032,
        "customer_acquisition_cost": 22.0,
        "cac_min": 12.0,
        "cac_max": 35.0,
        "average_order_value": 42.0,
        "cogs_percentage": 0.65,
        "return_rate": 0.05,
        "daily_packing_limit": 35,
        "fixed_monthly_bills": 2400.0,
        "forward_shipping_cost": 4.80,
        "reverse_shipping_cost": 6.00,
        "sample_size": "Olist + UCI + Damodaran Food Benchmark",
    },
    "Electronics": {
        "monthly_visitors": 30000,
        "site_conversion_rate": 0.016,
        "customer_acquisition_cost": 48.0,
        "cac_min": 30.0,
        "cac_max": 75.0,
        "average_order_value": 135.0,
        "cogs_percentage": 0.64,
        "return_rate": 0.12,
        "daily_packing_limit": 18,
        "fixed_monthly_bills": 3800.0,
        "forward_shipping_cost": 4.47,
        "reverse_shipping_cost": 9.00,
        "sample_size": "Olist + UCI + Damodaran Electronics Benchmark",
    },
    "Home": {
        "monthly_visitors": 18000,
        "site_conversion_rate": 0.018,
        "customer_acquisition_cost": 44.0,
        "cac_min": 25.0,
        "cac_max": 68.0,
        "average_order_value": 110.0,
        "cogs_percentage": 0.58,
        "return_rate": 0.14,
        "daily_packing_limit": 15,
        "fixed_monthly_bills": 3400.0,
        "forward_shipping_cost": 5.14,
        "reverse_shipping_cost": 10.00,
        "sample_size": "Olist + UCI + Damodaran Home Benchmark",
    },
    "General": {
        "monthly_visitors": 22000,
        "site_conversion_rate": 0.021,
        "customer_acquisition_cost": 34.0,
        "cac_min": 20.0,
        "cac_max": 52.0,
        "average_order_value": 68.0,
        "cogs_percentage": 0.58,
        "return_rate": 0.14,
        "daily_packing_limit": 22,
        "fixed_monthly_bills": 2800.0,
        "forward_shipping_cost": 5.09,
        "reverse_shipping_cost": 6.50,
        "sample_size": "Olist + UCI + Damodaran Retail Benchmark",
    },
    "Digital": {
        "monthly_visitors": 18000,
        "site_conversion_rate": 0.025,
        "customer_acquisition_cost": 26.0,
        "cac_min": 14.0,
        "cac_max": 45.0,
        "average_order_value": 45.0,
        "cogs_percentage": 0.25,
        "return_rate": 0.03,
        "daily_packing_limit": 9999,
        "fixed_monthly_bills": 1800.0,
        "forward_shipping_cost": 0.0,
        "reverse_shipping_cost": 0.0,
        "sample_size": "Digital Goods & Online Services SaaS/Creator Benchmark",
    },
}


def _scale_for_inr(bench: Dict[str, Any]) -> Dict[str, Any]:
    """Converts benchmarks into realistic Indian D2C INR equivalents with Bain/IBEF COD-RTO defaults."""
    category = bench.get("category_key", "General")
    inr_presets = {
        "Apparel": {"aov": 1450.0, "cac": 520.0, "cac_min": 320.0, "cac_max": 850.0, "bills": 45000.0, "fwd": 75.0, "rev": 65.0},
        "Beauty": {"aov": 890.0, "cac": 410.0, "cac_min": 250.0, "cac_max": 680.0, "bills": 35000.0, "fwd": 70.0, "rev": 60.0},
        "Food": {"aov": 650.0, "cac": 310.0, "cac_min": 180.0, "cac_max": 520.0, "bills": 32000.0, "fwd": 70.0, "rev": 60.0},
        "Electronics": {"aov": 2400.0, "cac": 720.0, "cac_min": 450.0, "cac_max": 1150.0, "bills": 55000.0, "fwd": 95.0, "rev": 90.0},
        "Home": {"aov": 1850.0, "cac": 610.0, "cac_min": 380.0, "cac_max": 950.0, "bills": 48000.0, "fwd": 110.0, "rev": 100.0},
        "General": {"aov": 1150.0, "cac": 460.0, "cac_min": 280.0, "cac_max": 750.0, "bills": 40000.0, "fwd": 75.0, "rev": 65.0},
        "Digital": {"aov": 990.0, "cac": 380.0, "cac_min": 200.0, "cac_max": 650.0, "bills": 28000.0, "fwd": 0.0, "rev": 0.0},
    }
    p = inr_presets.get(category, inr_presets["General"])
    scaled = dict(bench)
    scaled["average_order_value"] = p["aov"]
    scaled["customer_acquisition_cost"] = p["cac"]
    scaled["cac_min"] = p["cac_min"]
    scaled["cac_max"] = p["cac_max"]
    scaled["fixed_monthly_bills"] = p["bills"]
    scaled["forward_shipping_cost"] = p["fwd"]
    scaled["reverse_shipping_cost"] = p["rev"]
    if category == "Digital":
        scaled["cod_ratio"] = 0.0
        scaled["cod_rto_rate"] = 0.0
        scaled["cod_handling_fee"] = 0.0
    else:
        scaled["cod_ratio"] = 0.40
        scaled["cod_rto_rate"] = 0.28
        scaled["cod_handling_fee"] = 35.0
    return scaled


class BenchmarkService:
    """Queries real Parquet benchmarks (Olist + UCI + NYU Stern Damodaran) via DuckDB SQL."""

    def __init__(self, data_dir: Path = DATA_DIR):
        self.data_dir = Path(data_dir)
        self.olist_parquet = self.data_dir / "olist_orders.parquet"
        self.emp_parquet = self.data_dir / "empirical_margins_and_uci.parquet"
        self.has_parquet = self.olist_parquet.exists() and self.emp_parquet.exists()
        self.con = duckdb.connect(database=":memory:") if HAS_DUCKDB else None
        # The exact order-level repeat share was added to build_benchmarks.py after the
        # committed Parquet was generated. Prefer it where a regenerated file carries it,
        # and bound it from the customer-level figure everywhere else.
        self.has_repeat_order_share = self._emp_has_column("uci_repeat_order_share")

    def _emp_has_column(self, column: str) -> bool:
        if self.con is None or not self.has_parquet:
            return False
        try:
            cols = self.con.cursor().execute(
                f"DESCRIBE SELECT * FROM read_parquet('{self.emp_parquet.as_posix()}')"
            ).fetchall()
        except Exception:
            return False
        return any(str(c[0]) == column for c in cols)

    def get_benchmarks(self, category: str, currency: str = "INR") -> Dict[str, Any]:
        norm_cat = self._normalize_category(category)
        base = dict(CATEGORY_BENCHMARKS_USD.get(norm_cat, CATEGORY_BENCHMARKS_USD["General"]))

        if self.con is not None and self.has_parquet:
            # A DuckDB connection refuses concurrent calls rather than queueing,
            # so each query gets its own cursor off the shared connection.
            row = self.con.cursor().execute(
                f"""
                SELECT
                    COUNT(*) AS order_count,
                    ROUND(median(o.order_price_usd), 2) AS aov_p50_usd,
                    ROUND(quantile_cont(o.order_price_usd, 0.25), 2) AS aov_p25_usd,
                    ROUND(quantile_cont(o.order_price_usd, 0.75), 2) AS aov_p75_usd,
                    ROUND(median(o.order_freight_usd), 2) AS shipping_p50_usd,
                    ANY_VALUE(e.damodaran_gross_margin) AS damodaran_gm,
                    ANY_VALUE(e.uci_cancel_rate) AS uci_cancel_rate,
                    ANY_VALUE(e.uci_repeat_purchase_rate) AS uci_repeat_rate,
                    ANY_VALUE(e.uci_total_transactions) AS uci_rows,
                    {"ANY_VALUE(e.uci_repeat_order_share)" if self.has_repeat_order_share else "NULL"} AS uci_repeat_order_share
                FROM read_parquet('{self.olist_parquet.as_posix()}') o
                JOIN read_parquet('{self.emp_parquet.as_posix()}') e
                  ON o.vs_category = e.category
                WHERE o.vs_category = ?
                """,
                [norm_cat],
            ).fetchone()

            if row and row[0] > 0:
                (
                    order_count,
                    aov_p50,
                    aov_p25,
                    aov_p75,
                    ship_p50,
                    dam_gm,
                    _,
                    uci_repeat,
                    uci_rows,
                    uci_repeat_order_share,
                ) = row
                if uci_repeat_order_share is not None:
                    base["repeat_order_share_measured"] = float(uci_repeat_order_share)
                base["forward_shipping_cost"] = float(ship_p50)
                base["cogs_percentage"] = round(1.0 - float(dam_gm), 4)
                base["aov_p25_empirical"] = float(aov_p25)
                base["aov_p50_empirical"] = float(aov_p50)
                base["aov_p75_empirical"] = float(aov_p75)
                base["repeat_purchase_rate"] = float(uci_repeat)
                base["sample_size"] = (
                    f"{int(order_count):,} real Olist {norm_cat} orders · "
                    f"{int(uci_rows):,} UCI transactions · NYU Stern Damodaran"
                )

        # One place, so the Parquet path and the fallback table cannot drift apart.
        base["cogs_percentage_listed"] = round(float(base["cogs_percentage"]), 4)
        base["cogs_percentage"] = apply_d2c_margin_uplift(float(base["cogs_percentage"]))

        # `repeat_purchase_rate` counts customers; the P&L needs orders. Use the measured
        # order-level share when a regenerated Parquet carries it, otherwise bound it from
        # the customer-level figure. With neither - no Parquet at all - the share stays 0
        # and every order pays full CAC, which is the old behaviour and the safe default.
        if "repeat_order_share_measured" in base:
            base["repeat_order_share"] = round(float(base["repeat_order_share_measured"]), 4)
        elif base.get("repeat_purchase_rate"):
            base["repeat_order_share"] = repeat_order_share_from_customer_rate(
                float(base["repeat_purchase_rate"])
            )
        else:
            base["repeat_order_share"] = 0.0

        restock = RESTOCK_RECOVERY.get(norm_cat, RESTOCK_RECOVERY["General"])
        base["restock_recovery_prepaid"] = restock["prepaid"]
        base["restock_recovery_rto"] = restock["rto"]

        base["category_key"] = norm_cat
        base["cod_ratio"] = 0.0
        base["cod_rto_rate"] = 0.0 if norm_cat == "Digital" else 0.18
        base["cod_handling_fee"] = 0.0

        if currency.upper() == "INR":
            scaled = _scale_for_inr(base)
            scaled["gst_rate_pct"] = default_gst_rate_india(norm_cat, float(scaled["average_order_value"]))
            scaled["working_capital_defaults"] = CATEGORY_WORKING_CAPITAL_DEFAULTS.get(
                norm_cat, CATEGORY_WORKING_CAPITAL_DEFAULTS["General"]
            )
            return scaled
        base["gst_rate_pct"] = 0.0
        base["working_capital_defaults"] = CATEGORY_WORKING_CAPITAL_DEFAULTS.get(
            norm_cat, CATEGORY_WORKING_CAPITAL_DEFAULTS["General"]
        )
        return base

    @staticmethod
    def _normalize_category(category: str) -> str:
        c = (category or "").lower()
        if any(k in c for k in ["digital", "ebook", "course", "template", "software", "saas", "download"]):
            return "Digital"
        if any(k in c for k in ["apparel", "fashion", "cloth", "activewear", "legging", "shoe", "footwear"]):
            return "Apparel"
        if any(k in c for k in ["beauty", "skin", "cosmetic", "personal care", "serum", "hair", "health", "wellness", "supplement"]):
            return "Beauty"
        if any(k in c for k in ["food", "snack", "coffee", "tea", "grocery", "beverage", "treat", "pet"]):
            return "Food"
        if any(k in c for k in ["electronic", "gadget", "tech", "device"]):
            return "Electronics"
        if any(
            k in c
            for k in [
                "home", "decor", "furniture", "ergonomic", "handicraft",
                # Kitchen and storage goods were landing in the unmapped "General"
                # bucket, which carries different economics from housewares.
                "kitchen", "storage", "container", "organiser", "organizer",
                "utensil", "cookware", "crockery", "tableware", "cleaning",
            ]
        ):
            return "Home"
        return "General"


benchmark_service = BenchmarkService()
