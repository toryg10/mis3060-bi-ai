"""HW7 Part D: reconcile every Power BI KPI on the dashboard to an independent pandas calculation.

Extends the Assignment 6 script (hw06/scripts/01_reconcile_measures.py): same inputs, same output
columns, same tolerances, with two additions -- a REGION slice (dim_advisor[region], joined on the fact
row's own advisor_id, like the model's relationships) and the new Market Change measure.

Run from the hw07 folder in VS Code:   python scripts/01_reconcile_kpis.py

Inputs
  ../hw06/data/*.csv            the eight "Wildcat Capital Clean" tables (same files as Assignment 6)
  reports/powerbi_values.csv    measure, slice, value  -- exported from Power BI DAX query view
                                (query: reports/export_powerbi_values.txt)
  data/growth_extract.csv       for the extract check (Part D item 3)
Output
  reports/kpi_reconciliation.csv
      measure, slice, powerbi_value, pandas_value, abs_diff, match

What is reconciled (all for 2024):
  * every Page 1 card at firm level: Ending AUM, AUM YoY %, Net Flows, Market Change, Organic Growth Rate
    (plus Ending AUM LY, the base of AUM YoY % and Market Change)
  * the flows / market split for each client tier and each region: Net Flows, Market Change
    (plus Ending AUM and Ending AUM LY, so the extract check can compare all four extract columns)
  * the Page 2 cards for one tier (Retail): Ending AUM, Ending Clients, Avg AUM per Client,
    Fee Yield (bps), AUM-Weighted Alpha, Alpha Signal
The pandas side never reads anything from Power BI. Tolerance: 0.01 for currency and counts,
0.0001 for ratios and bps; text must match exactly; blank = blank. Exits with code 1 if anything is
missing or does not match, or if the extract check fails.
"""
from pathlib import Path
import sys

import numpy as np
import pandas as pd

HW = Path(__file__).resolve().parent.parent           # .../hw07
DATA = HW.parent / "hw06" / "data"                     # same source files as Assignment 6
REPORTS = HW / "reports"
EXTRACT = HW / "data" / "growth_extract.csv"

# ---------------------------------------------------------------- load
snap = pd.read_csv(DATA / "fact_portfolio_snapshot.csv", parse_dates=["snapshot_date"])
fees = pd.read_csv(DATA / "fact_fees.csv", parse_dates=["fee_date"])
txns = pd.read_csv(DATA / "fact_transactions.csv", parse_dates=["txn_date"])
client = pd.read_csv(DATA / "dim_client.csv")
advisor = pd.read_csv(DATA / "dim_advisor.csv")
dates = pd.read_csv(DATA / "dim_date.csv", parse_dates=["date"])

tier_of = client.set_index("client_id")["client_tier"]
region_of = advisor.set_index("advisor_id")["region"]
for df in (snap, fees, txns):
    df["client_tier"] = df["client_id"].map(tier_of)
    df["region"] = df["advisor_id"].map(region_of)     # fact row's own advisor, like the model
    assert df["client_tier"].notna().all() and df["region"].notna().all(), "unmatched client or advisor"

CAL_START, CAL_END = dates["date"].min(), dates["date"].max()   # dim_date: 2020-01-01 .. 2024-12-31
for _df, _col in ((snap, "snapshot_date"), (fees, "fee_date"), (txns, "txn_date")):
    assert _df[_col].between(CAL_START, CAL_END).all(), f"{_col} has dates outside dim_date"


# ---------------------------------------------------------------- slices
class Slice:
    """A date window (what dim_date lets through) + optional client_tier and region filters."""

    def __init__(self, start, end, tier=None, region=None):
        self.start, self.end = pd.Timestamp(start), pd.Timestamp(end)
        self.tier, self.region = tier, region

    def shifted(self, offset):
        """SAMEPERIODLASTYEAR: shift the window, clipped to the calendar like DAX."""
        s, e = self.start + offset, self.end + offset
        if e < CAL_START:
            return None
        return Slice(max(s, CAL_START), min(e, CAL_END), self.tier, self.region)

    def rows(self, df, date_col):
        m = df[date_col].between(self.start, self.end)
        if self.tier is not None:
            m &= df["client_tier"].eq(self.tier)
        if self.region is not None:
            m &= df["region"].eq(self.region)
        return df[m]


def last_snapshot(sl):
    """Rows of the last snapshot date that has data in the slice (LASTNONBLANK)."""
    if sl is None:
        return snap.iloc[0:0]
    s = sl.rows(snap, "snapshot_date")
    return s[s["snapshot_date"].eq(s["snapshot_date"].max())] if not s.empty else s


def ending_aum(sl):
    s = last_snapshot(sl)
    return s["aum"].sum() if not s.empty else np.nan


def div(a, b):
    """DIVIDE(): blank (NaN) when the denominator is blank or 0."""
    return a / b if pd.notna(a) and pd.notna(b) and b != 0 else np.nan


