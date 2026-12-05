# HW8 App Spec: Wildcat Capital Insights (Streamlit)

**Source design:** my Assignment 7 Power BI report (`hw07/dashboard/hw07.pbix`), two pages: **Growth Drivers** and **Segment Detail** (drill-through). Screenshots: `design/pbi_page1_growth_drivers.png`, `design/pbi_page2_segment_detail.png`.

**Managing director's request:** *"Give us one app where we can see how the firm, each advisor and each client is doing, and trust the numbers."*

**Truth the app must match:** my Assignment 6 verified KPI values, which my Assignment 7 report also matches (HW7 reconciliation: all 43 rows match). 2024 firm level: Ending AUM **$12.73B**, AUM YoY **19.58%**, Net Flows **$77.5M**, Market Change **$2.01B**, Organic Growth **0.73%**. Retail tier, 2024: Ending AUM **$533.5M**, Ending Clients **1,394**, Fee Yield **82.81 bps**, AUM-Weighted Alpha **2.40%** (Outperforming).

---

## 1. Users and questions

| Page | Who opens it | The one question it answers |
|---|---|---|
| **Growth Overview** | Managing director | Where did this year's AUM growth come from, markets or net new money, and which client tiers and regions drove it? |
| **Advisor Explorer** | Managing director, regional heads | Which advisors are ahead of or behind the firm, and what does one advisor's book look like? |
| **Client Explorer** | Advisors | Which clients match my criteria, and is one client's portfolio beating its benchmark? |
| **About** | Anyone checking the numbers | What does each KPI mean, what are the data's limits, and how were the summary's numbers verified? |

---

## 2. Design from Power BI

Mapping rule: card → `st.metric`, slicer → sidebar widget, chart → Plotly, table → `st.dataframe` with `st.column_config`, report page → app page (`st.Page`). Labels: **Same** = rebuilt as in Power BI, **Add** = new beyond Power BI, **Change** = done differently (with the reason).

### Power BI page 1: Growth Drivers → app page **Growth Overview**

| Power BI visual | Streamlit element | Status |
|---|---|---|
| Dynamic insight title (`Page 1 Title` measure, e.g. "In 2024, markets drove 96% of AUM growth; net new money added $77.5M") | `st.title` built from the metric functions in Python | Same |
| KPI tile: Ending AUM with AUM YoY % | `st.metric` with `delta` = AUM YoY % | Same |
| KPI tile: Net Flows | `st.metric` | Same |
| KPI tile: Market Change | `st.metric` | Same |
| KPI tile: Organic Growth Rate | `st.metric` | Same |
| Waterfall: Net Flows + Market Change = total AUM change, zero-based | Plotly `go.Waterfall` | Same |
| 100% stacked bar: share of growth from net flows vs. market, by client tier | Plotly horizontal stacked bar (`barmode="relative"`, shares in %), sorted by flow share | Same |
| 100% stacked bar: same split by region | Plotly horizontal stacked bar, sorted by flow share | Same |
| Year slicer (single select, 2024) | Sidebar `selectbox` (shared, `key="year"`) | Same |
| Region slicer (multi-select) | Sidebar `multiselect` (shared, `key="regions"`) | Same |
| (no tier slicer on page 1; tier was a drill-through) | Sidebar `multiselect` for client tier (shared, `key="tiers"`) | **Add:** the assignment requires Year, Client tier and Region on every page |
| Market Change caveat text box | `st.caption` under the waterfall, plus the full caveat on the About page | Same |
| (none) | AUM trend: Plotly line of monthly Ending AUM from December of the prior year to December, y-axis from $0 (so the % change in its title equals AUM YoY %) | **Add:** required by HW8; uses the same encoding as the Segment Detail trend |
| Tooltips with Net Flows, Market Change and Total Growth in dollars | Plotly `hovertemplate` with the same three values | Same |
| Tier and region charts filter each other on click | Not rebuilt | **Change:** Streamlit charts don't cross-filter by default; the shared sidebar filters do the same job and are easier to see |

### Power BI page 2: Segment Detail (drill-through) → **"Segment detail" section on Growth Overview**

| Power BI visual | Streamlit element | Status |
|---|---|---|
| Right-click a tier → Drill through | Page-specific `selectbox` "Drill into a client tier" at the bottom of Growth Overview (default Retail) | **Change:** Streamlit has no right-click drill-through; a selectbox does the same and keeps the year and region filters, like "Keep all filters ON" |
| Back button | Not needed | **Change:** the section is on the same page |
| Cards: Ending AUM, Ending Clients, Avg AUM per Client, Fee Yield (bps), AUM-Weighted Alpha + Alpha Signal | Five `st.metric` (signal shown as the delta text) | Same |
| Line chart: segment AUM by month, from $0 | Plotly line chart | Same |
| Table: top 10 clients by Ending AUM with data bars | `st.dataframe` with `st.column_config.ProgressColumn` (data bar) and `NumberColumn` ($ format) | Same |

### New pages beyond Power BI (extend the report)

