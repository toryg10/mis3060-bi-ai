"""HW7 Part A item 5: build data/growth_extract.csv from the clean Wildcat CSVs with pandas.

Run from the hw07 folder in VS Code:   python scripts/00_make_extract.py

Inputs   ../hw06/data/*.csv   the same eight "Wildcat Capital Clean" files the HW6 script reads
Output   data/growth_extract.csv
         one row per year x client_tier x region (75 rows)
         columns: year, client_tier, region, ending_aum, ending_aum_ly, net_flows, market_change

Rules (each mirrors the Power BI model and measures):
  * region      = dim_advisor[region], joined on the FACT row's own advisor_id
                  (fact_portfolio_snapshot -> dim_advisor and fact_transactions -> dim_advisor,
                  the same relationships as the model)
  * client_tier = dim_client[client_tier], joined on client_id
  * ending_aum  = BALANCE: aum on the year's December snapshot. Snapshots are dated the 1st of each
                  month, so December is YYYY-12-01 (the date [Ending AUM]'s LASTNONBLANK picks)
  * ending_aum_ly = the same balance one year earlier; blank for the first year in the data
  * net_flows   = FLOW: Deposit minus Withdrawal amounts, summed over the calendar year (txn_date),
                  the same definition as the [Net Flows] measure. "Advisory Fee" rows are NOT flows.
  * market_change = ending_aum - ending_aum_ly - net_flows; blank for the first year
Never add ending_aum or ending_aum_ly across years: they are point-in-time balances.
"""
from pathlib import Path

import pandas as pd

HW = Path(__file__).resolve().parent.parent          # .../hw07
SRC = HW.parent / "hw06" / "data"                     # same source files as Assignment 6
OUT = HW / "data" / "growth_extract.csv"

# ---------------------------------------------------------------- load
snap = pd.read_csv(SRC / "fact_portfolio_snapshot.csv", parse_dates=["snapshot_date"])
txns = pd.read_csv(SRC / "fact_transactions.csv", parse_dates=["txn_date"])
client = pd.read_csv(SRC / "dim_client.csv")
advisor = pd.read_csv(SRC / "dim_advisor.csv")

tier_of = client.set_index("client_id")["client_tier"]
region_of = advisor.set_index("advisor_id")["region"]

for df in (snap, txns):
    df["client_tier"] = df["client_id"].map(tier_of)
    df["region"] = df["advisor_id"].map(region_of)       # the fact row's own advisor, like the model
    assert df["client_tier"].notna().all(), "a fact row has a client_id missing from dim_client"
    assert df["region"].notna().all(), "a fact row has an advisor_id missing from dim_advisor"

KEYS = ["year", "client_tier", "region"]

# ---------------------------------------------------------------- full grid (every year x tier x region)
years = sorted(snap["snapshot_date"].dt.year.unique())
grid = pd.MultiIndex.from_product(
    [years, sorted(client["client_tier"].unique()), sorted(advisor["region"].unique())],
    names=KEYS,
).to_frame(index=False)

# ---------------------------------------------------------------- ending_aum (balance)
snap["year"] = snap["snapshot_date"].dt.year
last_date = snap.groupby("year")["snapshot_date"].max()          # last snapshot of each year
assert (last_date.dt.month == 12).all(), f"a year has no December snapshot:\n{last_date}"
dec = snap[snap["snapshot_date"].eq(snap["year"].map(last_date))]
ending = dec.groupby(KEYS, as_index=False)["aum"].sum().rename(columns={"aum": "ending_aum"})

# ---------------------------------------------------------------- ending_aum_ly (same balance, one year earlier)
ly = ending.assign(year=ending["year"] + 1).rename(columns={"ending_aum": "ending_aum_ly"})

# ---------------------------------------------------------------- net_flows (flow)
txns["year"] = txns["txn_date"].dt.year
sign = txns["txn_type"].map({"Deposit": 1, "Withdrawal": -1})     # every other type is not a flow
flows = (txns.assign(signed=txns["amount"] * sign)
             .dropna(subset=["signed"])
             .groupby(KEYS, as_index=False)["signed"].sum()
             .rename(columns={"signed": "net_flows"}))

# ---------------------------------------------------------------- assemble
out = (grid.merge(ending, on=KEYS, how="left")
           .merge(ly, on=KEYS, how="left")
           .merge(flows, on=KEYS, how="left"))
out["ending_aum"] = out["ending_aum"].fillna(0.0)    # a segment with no clients holds $0
out["net_flows"] = out["net_flows"].fillna(0.0)      # no deposits or withdrawals = $0 of flow
first_year = out["year"] == years[0]
out.loc[first_year, "ending_aum_ly"] = pd.NA          # no prior year in the data: leave blank
out.loc[~first_year, "ending_aum_ly"] = out.loc[~first_year, "ending_aum_ly"].fillna(0.0)
out["market_change"] = out["ending_aum"] - out["ending_aum_ly"] - out["net_flows"]   # NaN stays blank

out = out.sort_values(KEYS).reset_index(drop=True)

# ---------------------------------------------------------------- checks
expected_rows = len(years) * client["client_tier"].nunique() * advisor["region"].nunique()
assert len(out) == expected_rows == 75, f"expected 75 (= {expected_rows}) rows, got {len(out)}"
assert not out.duplicated(KEYS).any(), "duplicate year x tier x region rows"
assert out.loc[first_year, ["ending_aum_ly", "market_change"]].isna().all().all()
assert out.loc[~first_year, ["ending_aum_ly", "market_change"]].notna().all().all()
# the segment rows must add back to the firm totals computed straight from the facts
for y in years:
    firm_aum = dec.loc[dec["year"].eq(y), "aum"].sum()
    assert abs(out.loc[out["year"].eq(y), "ending_aum"].sum() - firm_aum) < 0.01, y
assert abs(out["net_flows"].sum() - (txns["amount"] * sign).sum()) < 0.01

OUT.parent.mkdir(parents=True, exist_ok=True)
out.to_csv(OUT, index=False, float_format="%.2f")

# ---------------------------------------------------------------- summary (balances are NOT added across years)
firm = out.groupby("year")[["ending_aum", "ending_aum_ly", "net_flows", "market_change"]].sum(min_count=1)
pd.set_option("display.float_format", "{:,.2f}".format)
print(f"Wrote {OUT.relative_to(HW)}: {len(out)} rows")
print("\nFirm totals by year (each balance summed across segments within one year only):")
print(firm.to_string())
