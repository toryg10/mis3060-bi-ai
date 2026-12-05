"""Tests for wildcat/metrics.py.

Every expected value comes from my Assignment 6 verified numbers (the
same values my Assignment 7 Power BI report reconciled to in
hw07/reports/kpi_reconciliation.csv and hw06/reports/measure_reconciliation.csv).
Total Fees and Effective Fee Rate are the ICE 13 Checkpoint 2b values.

Tolerances (same as the HW6 reconciliation): 0.01 for dollars,
0.0001 for ratios and basis points.

Run from the hw08/ folder:   pytest -q
"""

import math

import pytest

from wildcat.data import build_monthly, client_snapshots, load_tables
from wildcat import metrics as m

DOLLARS = 0.01
RATIO = 0.0001


@pytest.fixture(scope="module")
def tables():
    return load_tables()


@pytest.fixture(scope="module")
def monthly(tables):
    return build_monthly(tables)


@pytest.fixture(scope="module")
def y2024(monthly):
    return monthly[monthly["year"] == 2024]


# 1. Firm-level 2024 KPIs (ICE 13 Checkpoint 2b) ----------------------------

def test_monthly_table_has_4500_rows(monthly):
    assert len(monthly) == 4500
    assert not monthly.duplicated(["month", "client_tier", "advisor_id"]).any()


def test_2024_firm_kpis(y2024):
    assert m.ending_aum(y2024) == pytest.approx(12_729_572_078.86, abs=DOLLARS)
    assert m.total_fees(y2024) == pytest.approx(48_714_005.93, abs=DOLLARS)
    assert m.net_flows(y2024) == pytest.approx(77_513_055.26, abs=DOLLARS)
    assert m.effective_fee_rate_bps(y2024) == pytest.approx(45.5323, abs=RATIO)


def test_2024_fee_yield_and_alpha(y2024):
    assert m.fee_yield_bps(y2024) == pytest.approx(43.1543, abs=RATIO)
    assert m.weighted_alpha(y2024) == pytest.approx(0.0144799, abs=RATIO)
    assert m.alpha_signal(m.weighted_alpha(y2024)) == "In line"


# 2. 2024 growth split ------------------------------------------------------

def test_2024_growth_split(monthly):
    g = m.growth_split(monthly, 2024)
    assert g["ending_aum_ly"] == pytest.approx(10_644_971_737.00, abs=DOLLARS)
    assert g["aum_yoy_pct"] == pytest.approx(0.1958296, abs=RATIO)
    assert g["market_change"] == pytest.approx(2_007_087_286.60, abs=DOLLARS)
    assert g["organic_growth"] == pytest.approx(0.0072817, abs=RATIO)
    # The two parts add up to the year's change in AUM.
    total_change = g["ending_aum"] - g["ending_aum_ly"]
    assert g["net_flows"] + g["market_change"] == pytest.approx(total_change, abs=DOLLARS)


# 3. Segments (a client tier and a region) ---------------------------------

def test_retail_tier_2024(monthly):
    retail = monthly[monthly["client_tier"] == "Retail"]
    r2024 = retail[retail["year"] == 2024]
    g = m.growth_split(retail, 2024)
    assert g["ending_aum"] == pytest.approx(533_452_497.89, abs=DOLLARS)
    assert g["net_flows"] == pytest.approx(44_184_047.61, abs=DOLLARS)
    assert g["market_change"] == pytest.approx(41_472_801.61, abs=DOLLARS)
    assert m.ending_clients(r2024) == 1394
    assert m.avg_aum_per_client(r2024) == pytest.approx(382_677.55, abs=DOLLARS)
    assert m.fee_yield_bps(r2024) == pytest.approx(82.8105, abs=RATIO)
    assert m.weighted_alpha(r2024) == pytest.approx(0.0240410, abs=RATIO)
    assert m.alpha_signal(m.weighted_alpha(r2024)) == "Outperforming"


def test_northeast_region_2024(monthly):
    northeast = monthly[monthly["region"] == "Northeast"]
    g = m.growth_split(northeast, 2024)
    assert g["ending_aum"] == pytest.approx(4_530_738_631.38, abs=DOLLARS)
    assert g["net_flows"] == pytest.approx(32_200_393.44, abs=DOLLARS)
    assert g["market_change"] == pytest.approx(703_081_496.10, abs=DOLLARS)


# 4. Trap tests ------------------------------------------------------------

def test_trap_ending_aum_is_not_sum_of_months(y2024):
    """AUM is a balance: Ending AUM is December only, not the sum of 12 months."""
    naive_sum = y2024["ending_aum"].sum()
    assert naive_sum == pytest.approx(135_459_843_783.73, abs=DOLLARS)   # the wrong answer
    assert m.ending_aum(y2024) != pytest.approx(naive_sum)
    december = y2024[y2024["month"] == y2024["month"].max()]
    assert m.ending_aum(y2024) == pytest.approx(december["ending_aum"].sum(), abs=DOLLARS)


def test_trap_suspect_returns_are_excluded_from_alpha(tables, monthly):
    """With the 148 suspect Retail rows left in, alpha would be about 7.62%, not 2.40%."""
    snaps = client_snapshots(tables)
    dec = snaps[(snaps["month"] == "2024-12-01") & (snaps["client_tier"] == "Retail")]
    with_suspect = (dec["aum"] * dec["active_alpha_ytd"]).sum() / dec["aum"].sum()
    retail_2024 = monthly[(monthly["client_tier"] == "Retail") & (monthly["year"] == 2024)]
    assert with_suspect == pytest.approx(0.0762, abs=RATIO)
    assert m.weighted_alpha(retail_2024) == pytest.approx(0.0240410, abs=RATIO)


# 5. First year has no prior year -------------------------------------------

def test_first_year_has_no_prior_year(monthly):
    g = m.growth_split(monthly, 2020)
    assert g["ending_aum"] > 0
    for key in ["ending_aum_ly", "aum_yoy_pct", "market_change", "organic_growth"]:
        assert math.isnan(g[key]), f"{key} should be NaN in 2020, not {g[key]}"
    assert m.money(g["market_change"]) == "n/a"


# 6. Formatting and signal thresholds ---------------------------------------

def test_money_formats_negative_and_missing(monthly):
    assert m.money(12_729_572_078.86) == "$12.73B"
    assert m.money(-1_200_000) == "-$1.2M"
    assert m.money(float("nan")) == "n/a"
    # 2022: markets fell, so Market Change is negative.
    assert m.money(m.growth_split(monthly, 2022)["market_change"]) == "-$777.7M"


def test_alpha_signal_thresholds():
    assert m.alpha_signal(0.02) == "Outperforming"
    assert m.alpha_signal(0.0199) == "In line"
    assert m.alpha_signal(-0.02) == "Lagging"
    assert m.alpha_signal(float("nan")) == "n/a"