| App page | Content | Status |
|---|---|---|
| **Advisor Explorer** | Scorecard of all 25 advisors (Ending AUM, clients, fee rate in bps, **gap vs. firm** in bps, flag) with `st.column_config`; `selectbox` drill into one advisor: KPIs, AUM trend, top 10 clients | **Add:** the MD asked to see "each advisor"; Power BI only went down to tier |
| **Client Explorer** | Page filters (risk profile, AUM range, exclude suspect returns); client list (clients with a balance in the year's last month, the same month Ending AUM uses) with CSV `st.download_button`; one-client detail with return vs. benchmark (YTD, by month) | **Add:** "each client"; download was not in the Power BI report |
| **About** | KPI definitions, data limitations, AI-assisted and audited summary with audit table | **Add** |
| (all pages) | Caption stating the active filters; `st.warning` + `st.stop()` when a filter combination has no data | **Add** |
| (behind the app) | KPI logic in `wildcat/metrics.py`, tested with pytest against the Assignment 6 values | **Add:** in Power BI the measures were checked by a separate reconciliation script; here the tests run on the same functions the app uses |

---

## 3. Data plan

### Tables and grain

| Table (built in `wildcat/data.py`) | Grain | Built from | Used by |
|---|---|---|---|
| `monthly` (`build_monthly()`) | month × client tier × advisor, **4,500 rows** (60 months × 3 tiers × 25 advisors) | `fact_portfolio_snapshot`, `fact_fees`, `fact_transactions`, `dim_client`, `dim_advisor` | Growth Overview (cards, waterfall, splits, trend, segment detail cards), Advisor Explorer (scorecard, advisor KPIs, trend) |
| `client_snapshots` (`client_snapshots()`) | client × month | `fact_portfolio_snapshot` + `dim_client` (name, tier, risk profile) + `dim_advisor` (advisor, region) + `dim_benchmark` (benchmark name) | Top 10 clients (Growth Overview segment detail and Advisor Explorer), Client Explorer |

Region always means the **advisor's region** (`dim_advisor.region`), as in Assignment 7. Both tables are loaded once through `@st.cache_data` wrappers in `streamlit_app.py`; pages never re-read the CSVs.

### Balances vs. flows

| Measure | Type | Rule in the app |
|---|---|---|
| Ending AUM | **Balance** | Last month in the selection only; never summed across months |
| Ending AUM LY | **Balance** | Last month of the prior year, same tier/region filters |
| Ending Clients | **Balance** | Distinct clients in the last month only |
| Avg AUM per Client | Rate of two balances | Ending AUM ÷ Ending Clients, both at the last month |
| AUM-Weighted Alpha | **Balance-weighted** | At the last month: `alpha_num ÷ alpha_den` (sum of AUM × alpha ÷ sum of AUM), **only rows with `is_return_suspect = 0`** |
| Net Flows | **Flow** | Summed over the months selected; Deposits − Withdrawals only (dividends, buys, sells excluded) |
| Total Fees | **Flow** | Summed |
| Market Change | Derived | (Ending AUM − Ending AUM LY) − Net Flows; NaN in 2020 (no prior year) |
| Effective Fee Rate (bps) | Rate | Recomputed from sums: fees × 12 × 10,000 ÷ fee basis; never averaged |
| Fee Yield (bps) | Rate | Recomputed from sums: fees × 12 × 10,000 ÷ sum of monthly AUM |
| AUM YoY %, Organic Growth Rate | Rate | (Ending AUM − LY) ÷ LY and Net Flows ÷ LY; NaN in 2020, not 0 |
| Gap vs. firm (advisor) | Rate difference | Advisor fee rate − firm fee rate (same filters), in bps |

---

## 4. Shared state

### Shared sidebar filters (all pages)

Defined once in `streamlit_app.py`, before `st.navigation(...).run()`, and stored in `st.session_state` with `key=` so a choice stays put when the user switches pages.

| Filter | Widget | Key | Default | Note |
|---|---|---|---|---|
| Year | `selectbox` (2020–2024) | `year` | 2024 | Single year, as in Power BI, so every growth measure has exactly one prior year. (ICE 13 used a year range slider; changed for this reason.) |
| Client tier | `multiselect` (Retail, HNW, UHNW) | `tiers` | all | |
| Region | `multiselect` (5 regions) | `regions` | all | |

Every page shows `st.caption` with the active filters, e.g. *"Filters: 2024 · Tiers: all · Regions: Northeast, West"*. If no tier or no region is selected, the page shows `st.warning(...)` and calls `st.stop()`.

### Page-specific controls

| Page | Control | Widget |
|---|---|---|
| Growth Overview | Tier to drill into (segment detail) | `selectbox` |
| Advisor Explorer | Advisor to drill into | `selectbox` |
| Client Explorer | Risk profile | `multiselect` |
| Client Explorer | Ending AUM range | `slider` ($) |
| Client Explorer | Exclude suspect returns | `checkbox` (default on) |
| Client Explorer | Client to view in detail | `selectbox` |

### Alpha Signal thresholds

Same as Assignment 6: **Outperforming** if AUM-weighted alpha ≥ +2%, **Lagging** if ≤ −2%, otherwise **In line**; *n/a* when alpha is missing.

### Advisor flag (Advisor Explorer)

Flag an advisor when their effective fee rate is more than **2 bps below the firm** ("Below firm") or more than 2 bps above ("Above firm"); otherwise "In line". (I first planned 5 bps, but in 2024 advisor fee rates range from 42.1 to 53.8 bps with a standard deviation of 2.7 bps, so 5 bps flagged only 1 of 25 advisors; 2 bps flags 8, which makes the flag useful.) Firm rate uses the same year/tier/region filters as the scorecard.
