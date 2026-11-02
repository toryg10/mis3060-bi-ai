"""HW5 Parts A, B, C and E evidence: row counts, primary-key uniqueness, foreign-key integrity,
date-join check, fact-table grain checks and measure checks.

Run from VS Code:  python hw05_01_keys_grain.py
Output is printed and saved to keys_grain_output.txt next to this script.
"""
from pathlib import Path
import sys
import pandas as pd

HERE = Path(__file__).resolve().parent
# Works whether this file sits in 03_Drafts/ or hw05/scripts/
candidates = [HERE.parent / "hw05" / "data", HERE.parent / "data", HERE / "data"]
DATA = next((p for p in candidates if (p / "dim_date.csv").exists()), None)
if DATA is None:
    sys.exit("Could not find hw05/data/. Check the folder location.")

lines = []
def say(msg=""):
    print(msg)
    lines.append(str(msg))

t = {f.stem: pd.read_csv(f) for f in sorted(DATA.glob("*.csv"))}
failures = []

# ---------- Row counts must match the HW5 handout ----------
say("=== ROW / COLUMN COUNTS vs HANDOUT ===")
expected = {
    "dim_advisor": (25, 7), "dim_benchmark": (8, 4), "dim_client": (2500, 14),
    "dim_date": (1827, 12), "dim_security": (500, 8), "fact_fees": (122197, 8),
    "fact_portfolio_snapshot": (129547, 14), "fact_transactions": (298572, 10),
}
for tbl, shape in expected.items():
    if tbl not in t:
        say(f"{tbl}: MISSING -> FAIL"); failures.append(f"missing {tbl}"); continue
    ok = t[tbl].shape == shape
    say(f"{tbl}: rows={t[tbl].shape[0]:,} cols={t[tbl].shape[1]} expected={shape[0]:,} x {shape[1]} -> {'PASS' if ok else 'FAIL'}")
    if not ok: failures.append(f"shape {tbl}")
say()

# ---------- Part A: primary keys ----------
say("=== PRIMARY KEYS (must be unique and never blank) ===")
pks = {
    "dim_advisor": "advisor_id", "dim_benchmark": "benchmark_id",
    "dim_client": "client_id", "dim_date": "date_id",
    "dim_security": "security_id", "fact_fees": "fee_id",
    "fact_portfolio_snapshot": "snapshot_id", "fact_transactions": "txn_id",
}
for tbl, col in pks.items():
    s = t[tbl][col]
    ok = s.is_unique and s.notna().all()
    say(f"{tbl}[{col}]: rows={len(s):,} unique={s.nunique():,} blanks={s.isna().sum()} -> {'PASS' if ok else 'FAIL'}")
    if not ok: failures.append(f"PK {tbl}")
# dim_date[date] is also unique - it is the column the facts actually join on
s = t["dim_date"]["date"]
say(f"dim_date[date] (alternate key, used by the date joins): unique={s.is_unique} blanks={s.isna().sum()}")
if not (s.is_unique and s.notna().all()): failures.append("dim_date[date] not unique")

# ---------- Part A: foreign keys ----------
say("\n=== FOREIGN KEYS (every non-blank value must exist in the parent) ===")
fks = [
    ("dim_client", "advisor_id", "dim_advisor", "advisor_id"),
    ("dim_security", "benchmark_id", "dim_benchmark", "benchmark_id"),
    ("fact_fees", "client_id", "dim_client", "client_id"),
    ("fact_fees", "advisor_id", "dim_advisor", "advisor_id"),
    ("fact_fees", "fee_date", "dim_date", "date"),
    ("fact_portfolio_snapshot", "client_id", "dim_client", "client_id"),
    ("fact_portfolio_snapshot", "advisor_id", "dim_advisor", "advisor_id"),
    ("fact_portfolio_snapshot", "benchmark_id", "dim_benchmark", "benchmark_id"),
    ("fact_portfolio_snapshot", "snapshot_date", "dim_date", "date"),
    ("fact_transactions", "client_id", "dim_client", "client_id"),
    ("fact_transactions", "advisor_id", "dim_advisor", "advisor_id"),
    ("fact_transactions", "security_id", "dim_security", "security_id"),
    ("fact_transactions", "txn_date", "dim_date", "date"),
]
for child, ccol, parent, pcol in fks:
    vals = t[child][ccol]
    blanks = vals.isna().sum()
    orphans = (~vals.dropna().isin(t[parent][pcol])).sum()
    say(f"{child}[{ccol}] -> {parent}[{pcol}]: blanks={blanks:,} orphans={orphans:,} -> {'PASS' if orphans == 0 else 'FAIL'}")
    if orphans: failures.append(f"FK {child}[{ccol}]")

