# Power BI → Streamlit map

Source: my Assignment 7 report `hw07/dashboard/hw07.pbix`. Screenshots: `pbi_page1_growth_drivers.png`, `pbi_page2_segment_detail.png`. Side-by-side of page 1 and its Streamlit page: `side_by_side_growth.png`. The full mapping with reasons is in `../spec.md` (section 2).

| Power BI | Streamlit | Status |
|---|---|---|
| **Page 1: Growth Drivers** | **Growth Overview** page (`app_pages/growth_overview.py`) | Same |
| Dynamic insight title (`Page 1 Title`) | `st.title` built from `metrics.growth_split()` | Same |
| KPI tiles: Ending AUM + YoY %, Net Flows, Market Change, Organic Growth | 4 × `st.metric` (YoY as delta) | Same |
| Zero-based waterfall | Plotly `go.Waterfall` | Same |
| 100% stacked bars by tier and by region, sorted by flow share | Plotly stacked bars, same sort; switch to dollar bars when a part is negative (e.g. 2022) | Same + **Change** (a 100% bar misleads with negatives) |
| Year slicer (single) and region slicer | Sidebar `selectbox` (`key="year"`) and `multiselect` (`key="regions"`), shared by every page | Same |
| (none) | Sidebar client tier `multiselect` (`key="tiers"`) | **Add** (required on every page) |
| (none) | AUM trend line, Dec of prior year → Dec, axis from $0 | **Add** |
| Market Change caveat text box | `st.caption` + About page | Same |
| Tooltips with $ values | Plotly hover templates | Same |
| Tier and region charts cross-filter on click | Not rebuilt; shared sidebar filters do the job | **Change** |
| **Page 2: Segment Detail (drill-through)** | **"Segment detail" section** on Growth Overview | **Change**: no right-click drill-through in Streamlit, so a tier `selectbox` (keeps year and region filters) |
| Cards: Ending AUM, Ending Clients, Avg AUM per Client, Fee Yield, Alpha + Signal | 5 × `st.metric` | Same |
| Segment AUM by month | Plotly line | Same |
| Top 10 clients table with data bars | `st.dataframe` + `ProgressColumn` | Same |
| Back button | Not needed (same page) | Change |
| (none) | **Advisor Explorer** page: scorecard, gap vs. firm, flag, advisor drill-down | **Add** |
| (none) | **Client Explorer** page: filters, client list, CSV download, return vs. benchmark | **Add** |
| (none) | **About** page: definitions, limitations, audited AI summary | **Add** |
| DAX measures checked by a separate reconciliation script | `wildcat/metrics.py` tested with pytest (`tests/test_metrics.py`) | **Add** |
