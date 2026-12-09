"""Quick sanity check of the monthly table built by wildcat_data.py."""

import wildcat_data

tables = wildcat_data.load_tables()
monthly = wildcat_data.build_monthly(tables)

# 1. Size of the table
rows, cols = monthly.shape
print(f"1. Rows: {rows}   Columns: {cols}")

# 2. Column names
print("2. Columns:", ", ".join(monthly.columns))

# 3. First five rows
print("3. First five rows:")
print(monthly.head(5).to_string())

# 4. Date range
first = monthly["month"].min().strftime("%Y-%m-%d")
last = monthly["month"].max().strftime("%Y-%m-%d")
print(f"4. First month: {first}   Last month: {last}")

# 5. Duplicate keys (should be 0)
dupes = monthly.duplicated(subset=["month", "client_tier", "advisor_id"], keep=False).sum()
print(f"5. Rows sharing month + client_tier + advisor_id with another row: {dupes}")

# 6. Missing values (should be 0)
missing = monthly.isna().sum().sum()
print(f"6. Empty (missing) values in the whole table: {missing}")

# 7. KPIs for 2024 (all tiers, all regions)
y2024 = monthly[monthly["year"] == 2024]
print("7. KPIs for 2024 (all tiers, all regions):")
print(f"   Ending AUM:         {wildcat_data.money(wildcat_data.ending_aum(y2024))}")
print(f"   Total fees:         {wildcat_data.money(wildcat_data.total_fees(y2024))}")
print(f"   Net flows:          {wildcat_data.money(wildcat_data.net_flows(y2024))}")
print(f"   Effective fee rate: {wildcat_data.effective_fee_rate_bps(y2024):.1f} bps")