def blank_sum(series):
    """SUM() in DAX returns BLANK, not 0, when there are no rows."""
    return series.sum() if len(series) else np.nan


def dax_minus(a, b):
    """DAX subtraction: blank - blank = blank; otherwise a blank operand counts as 0."""
    if pd.isna(a) and pd.isna(b):
        return np.nan
    return (0.0 if pd.isna(a) else a) - (0.0 if pd.isna(b) else b)


def net_flows(sl):
    """[Deposit] - [Withdraws]: each is a SUM that is blank when it has no rows."""
    t = sl.rows(txns, "txn_date")
    return dax_minus(blank_sum(t.loc[t["txn_type"].eq("Deposit"), "amount"]),
                     blank_sum(t.loc[t["txn_type"].eq("Withdrawal"), "amount"]))


def market_change(sl):
    """IF ( ISBLANK ( [Ending AUM LY] ), BLANK (), ( [Ending AUM] - [Ending AUM LY] ) - [Net Flows] )"""
    ly = ending_aum(sl.shifted(-LY))
    if pd.isna(ly):
        return np.nan
    return dax_minus(dax_minus(ending_aum(sl), ly), net_flows(sl))   # blank Ending AUM / Net Flows count as 0


def weighted_alpha(sl):
    s = last_snapshot(sl)
    s = s[s["is_return_suspect"].fillna(0).eq(0)]   # DAX: is_return_suspect = 0 (blank = 0 is true)
    return div((s["aum"] * s["active_alpha_ytd"]).sum(), s["aum"].sum()) if not s.empty else np.nan


def alpha_signal(sl):
    a = weighted_alpha(sl)
    if pd.isna(a):
        return ""
    return "Outperforming" if a >= 0.02 else "Lagging" if a <= -0.02 else "In line"


LY = pd.DateOffset(years=1)

MEASURES = {
    "Ending AUM":          ending_aum,
    "Ending AUM LY":       lambda sl: ending_aum(sl.shifted(-LY)),
    "AUM YoY %":           lambda sl: div(dax_minus(ending_aum(sl), ending_aum(sl.shifted(-LY))), ending_aum(sl.shifted(-LY))),
    "Net Flows":           net_flows,
    "Market Change":       market_change,
    "Organic Growth Rate": lambda sl: div(net_flows(sl), ending_aum(sl.shifted(-LY))),
    "Ending Clients":      lambda sl: last_snapshot(sl)["client_id"].nunique() or np.nan,
    "Avg AUM per Client":  lambda sl: div(ending_aum(sl), last_snapshot(sl)["client_id"].nunique()),
    "Fee Yield (bps)":     lambda sl: div(blank_sum(sl.rows(fees, "fee_date")["amount"]) * 12 * 10000,
                                          sl.rows(snap, "snapshot_date")["aum"].sum()),
    "AUM-Weighted Alpha":  weighted_alpha,
    "Alpha Signal":        alpha_signal,
}
MEASURE_TYPE = {
    "Ending AUM": "currency", "Ending AUM LY": "currency", "AUM YoY %": "ratio", "Net Flows": "currency",
    "Market Change": "currency", "Organic Growth Rate": "ratio", "Ending Clients": "count",
    "Avg AUM per Client": "currency", "Fee Yield (bps)": "ratio", "AUM-Weighted Alpha": "ratio",
    "Alpha Signal": "text",
}
TOLERANCE = {"currency": 0.01, "count": 0.01, "ratio": 0.0001}
assert set(MEASURE_TYPE) == set(MEASURES), "MEASURE_TYPE must cover exactly the keys of MEASURES"

# Required coverage (assignment Part D item 2), all for 2024
TIERS = sorted(client["client_tier"].unique())
REGIONS = sorted(advisor["region"].unique())
PAGE2_TIER = "Retail"
SPLIT = ["Ending AUM", "Ending AUM LY", "Net Flows", "Market Change"]
REQUIRED = (
    [(m, "year=2024") for m in ["Ending AUM", "Ending AUM LY", "AUM YoY %", "Net Flows", "Market Change",
                                "Organic Growth Rate"]]
    + [(m, f"tier={t} (2024)") for m in SPLIT for t in TIERS]
    + [(m, f"region={r} (2024)") for m in SPLIT for r in REGIONS]
    + [(m, f"tier={PAGE2_TIER} (2024)") for m in ["Ending Clients", "Avg AUM per Client", "Fee Yield (bps)",
                                                  "AUM-Weighted Alpha", "Alpha Signal"]]
)