# Why the date join uses dim_date[date], not date_id
say("\n=== DATE JOIN CHECK ===")
for child, ccol in [("fact_fees", "fee_date"), ("fact_portfolio_snapshot", "snapshot_date"), ("fact_transactions", "txn_date")]:
    v = t[child][ccol]
    say(f"{child}[{ccol}]: sample={v.iloc[0]!r}, matches dim_date[date]={v.isin(t['dim_date']['date']).mean():.0%}, "
        f"matches dim_date[date_id]={v.isin(t['dim_date']['date_id'].astype(str)).mean():.0%}")

# Blank security_id: which transaction types?
say("\n=== BLANK security_id BY txn_type (Part E a) ===")
tx = t["fact_transactions"]
say(tx.assign(security_blank=tx["security_id"].isna())
      .groupby(["txn_type", "security_blank"]).size().to_string())

# advisor_id on facts vs dim_client (Part E b)
say("\n=== DOES FACT advisor_id ALWAYS EQUAL THE CLIENT'S advisor_id? (Part E b) ===")
cl = t["dim_client"][["client_id", "advisor_id"]].rename(columns={"advisor_id": "client_advisor"})
for f in ["fact_fees", "fact_portfolio_snapshot", "fact_transactions"]:
    m = t[f].merge(cl, on="client_id", how="left")
    diff = (m["advisor_id"] != m["client_advisor"]).sum()
    say(f"{f}: rows where fact advisor differs from client's current advisor = {diff:,} ({diff/len(m):.1%})")

# ---------- Part B: grain ----------
say("\n=== GRAIN CHECKS (no duplicates at the stated grain) ===")
grains = {
    "fact_fees": ["client_id", "fee_date"],
    "fact_portfolio_snapshot": ["client_id", "snapshot_date"],
    "fact_transactions": ["txn_id"],
}
for f, cols in grains.items():
    dups = t[f].duplicated(subset=cols).sum()
    say(f"{f} unique on {cols}: duplicates={dups:,} -> {'PASS' if dups == 0 else 'FAIL'}")
    if dups: failures.append(f"grain {f}")
n_months = t["fact_portfolio_snapshot"]["snapshot_date"].nunique()
n_clients = t["fact_portfolio_snapshot"]["client_id"].nunique()
say(f"fact_portfolio_snapshot: {len(t['fact_portfolio_snapshot']):,} rows vs {n_clients:,} clients x {n_months} months = "
    f"{n_clients * n_months:,} -> not every client has every month (joins/leaves), so the grain is 'at most one per client per month'")
per_day = tx.groupby(["client_id", "txn_date"]).size().max()
say(f"fact_transactions: max transactions for one client on one day = {per_day} -> grain is the transaction, not the client-day")

# ---------- Part C: facts that drive the measure classifications ----------
say("\n=== MEASURE CHECKS (Part C) ===")
fe, sn, d = t["fact_fees"], t["fact_portfolio_snapshot"], t["dim_date"]
calc = fe["aum_basis"] * fe["bps_charged"] / 10000 / 12
say(f"fact_fees amount = aum_basis x bps_charged / 10000 / 12 (within $1): {((calc - fe['amount']).abs() < 1).mean():.1%} of rows")
m = fe.merge(sn, left_on=["client_id", "fee_date"], right_on=["client_id", "snapshot_date"])
say(f"fact_fees aum_basis equals that month's snapshot aum: {((m['aum_basis'] - m['aum']).abs() < 0.01).mean():.1%} of {len(m):,} matched rows")
alpha = sn["return_ytd"] - sn["benchmark_return_ytd"] - sn["active_alpha_ytd"]
say(f"active_alpha_ytd = return_ytd - benchmark_return_ytd: {(alpha.abs() < 1e-5).mean():.1%} of rows")
say(f"fact_transactions amount < 0 on any row: {(tx['amount'] < 0).any()}  (direction comes from txn_type, not the sign)")
say(tx.groupby("txn_type")["amount"].agg(["count", "min", "max"]).round(2).to_string())
snapdays = d[d["date"].isin(sn["snapshot_date"])]
say(f"snapshot dates: {sn['snapshot_date'].nunique()} distinct, {sn['snapshot_date'].min()} to {sn['snapshot_date'].max()}, "
    f"flagged is_month_end in dim_date: {int(snapdays['is_month_end'].sum())}")
say(f"is_return_suspect = 1 on {int(sn['is_return_suspect'].sum()):,} rows; max return_ytd on those rows = {sn.loc[sn['is_return_suspect']==1,'return_ytd'].max():.2f}")

say(f"\n=== SUMMARY: {'ALL CHECKS PASSED' if not failures else 'FAILED: ' + ', '.join(failures)} ===")
out = HERE / "keys_grain_output.txt"
out.write_text("\n".join(lines), encoding="utf-8")
print(f"\nSaved to {out}")
if failures:
    sys.exit(1)
