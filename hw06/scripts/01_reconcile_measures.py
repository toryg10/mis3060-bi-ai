"""HW6 Part B: reconcile every Power BI measure to an independent pandas calculation.

Run from the hw06 folder in VS Code:   python scripts/01_reconcile_measures.py

Inputs
  data/*.csv                    the eight "Wildcat Capital Clean" tables (pandas side)
  reports/powerbi_values.csv    measure, slice, value  -- exported from Power BI DAX query view
Output
  reports/measure_reconciliation.csv
      measure, slice, powerbi_value, pandas_value, abs_diff, match

The pandas side never reads anything from Power BI. Each measure is recomputed from the CSVs
with the same business rule the DAX implements:
  * additive        (fees, flows)      -> plain sum over the slice
  * semi-additive   (aum balances)     -> sum at the LAST snapshot date that has data in the slice
  * non-additive    (rates, ratios)    -> recompute from additive parts, weight by aum
Tolerance: 0.01 for currency and counts, 0.0001 for ratios and bps; text must match exactly.
Exits with code 1 if any row does not match.
"""
from pathlib import Path
import sys

import numpy as np
import pandas as pd

HW = Path(__file__).resolve().parent.parent          # .../hw06
DATA = HW / "data"
REPORTS = HW / "reports"

# ---------------------------------------------------------------- load
snap = pd.read_csv(DATA / "fact_portfolio_snapshot.csv", parse_dates=["snapshot_date"])
fees = pd.read_csv(DATA / "fact_fees.csv", parse_dates=["fee_date"])
txns = pd.read_csv(DATA / "fact_transactions.csv", parse_dates=["txn_date"])
client = pd.read_csv(DATA / "dim_client.csv")
dates = pd.read_csv(DATA / "dim_date.csv", parse_dates=["date"])

tier = client.set_index("client_id")["client_tier"]
for df in (snap, fees, txns):
    df["client_tier"] = df["client_id"].map(tier)

CAL_START, CAL_END = dates["date"].min(), dates["date"].max()   # dim_date: 2020-01-01 .. 2024-12-31
# The "total" slice uses the dim_date range. That equals DAX's unfiltered grand total only if every fact
# date falls inside dim_date (true here; HW5 proved a 100% date match), so we assert it.
for _df, _col in ((snap, "snapshot_date"), (fees, "fee_date"), (txns, "txn_date")):
    assert _df[_col].between(CAL_START, CAL_END).all(), f"{_col} has dates outside dim_date"


# ---------------------------------------------------------------- slices
# A slice = a date window (what dim_date lets through) + an optional client_tier filter.
class Slice:
    def __init__(self, start, end, tier=None):
        self.start, self.end, self.tier = pd.Timestamp(start), pd.Timestamp(end), tier

    def shifted(self, offset):
        """Time-intelligence shift (SAMEPERIODLASTYEAR / DATEADD), clipped to the calendar like DAX."""
        s, e = self.start + offset, self.end + offset
        if e < CAL_START:
            return None
        return Slice(max(s, CAL_START), min(e, CAL_END), self.tier)

    def rows(self, df, date_col):
        m = df[date_col].between(self.start, self.end)
        if self.tier is not None:
            m &= df["client_tier"].eq(self.tier)
        return df[m]


def last_snapshot(sl):
    """Rows of the last snapshot date that has data in the slice (LASTNONBLANK)."""
    if sl is None:
        return snap.iloc[0:0]
    s = sl.rows(snap, "snapshot_date")
    if s.empty:
        return s
    return s[s["snapshot_date"].eq(s["snapshot_date"].max())]


def ending_aum(sl):
    s = last_snapshot(sl)
    return s["aum"].sum() if not s.empty else np.nan


def div(a, b):
    """DIVIDE(): blank (NaN) when the denominator is blank or 0."""
    return a / b if pd.notna(a) and pd.notna(b) and b != 0 else np.nan


def blank_sum(series):
    """SUM() in DAX returns BLANK, not 0, when there are no rows."""
    return series.sum() if len(series) else np.nan