def parse_slice(label):
    """'year=2024' | 'tier=HNW (2024)' | 'region=West (2024)'  ->  Slice"""
    kind, val = label.split("=", 1)
    if kind == "year":
        return Slice(f"{val}-01-01", f"{val}-12-31")
    name, year = val.split(" (")
    year = year.rstrip(")")
    if kind == "tier":
        return Slice(f"{year}-01-01", f"{year}-12-31", tier=name)
    if kind == "region":
        return Slice(f"{year}-01-01", f"{year}-12-31", region=name)
    raise ValueError(f"Unknown slice: {label}")


# ---------------------------------------------------------------- compare
pbi = pd.read_csv(REPORTS / "powerbi_values.csv", keep_default_na=False, dtype=str)

keys = list(zip(pbi["measure"], pbi["slice"]))
dupes = sorted({k for k in keys if keys.count(k) > 1})
missing = sorted(set(REQUIRED) - set(keys))
unknown = sorted(m for m in set(pbi["measure"]) if m not in MEASURES)
VALID_SLICES = ({"year=2024"} | {f"tier={t} (2024)" for t in TIERS} | {f"region={r} (2024)" for r in REGIONS})
bad_slices = sorted(set(pbi["slice"]) - VALID_SLICES)
if dupes or missing or unknown or bad_slices:
    sys.exit(f"powerbi_values.csv is incomplete or invalid.\n  duplicates: {dupes}\n  missing: {missing}\n"
             f"  unknown measures: {unknown}\n  unknown slices: {bad_slices}")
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
        if np.isnan(pbi_val) and np.isnan(pd_val):
            diff, ok = 0.0, True
        elif np.isnan(pbi_val) or np.isnan(pd_val):
            diff, ok = np.nan, False
        else:
            diff = abs(pbi_val - pd_val)
            ok = diff <= tol
    out.append({"measure": r.measure, "slice": r.slice, "powerbi_value": pbi_val,
                "pandas_value": pd_val, "abs_diff": diff, "match": ok})

rec = pd.DataFrame(out)
rec.to_csv(REPORTS / "kpi_reconciliation.csv", index=False, float_format="%.10f")

n, n_ok = len(rec), int(rec["match"].sum())
print(f"Reconciled {n} rows: {n_ok} match, {n - n_ok} do not.")
print(rec.groupby("measure", sort=False)["match"].agg(["count", "sum"]).rename(columns={"sum": "match"}).to_string())
failed = n_ok < n
if failed:
    print("\nMISMATCHES:")
    print(rec.loc[~rec["match"]].to_string(index=False))

# ---------------------------------------------------------------- extract check (Part D item 3)
# The 2024 rows of data/growth_extract.csv, summed to tier and to region, must equal the tier and region
# rows of kpi_reconciliation.csv. Balances are summed across segments WITHIN 2024 only (never across years).
ext = pd.read_csv(EXTRACT)
ext24 = ext[ext["year"].eq(2024)]
col_of = {"Ending AUM": "ending_aum", "Ending AUM LY": "ending_aum_ly",
          "Net Flows": "net_flows", "Market Change": "market_change"}
checks = []
# loop over the EXPECTED segments (not just those present in the extract), plus the firm total
groups = ([("tier", "client_tier", t) for t in TIERS] + [("region", "region", r) for r in REGIONS]
          + [("year", None, "2024")])
for kind, key, name in groups:
    seg = ext24 if key is None else ext24[ext24[key].eq(name)]
    label = "year=2024" if key is None else f"{kind}={name} (2024)"
    for measure, col in col_of.items():
        row = rec[(rec["measure"] == measure) & (rec["slice"] == label)]
        if seg.empty or len(row) != 1:
            checks.append({"check": f"{measure} {label}", "extract_sum": np.nan, "reconciliation_pandas": np.nan,
                           "reconciliation_powerbi": np.nan, "abs_diff": np.nan, "match": False})
            continue
        ext_sum = seg[col].sum()
        pd_v, pbi_v = row["pandas_value"].iloc[0], row["powerbi_value"].iloc[0]
        tol = 0.01 * len(seg)          # the extract is written with 2 decimals: 0.01 rounding margin per row
        d = max(abs(ext_sum - pd_v), abs(ext_sum - pbi_v))
        checks.append({"check": f"{measure} {label}", "extract_sum": ext_sum, "reconciliation_pandas": pd_v,
                       "reconciliation_powerbi": pbi_v, "abs_diff": d, "match": d <= tol})
chk = pd.DataFrame(checks)
n_chk, n_chk_ok = len(chk), int(chk["match"].sum())
print(f"\nExtract check: {n_chk_ok} of {n_chk} tier/region/firm sums of growth_extract.csv (2024) match "
      f"kpi_reconciliation.csv (largest difference {chk['abs_diff'].max():.4f}).")
if n_chk_ok < n_chk:
    print(chk.loc[~chk["match"]].to_string(index=False))
    failed = True

if failed:
    sys.exit(1)
print(f"\nALL {n} ROWS MATCH -> reports/kpi_reconciliation.csv; extract check passed.")
