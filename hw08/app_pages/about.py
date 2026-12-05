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
  recorded withdrawal. No clients left in 2024; in 2023, about 175 departures removed roughly
  $400M this way, so 2023's Market Change understates investment returns.
- **Suspect returns.** 3,875 of 129,547 monthly snapshots are flagged `is_return_suspect = 1`.
  They still count in AUM (the balance is real) but are **excluded from alpha**. Leaving them in
  would, for example, raise 2024 Retail alpha from 2.40% to 7.62%.
- **Region is the advisor's region**, not the client's address, as in my Power BI report.
- **Monthly grain.** Snapshots are month-start balances, so "Ending AUM" for a year is the
  December snapshot.
""")

st.header("Summary for the managing director")
st.info("AI-assisted summary: to be added in Part F (drafted with Claude from my verified 2024 "
        "numbers, then edited and audited).", icon=":material/smart_toy:")