def net_flows(sl):
    t = sl.rows(txns, "txn_date")
    if t.empty:
        return np.nan
    return t.loc[t["txn_type"].eq("Deposit"), "amount"].sum() - t.loc[t["txn_type"].eq("Withdrawal"), "amount"].sum()


def weighted_alpha(sl):
    s = last_snapshot(sl)
    s = s[s["is_return_suspect"].ne(1)]
    return div((s["aum"] * s["active_alpha_ytd"]).sum(), s["aum"].sum()) if not s.empty else np.nan


def alpha_signal(sl):
    a = weighted_alpha(sl)
    if pd.isna(a):
        return ""
    return "Outperforming" if a >= 0.02 else "Lagging" if a <= -0.02 else "In line"


def top10_share(sl):
    s = last_snapshot(sl)
    by_client = s.groupby("client_id")["aum"].sum()
    return div(by_client.nlargest(10).sum(), ending_aum(sl))


LY = pd.DateOffset(years=1)
PM = pd.DateOffset(months=1)

MEASURES = {
    "Total Fees":          lambda sl: blank_sum(sl.rows(fees, "fee_date")["amount"]),
    "Net Flows":           net_flows,
    "AUM (naive SUM)":     lambda sl: blank_sum(sl.rows(snap, "snapshot_date")["aum"]),
    "Ending AUM":          ending_aum,
    "Ending Clients":      lambda sl: last_snapshot(sl)["client_id"].nunique() or np.nan,
    "Avg AUM per Client":  lambda sl: div(ending_aum(sl), last_snapshot(sl)["client_id"].nunique()),
    "Ending AUM LY":       lambda sl: ending_aum(sl.shifted(-LY)),
    "AUM YoY %":           lambda sl: div(ending_aum(sl) - ending_aum(sl.shifted(-LY)), ending_aum(sl.shifted(-LY))),
    "Ending AUM PM":       lambda sl: ending_aum(sl.shifted(-PM)),
    "AUM MoM %":           lambda sl: div(ending_aum(sl) - ending_aum(sl.shifted(-PM)), ending_aum(sl.shifted(-PM))),
    "Avg Monthly AUM":     lambda sl: div(sl.rows(snap, "snapshot_date")["aum"].sum(),
                                          sl.rows(snap, "snapshot_date")["snapshot_date"].nunique()),
    "Fee Yield (bps)":     lambda sl: div(sl.rows(fees, "fee_date")["amount"].sum() * 12 * 10000,
                                          sl.rows(snap, "snapshot_date")["aum"].sum()),
    "Organic Growth Rate": lambda sl: div(net_flows(sl), ending_aum(sl.shifted(-LY))),
    "AUM-Weighted Alpha":  weighted_alpha,
    "Alpha Signal":        alpha_signal,
    "Top 10 Client Share": top10_share,
}

# Every measure's type is declared explicitly (no default), so its tolerance can never be picked by omission.
MEASURE_TYPE = {
    "Total Fees": "currency", "Net Flows": "currency", "AUM (naive SUM)": "currency",
    "Ending AUM": "currency", "Ending Clients": "count", "Avg AUM per Client": "currency",
    "Ending AUM LY": "currency", "AUM YoY %": "ratio", "Ending AUM PM": "currency", "AUM MoM %": "ratio",
    "Avg Monthly AUM": "currency", "Fee Yield (bps)": "ratio", "Organic Growth Rate": "ratio",
    "AUM-Weighted Alpha": "ratio", "Alpha Signal": "text", "Top 10 Client Share": "ratio",
}
TOLERANCE = {"currency": 0.01, "count": 0.01, "ratio": 0.0001}
assert set(MEASURE_TYPE) == set(MEASURES), "MEASURE_TYPE must cover exactly the keys of MEASURES"

