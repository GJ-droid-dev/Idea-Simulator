"""The D2C gross-margin uplift on benchmark COGS.

build_benchmarks.py had carried a comment since the datasets were first built,
saying D2C brands run 8-12 points above the listed-company gross margins it
scrapes from NYU Stern - and then stored the raw figure and applied nothing. So
every category's product cost was overstated by roughly ten points of order
value, which is most of why the built-in "Real Market Average" column was a loss
in all six categories.

The uplift is applied once, at the point COGS is derived, so the Parquet keeps
the untouched source figure and the no-Parquet fallback table cannot drift away
from the Parquet path.
"""

import pytest

from app.engine.benchmark_sql import (
    CATEGORY_BENCHMARKS_USD,
    D2C_GROSS_MARGIN_UPLIFT_PTS,
    MAX_COGS_PCT,
    MIN_COGS_PCT,
    apply_d2c_margin_uplift,
    benchmark_service,
)

CATEGORIES = ("Apparel", "Beauty", "Food", "Electronics", "Home", "General")


def test_the_uplift_lowers_cogs_by_the_published_midpoint():
    # Higher gross margin is lower COGS, so the uplift subtracts.
    assert apply_d2c_margin_uplift(0.58) == pytest.approx(0.58 - D2C_GROSS_MARGIN_UPLIFT_PTS)
    assert 0.08 <= D2C_GROSS_MARGIN_UPLIFT_PTS <= 0.12


def test_the_uplift_is_clamped_at_both_ends():
    assert apply_d2c_margin_uplift(0.01) == MIN_COGS_PCT
    assert apply_d2c_margin_uplift(0.99) == MAX_COGS_PCT
    # A thin-margin category stays thin rather than being flattered into the floor.
    assert apply_d2c_margin_uplift(0.65) > MIN_COGS_PCT


@pytest.mark.parametrize("category", CATEGORIES)
@pytest.mark.parametrize("currency", ("INR", "USD"))
def test_every_category_reports_the_adjusted_cogs(category, currency):
    bench = benchmark_service.get_benchmarks(category, currency)
    listed = bench["cogs_percentage_listed"]
    assert bench["cogs_percentage"] == apply_d2c_margin_uplift(listed)
    assert bench["cogs_percentage"] < listed
    assert MIN_COGS_PCT <= bench["cogs_percentage"] <= MAX_COGS_PCT


@pytest.mark.parametrize("category", CATEGORIES)
def test_the_listed_figure_is_the_untouched_source_value(category):
    """The raw share is still reported, so the adjustment stays auditable."""
    bench = benchmark_service.get_benchmarks(category, "INR")
    fallback = CATEGORY_BENCHMARKS_USD[category]["cogs_percentage"]
    # Either the Parquet's Damodaran figure or the fallback table, both raw and
    # within a rounding step of each other.
    assert bench["cogs_percentage_listed"] == pytest.approx(fallback, abs=0.02)


def test_the_currency_switch_does_not_re_apply_the_uplift():
    """_scale_for_inr rewrites money fields; COGS is a ratio and must pass through."""
    usd = benchmark_service.get_benchmarks("Apparel", "USD")
    inr = benchmark_service.get_benchmarks("Apparel", "INR")
    assert usd["cogs_percentage"] == inr["cogs_percentage"]
    assert usd["cogs_percentage_listed"] == inr["cogs_percentage_listed"]


def test_reading_benchmarks_twice_gives_the_same_cogs():
    """A cached or mutated dict would compound the uplift on every call."""
    first = benchmark_service.get_benchmarks("Electronics", "INR")["cogs_percentage"]
    for _ in range(5):
        assert benchmark_service.get_benchmarks("Electronics", "INR")["cogs_percentage"] == first
