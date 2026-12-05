"""About: KPI definitions, data limitations and the audited AI-assisted summary."""

import streamlit as st

from app_pages.common import filter_caption

filter_caption("The definitions and the summary below do not change with the filters.")

st.title("How the numbers are built, and where they stop")

st.header("KPI definitions")
st.markdown("""
Each KPI is one function in `wildcat/metrics.py`, mirroring my Assignment 6 measures (the same
measures behind my Assignment 7 Power BI report). All are tested in `tests/test_metrics.py`.

| KPI | Definition | Type |
|---|---|---|
| **Ending AUM** | Sum of client AUM in the **last month** of the selection | Balance: never summed across months |
| **Ending AUM LY** | Ending AUM in December of the prior year | Balance |
| **AUM YoY %** | (Ending AUM − Ending AUM LY) ÷ Ending AUM LY | Rate |
| **Net Flows** | Deposits − Withdrawals (dividends, buys and sells excluded) | Flow: summed |
| **Market Change** | (Ending AUM − Ending AUM LY) − Net Flows | Derived |
| **Organic Growth Rate** | Net Flows ÷ Ending AUM LY | Rate |
| **Total Fees** | Sum of fee amounts | Flow: summed |
| **Effective Fee Rate (bps)** | Fees × 12 × 10,000 ÷ sum of fee basis | Rate, recomputed from sums |
| **Fee Yield (bps)** | Fees × 12 × 10,000 ÷ sum of monthly AUM | Rate, recomputed from sums |
| **Ending Clients** | Clients with a snapshot in the last month | Balance |
| **Avg AUM per Client** | Ending AUM ÷ Ending Clients | Rate of two balances |
| **AUM-Weighted Alpha** | Σ(AUM × active alpha YTD) ÷ Σ AUM in the last month, **suspect returns excluded** | Balance-weighted |
| **Alpha Signal** | Outperforming if alpha ≥ +2%, Lagging if ≤ −2%, otherwise In line | Label |
| **Gap vs. firm** | Advisor effective fee rate − firm effective fee rate (same filters) | Rate difference |
| **Advisor flag** | Above / Below firm when the gap is more than 2 bps either way | Label |

Rates are always recomputed from sums, never averaged. The first year in the data (2020) has no
prior year, so Ending AUM LY, AUM YoY %, Market Change and Organic Growth show **n/a**, not zero.
""")

st.header("Data limitations")
st.markdown("""
- **Synthetic data.** Wildcat Capital is a made-up firm. The data is realistic in shape but
  describes no real clients or advisors.
- **Market Change is a residual.** It is whatever part of the AUM change net flows don't explain:
  investment returns, but also advisory fees taken from accounts and clients who leave without a
  recorded withdrawal. No clients left in 2024. In 2023, 175 clients who held $400.4M in
  December 2022 had no December 2023 balance and no matching withdrawal, so 2023's Market Change
  understates investment returns by roughly that amount.
- **Balance dates vs. flow dates.** Snapshots are taken on the 1st of each month, so a year's
  Ending AUM is the **December 1** balance, while Net Flows cover **January 1 to December 31**.
  December's flows therefore fall into Market Change. I kept this definition because it is the
  one my Assignment 6 and 7 numbers use; changing it would break the reconciliation.
- **Post-departure transactions.** 2023 has $13.4M of deposits and $11.8M of withdrawals
  (+$1.6M net) flagged `is_post_departure_txn = 1`. They are kept in Net Flows, as in my
  Assignment 6 measure. There are none in 2024.
- **Suspect returns.** 3,875 of 129,547 monthly snapshots are flagged `is_return_suspect = 1`.
  They still count in AUM (the balance is real) but are **excluded from alpha**. Leaving them in
  would, for example, raise 2024 Retail alpha from 2.40% to 7.62%.
- **Region is the advisor's region**, not the client's address, as in my Power BI report.
- **Client Explorer lists clients with a year-end balance.** Clients who left during the year
  (162 in 2023) are not in the list, matching how Ending AUM and Ending Clients are counted.
""")