# Required coverage (assignment Part B): every measure at the grand total; measures 0, 1, 4, 6-10 by year;
# measures 1, 3, 4, 7-11 by client tier for 2024; measure 5 for December 2024.
YEARS = range(2020, 2025)
TIERS = sorted(client["client_tier"].unique())
REQUIRED = (
    [(m, "total") for m in MEASURES]
    + [(m, f"year={y}") for m in ["AUM (naive SUM)", "Ending AUM", "Ending AUM LY", "AUM YoY %", "Avg Monthly AUM",
                                  "Fee Yield (bps)", "Organic Growth Rate", "AUM-Weighted Alpha", "Alpha Signal"]
       for y in YEARS]
    + [(m, f"tier={t} (2024)") for m in ["Ending AUM", "Avg AUM per Client", "Ending AUM LY", "AUM YoY %",
                                         "Fee Yield (bps)", "Organic Growth Rate", "AUM-Weighted Alpha",
                                         "Alpha Signal", "Top 10 Client Share"]
       for t in TIERS]
    + [(m, "month=2024-12") for m in ["Ending AUM", "Ending AUM PM", "AUM MoM %"]]
)


def parse_slice(label):
    """'total' | 'year=2023' | 'tier=HNW (2024)' | 'month=2024-12'  ->  Slice"""
    if label == "total":
        return Slice(CAL_START, CAL_END)
    kind, val = label.split("=", 1)
    if kind == "year":
        return Slice(f"{val}-01-01", f"{val}-12-31")
    if kind == "tier":
        name, year = val.split(" (")
        year = year.rstrip(")")
        return Slice(f"{year}-01-01", f"{year}-12-31", tier=name)
    if kind == "month":
        start = pd.Timestamp(f"{val}-01")
        return Slice(start, start + pd.offsets.MonthEnd(0))
    raise ValueError(f"Unknown slice: {label}")


# ---------------------------------------------------------------- compare
pbi = pd.read_csv(REPORTS / "powerbi_values.csv", keep_default_na=False, dtype=str)

# The export must contain every required (measure, slice) exactly once, and nothing unknown.
keys = list(zip(pbi["measure"], pbi["slice"]))
dupes = sorted({k for k in keys if keys.count(k) > 1})
missing = sorted(set(REQUIRED) - set(keys))
unknown = sorted(m for m in set(pbi["measure"]) if m not in MEASURES)
if dupes or missing or unknown:
    sys.exit(f"powerbi_values.csv is incomplete or invalid.\n  duplicates: {dupes}\n  missing: {missing}\n"
             f"  unknown measures: {unknown}")
print(f"Coverage: all {len(REQUIRED)} required (measure, slice) pairs present, no duplicates.")

out = []
for r in pbi.itertuples(index=False):
    pandas_value = MEASURES[r.measure](parse_slice(r.slice))
    if MEASURE_TYPE[r.measure] == "text":
        pbi_val, pd_val = r.value.strip(), str(pandas_value).strip()
        diff, ok = np.nan, pbi_val == pd_val
    else:
        pbi_val = float(r.value) if r.value.strip() != "" else np.nan
        pd_val = float(pandas_value) if pd.notna(pandas_value) else np.nan
        tol = TOLERANCE[MEASURE_TYPE[r.measure]]
        if np.isnan(pbi_val) and np.isnan(pd_val):          # both blank (e.g. 2020 has no prior year)
            diff, ok = 0.0, True
        elif np.isnan(pbi_val) or np.isnan(pd_val):
            diff, ok = np.nan, False
        else:
            diff = abs(pbi_val - pd_val)
            ok = diff <= tol
    out.append({"measure": r.measure, "slice": r.slice, "powerbi_value": pbi_val,
                "pandas_value": pd_val, "abs_diff": diff, "match": ok})

rec = pd.DataFrame(out)
rec.to_csv(REPORTS / "measure_reconciliation.csv", index=False, float_format="%.10f")

n, n_ok = len(rec), int(rec["match"].sum())
print(f"Reconciled {n} rows: {n_ok} match, {n - n_ok} do not.")
print(rec.groupby("measure", sort=False)["match"].agg(["count", "sum"]).rename(columns={"sum": "match"}).to_string())
if n_ok < n:
    print("\nMISMATCHES:")
    print(rec.loc[~rec["match"]].to_string(index=False))
    sys.exit(1)
print(f"\nALL {n} ROWS MATCH -> reports/measure_reconciliation.csv")
