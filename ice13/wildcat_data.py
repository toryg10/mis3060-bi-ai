"""Data layer for the Wildcat Streamlit dashboard.

load_tables()  -> reads the CSV files into pandas tables
build_monthly() -> one row per month x client_tier x advisor_id

Business rule: AUM is a balance. It may be added across clients within one
month, but never across months.
"""

from pathlib import Path

import pandas as pd

# Folder holding the CSVs: data/wildcat next to this file (no absolute paths).
DATA_DIR = Path(__file__).resolve().parent / "data" / "wildcat"

# File name (without .csv) -> columns to read as dates.
TABLES = {
    "dim_client": [],
    "dim_advisor": [],
    "fact_portfolio_snapshot": ["snapshot_date"],
    "fact_fees": ["fee_date"],
    "fact_transactions": ["txn_date"],
}

KEYS = ["month", "client_tier", "advisor_id"]


def load_tables():
    """Read the five CSV files and return them in a dictionary keyed by file name."""
    tables = {}
    for name, date_cols in TABLES.items():
        tables[name] = pd.read_csv(DATA_DIR / f"{name}.csv", parse_dates=date_cols)

    advisors = tables["dim_advisor"]
    advisors["advisor"] = advisors["first_name"] + " " + advisors["last_name"]
    return tables


def _add_tier(df, clients):
    """Attach each row's client_tier from dim_client, matching on client_id."""
    return df.merge(clients[["client_id", "client_tier"]], on="client_id", how="left")


def build_monthly(tables):
    """Return one row per month x client_tier x advisor_id with AUM, fees and flows."""
    clients = tables["dim_client"]

    # a. Snapshots: total AUM and number of clients per month/tier/advisor.
    snaps = _add_tier(tables["fact_portfolio_snapshot"], clients)
    snaps["month"] = snaps["snapshot_date"]
    aum = snaps.groupby(KEYS, as_index=False).agg(
        ending_aum=("aum", "sum"),          # summed across clients in ONE month only
        clients=("client_id", "nunique"),
    )

    # b. Fees: total fees charged and the AUM they were charged on.
    fees_raw = _add_tier(tables["fact_fees"], clients)
    fees_raw["month"] = fees_raw["fee_date"]
    fees = fees_raw.groupby(KEYS, as_index=False).agg(
        fees=("amount", "sum"),
        fee_basis=("aum_basis", "sum"),
    )

    # c. Transactions: net money in (deposits) minus money out (withdrawals).
    txns = tables["fact_transactions"]
    txns = txns[txns["txn_type"].isin(["Deposit", "Withdrawal"])].copy()
    txns = _add_tier(txns, clients)
    # First day of the month, same datetime type as snapshot_date and fee_date.
    txns["month"] = txns["txn_date"].dt.to_period("M").dt.to_timestamp()
    txns["signed_amount"] = txns["amount"].where(
        txns["txn_type"] == "Deposit", -txns["amount"]
    )
    flows = txns.groupby(KEYS, as_index=False).agg(net_flows=("signed_amount", "sum"))

    # d. Combine: keep a row if it appears in any of the three tables.
    monthly = aum.merge(fees, on=KEYS, how="outer").merge(flows, on=KEYS, how="outer")
    number_cols = ["ending_aum", "clients", "fees", "fee_basis", "net_flows"]
    monthly[number_cols] = monthly[number_cols].fillna(0)
    monthly["clients"] = monthly["clients"].astype(int)

    monthly = monthly.merge(
        tables["dim_advisor"][["advisor_id", "advisor", "region"]],
        on="advisor_id",
        how="left",
    )
    monthly["year"] = monthly["month"].dt.year

    columns = [
        "month", "year", "client_tier", "advisor_id", "advisor", "region",
        "ending_aum", "clients", "fees", "fee_basis", "net_flows",
    ]
    return monthly[columns].sort_values(KEYS).reset_index(drop=True)


# ---------------------------------------------------------------------------
# KPI functions: each takes an already-filtered monthly table, returns one number
# ---------------------------------------------------------------------------

def ending_aum(df):
    """AUM in the last month that has any AUM. Never adds AUM across months."""
    with_aum = df[df["ending_aum"] > 0]
    if with_aum.empty:
        return 0.0
    last_month = with_aum["month"].max()
    return float(df.loc[df["month"] == last_month, "ending_aum"].sum())


def total_fees(df):
    """Sum of all fees charged."""
    return float(df["fees"].sum())


def net_flows(df):
    """Deposits minus withdrawals."""
    return float(df["net_flows"].sum())


def effective_fee_rate_bps(df):
    """Annualized fee rate in basis points, recomputed from sums (never averaged)."""
    basis = df["fee_basis"].sum()
    if basis == 0:
        return float("nan")
    return float(df["fees"].sum() * 12 * 10_000 / basis)


def money(x):
    """Format a number as $12.73B, $48.7M or $512K (negatives get a leading minus)."""
    sign = "-" if x < 0 else ""
    x = abs(x)
    if x >= 1e9:
        return f"{sign}${x / 1e9:.2f}B"
    if x >= 1e6:
        return f"{sign}${x / 1e6:.1f}M"
    return f"{sign}${x / 1e3:.0f}K"