st.header("Summary for the managing director")
st.caption(":material/smart_toy: **AI-assisted and audited.** Drafted by Claude from my verified "
           "2024 numbers (firm level, all tiers and regions), then edited and checked number by "
           "number against `wildcat/metrics.py`. Static text, no live AI call.")

SUMMARY = """Wildcat Capital ended 2024 with $12.73 billion in assets under management, up 19.6% from $10.64 billion a year earlier. Almost all of the $2.08 billion increase came from markets: market change added $2.01 billion (96%), while net new money (deposits minus withdrawals) added only $77.5 million, an organic growth rate of 0.73%. Retail is the exception: 52% of its growth came from new money, compared with 6% for HNW and under 1% for UHNW clients. Every region grew mainly from markets, with new money supplying under 5% of growth in each. The firm earned $48.7 million in fees, an effective fee rate of 45.5 basis points. AUM-weighted alpha was 1.45%, in line with benchmarks, while Retail clients outperformed at 2.40%. In short, 2024's growth came from markets rather than new clients, and new money was a large share of growth only in Retail."""

with st.container(border=True):
    st.markdown(SUMMARY.replace("$", "\\$"))

st.subheader("Audit table")
st.markdown("""
Every number in the summary, the function that produces it, and the test or reconciliation row
that verifies it. "HW7 rec" = `hw07/reports/kpi_reconciliation.csv` (Power BI vs. pandas, all match).

| Number in summary | Metric function (`wildcat/metrics.py`) | Verified by |
|---|---|---|
| \\$12.73B Ending AUM | `ending_aum()` | `test_2024_firm_kpis` · HW7 rec: Ending AUM, year=2024 |
| 19.6% up from \\$10.64B | `growth_split()` → `aum_yoy_pct`, `ending_aum_ly` | `test_2024_growth_split` · HW7 rec: AUM YoY %, Ending AUM LY |
| \\$2.08B increase | `growth_split()` → Ending AUM − Ending AUM LY | `test_2024_growth_split` (flows + market change = total change) |
| \\$2.01B market change (96%) | `growth_split()` → `market_change` | `test_2024_growth_split` · HW7 rec: Market Change, year=2024 |
| \\$77.5M net new money | `net_flows()` | `test_2024_firm_kpis` · HW7 rec: Net Flows, year=2024 |
| 0.73% organic growth | `growth_split()` → `organic_growth` | `test_2024_growth_split` · HW7 rec: Organic Growth Rate |
| Retail 52% from new money | `growth_split()` on Retail: 44.2M ÷ (44.2M + 41.5M) | `test_retail_tier_2024` (net flows, market change) |
| HNW 6%, UHNW under 1% | `growth_split()` per tier (6.0%, 0.5%) | HW7 rec: Net Flows and Market Change, tier=HNW / UHNW |
| Under 5% in each region | `growth_split()` per region (2.7% to 4.4%) | `test_northeast_region_2024` (4.4%, the highest) · HW7 rec: region rows |
| \\$48.7M fees | `total_fees()` | `test_2024_firm_kpis` (ICE 13 Checkpoint 2b) |
| 45.5 bps effective fee rate | `effective_fee_rate_bps()` | `test_2024_firm_kpis` (ICE 13 Checkpoint 2b) |
| 1.45% alpha, in line | `weighted_alpha()`, `alpha_signal()` | `test_2024_fee_yield_and_alpha` · HW6 rec: AUM-Weighted Alpha, year=2024 |
| Retail alpha 2.40% (outperforming) | `weighted_alpha()`, `alpha_signal()` | `test_retail_tier_2024` · `test_trap_suspect_returns_are_excluded_from_alpha` · HW7 rec |

**What the audit changed:** Claude's draft said new money supplied "3-4%" of growth in every
region (carried over from my Power BI subtitle). The exact shares are 2.7% (West) to 4.4%
(Northeast), so I changed it to "under 5% in each". I also removed Claude's closing advice
("winning new money outside Retail would make it more resilient"), because the data shows where
growth came from, not what would make the firm more resilient, and replaced it with a factual
closing sentence.
""")
