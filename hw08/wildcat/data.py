"""Data layer for the Wildcat Capital Insights app.

Loads the six Wildcat Capital Clean CSVs and builds the two tables the
app uses:

* build_monthly()     one row per month x client_tier x advisor (4,500 rows)
* client_snapshots()  one row per client x month, for the Client Explorer

No Streamlit code here: streamlit_app.py wraps these functions in
@st.cache_data so the CSVs are read only once.
"""

from pathlib import Path

import pandas as pd

# data.py sits in hw08/wildcat/, so go up one folder (to hw08/) and then
# into data/wildcat. Built from this file's own location, so it works on
# any computer, including Streamlit Community Cloud.
DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "wildcat"

# The six files the app needs, and which columns in each are dates.
TABLE_DATE_COLUMNS = {
    "dim_advisor": [],
    "dim_client": [],
    "dim_benchmark": [],
    "fact_portfolio_snapshot": ["snapshot_date"],
    "fact_fees": ["fee_date"],
    "fact_transactions": ["txn_date"],
}

KEYS = ["month", "client_tier", "advisor_id"]


def load_tables():
    """Read the six CSV files into a dictionary keyed by file name without ".csv"."""
    tables = {}
    for name, date_cols in TABLE_DATE_COLUMNS.items():
        tables[name] = pd.read_csv(DATA_DIR / f"{name}.csv", parse_dates=date_cols)

    # Full names, e.g. "Danielle Johnson".
    for name in ["dim_advisor", "dim_client"]:
        df = tables[name]
        df["full_name"] = df["first_name"] + " " + df["last_name"]
    tables["dim_advisor"] = tables["dim_advisor"].rename(columns={"full_name": "advisor"})
    tables["dim_client"] = tables["dim_client"].rename(columns={"full_name": "client_name"})
    return tables


def build_monthly(tables):
    """One row per month x client_tier x advisor_id with AUM, clients, fees, flows and alpha parts.

    Columns: month, year, client_tier, advisor_id, advisor, region,
    ending_aum, clients, fees, fee_basis, net_flows, alpha_num, alpha_den.

    Business rules:
    * AUM is a balance: summed across clients within one month only,
      never across months (the metric functions take the last month).
    * Net flows are Deposits minus Withdrawals only.
    * alpha_num = sum of aum x active_alpha_ytd and alpha_den = sum of aum,
      both counting only rows with is_return_suspect = 0.
    """
    client_tier = tables["dim_client"][["client_id", "client_tier"]]

    # a. Snapshots -> ending AUM, number of clients and the two alpha parts.
    snap = tables["fact_portfolio_snapshot"].merge(client_tier, on="client_id", how="left")
    snap["month"] = snap["snapshot_date"]
    clean = snap["is_return_suspect"] == 0
    snap["alpha_num"] = (snap["aum"] * snap["active_alpha_ytd"]).where(clean, 0.0)
    snap["alpha_den"] = snap["aum"].where(clean, 0.0)
    snap_monthly = snap.groupby(KEYS, as_index=False).agg(
        ending_aum=("aum", "sum"),
        clients=("client_id", "nunique"),
        alpha_num=("alpha_num", "sum"),
        alpha_den=("alpha_den", "sum"),
    )

    # b. Fees -> total fees and the AUM they were charged on.
    fees = tables["fact_fees"].merge(client_tier, on="client_id", how="left")
    fees["month"] = fees["fee_date"]
    fee_monthly = fees.groupby(KEYS, as_index=False).agg(
        fees=("amount", "sum"),
        fee_basis=("aum_basis", "sum"),
    )

    # c. Transactions -> net flows (deposits minus withdrawals).
    txn = tables["fact_transactions"]
    txn = txn[txn["txn_type"].isin(["Deposit", "Withdrawal"])].copy()
    txn = txn.merge(client_tier, on="client_id", how="left")
    # First day of the month, same date type as snapshot_date and fee_date.
    txn["month"] = txn["txn_date"].dt.to_period("M").dt.to_timestamp()
    txn["signed_amount"] = txn["amount"].where(txn["txn_type"] == "Deposit", -txn["amount"])
    flow_monthly = txn.groupby(KEYS, as_index=False).agg(
        net_flows=("signed_amount", "sum"),
    )

    # d. Combine a, b and c; keep every row that appears in any of them.
    monthly = (
        snap_monthly
        .merge(fee_monthly, on=KEYS, how="outer")
        .merge(flow_monthly, on=KEYS, how="outer")
    )
    number_cols = ["ending_aum", "clients", "fees", "fee_basis", "net_flows",
                   "alpha_num", "alpha_den"]
    monthly[number_cols] = monthly[number_cols].fillna(0)
    monthly["clients"] = monthly["clients"].astype(int)

    advisors = tables["dim_advisor"][["advisor_id", "advisor", "region"]]
    monthly = monthly.merge(advisors, on="advisor_id", how="left")
    monthly["year"] = monthly["month"].dt.year

    columns = [
        "month", "year", "client_tier", "advisor_id", "advisor", "region",
        "ending_aum", "clients", "fees", "fee_basis", "net_flows",
        "alpha_num", "alpha_den",
    ]
    return monthly[columns].sort_values(KEYS).reset_index(drop=True)


def client_snapshots(tables):
    """One row per client x month with names, tier, risk profile, advisor, region and benchmark.

    Columns: month, year, client_id, client_name, client_tier, risk_profile,
    advisor_id, advisor, region, benchmark, aum, return_ytd,
    benchmark_return_ytd, active_alpha_ytd, is_return_suspect.
    """
    # The file's own "month" column is the month number (1-12); replace it
    # with the first-of-month date, as in build_monthly().
    snap = (
        tables["fact_portfolio_snapshot"]
        .drop(columns="month")
        .rename(columns={"snapshot_date": "month"})
    )
    clients = tables["dim_client"][["client_id", "client_name", "client_tier", "risk_profile"]]
    advisors = tables["dim_advisor"][["advisor_id", "advisor", "region"]]
    benchmarks = tables["dim_benchmark"][["benchmark_id", "name"]].rename(
        columns={"name": "benchmark"}
    )

    out = (
        snap
        .merge(clients, on="client_id", how="left")
        .merge(advisors, on="advisor_id", how="left")
        .merge(benchmarks, on="benchmark_id", how="left")
    )
    columns = [
        "month", "year", "client_id", "client_name", "client_tier", "risk_profile",
        "advisor_id", "advisor", "region", "benchmark", "aum", "return_ytd",
        "benchmark_return_ytd", "active_alpha_ytd", "is_return_suspect",
    ]
    return out[columns].sort_values(["client_id", "month"]).reset_index(drop=True)
