# HW8: Wildcat Capital Insights (Streamlit)

**App URL:** https://wildcat-insights-tory.streamlit.app/

MIS3060 Business Intelligence with AI · Tory Gauthier · Extends my Assignment 7 Power BI report and ICE 13.

> **"Give us one app where we can see how the firm, each advisor and each client is doing, and trust the numbers."** (managing director)

The app rebuilds my Assignment 7 Power BI report as a multi-page Streamlit app on the Wildcat Capital Clean data, extends it with advisor and client drill-downs, keeps every KPI in a tested Python module (`wildcat/metrics.py`), and is deployed publicly on Streamlit Community Cloud.

## Pages

Shared sidebar filters on every page: **Year** (single year, default 2024), **Client tier**, **Region** (stored in `st.session_state` with `key=`, so they persist across pages). Every page shows a caption with the active filters, and an empty filter combination shows a warning instead of an error or an empty chart.

| Page | Question it answers | Assignment 7 page it replaces or extends |
|---|---|---|
| **Growth Overview** | Where did this year's AUM growth come from, markets or net new money, and which tiers and regions drove it? | **Replaces** page 1 *Growth Drivers* (title, 4 KPI cards, waterfall, split by tier and region) and page 2 *Segment Detail* (now a tier drill-in section at the bottom). Adds an AUM trend. |
| **Advisor Explorer** | Which advisors are ahead of or behind the firm, and what does one advisor's book look like? | **Extends** the report below tier level: scorecard of all 25 advisors (Ending AUM, clients, fee rate, gap vs. firm, flag) and a drill-down (KPIs, trend, top 10 clients). |
| **Client Explorer** | Which clients match my criteria, and is one client beating their benchmark? | **Extends** the report to single clients: risk / AUM / suspect-return filters, client list with CSV download, return vs. benchmark chart. |
| **About** | What does each KPI mean, where does the data stop, and how was the summary verified? | **New:** KPI definitions, data limitations, AI-assisted and audited summary with an audit table. |

Design: `spec.md` (app spec, Part A) · `design/pbi_to_streamlit_map.md` (Power BI → Streamlit map) · `design/side_by_side_growth.png` (Power BI page 1 next to the Growth Overview page).

## Project structure

```
hw08/
├── streamlit_app.py        entry point: page config, cached data load, shared sidebar, st.navigation
├── app_pages/              growth_overview.py · advisor_explorer.py · client_explorer.py · about.py · common.py (shared helpers, not a page)
├── wildcat/
│   ├── data.py             load_tables(), build_monthly() (4,500 rows), client_snapshots()
│   └── metrics.py          KPI functions, no Streamlit code
├── tests/test_metrics.py   11 pytest tests against my Assignment 6 values
├── conftest.py             empty: lets pytest find wildcat/
├── data/wildcat/           the 6 Wildcat Capital Clean CSVs
├── design/ · screenshots/  Power BI screenshots, map, side-by-side; one screenshot per app page
├── .streamlit/config.toml  theme (also copied to the repo root for Streamlit Cloud)
├── requirements.txt · .gitignore · spec.md · claude/ai_use_log.md
```

## How to run locally

From PowerShell (Python 3.10+):

```powershell
cd C:\MIS3060\mis3060-bi-ai\hw08
python -m pip install -r requirements.txt
python -m streamlit run streamlit_app.py
```

The app opens at http://localhost:8501. All file paths are relative to the code (`Path(__file__)` in `wildcat/data.py`), so it runs from any folder and on Streamlit Cloud.

## Tests

Install pytest once (`python -m pip install pytest`; it is only for local testing, so it is not in `requirements.txt`), then run from the `hw08/` folder. The empty `conftest.py` is what lets the tests import `wildcat`.

```
PS C:\MIS3060\mis3060-bi-ai\hw08> python -m pytest -q
...........                                                                                                       [100%]
11 passed in 2.57s
```

The 11 tests call `wildcat/metrics.py` (not the app) and assert values from my Assignment 6 verified numbers (`hw06/reports/measure_reconciliation.csv`, `hw07/reports/kpi_reconciliation.csv`):

| Test | What it checks |
|---|---|
| `test_monthly_table_has_4500_rows` | `build_monthly()` is month × tier × advisor, 4,500 rows, no duplicates |
| `test_2024_firm_kpis` | 2024 Ending AUM, Total Fees, Net Flows, Effective Fee Rate (ICE 13 Checkpoint 2b) |
| `test_2024_fee_yield_and_alpha` | 2024 Fee Yield, AUM-Weighted Alpha, Alpha Signal |
| `test_2024_growth_split` | 2024 Ending AUM LY, YoY %, Market Change, Organic Growth; flows + market change = total change |
| `test_retail_tier_2024` | Segment: Retail Ending AUM, Net Flows, Market Change, clients, avg AUM, fee yield, alpha |
| `test_northeast_region_2024` | Segment: Northeast Ending AUM, Net Flows, Market Change |
| `test_trap_ending_aum_is_not_sum_of_months` | **Trap:** Ending AUM is December only, not the $135.46B sum of 12 months |
| `test_trap_suspect_returns_are_excluded_from_alpha` | **Trap:** with suspect returns left in, Retail alpha would be 7.62% instead of 2.40% |
| `test_first_year_has_no_prior_year` | 2020: LY, YoY, Market Change, Organic Growth are NaN (not 0) and show "n/a" |
| `test_money_formats_negative_and_missing` | `money()`: `-$1.2M`, `n/a`, and 2022 Market Change `-$777.7M` |
| `test_alpha_signal_thresholds` | ±2% thresholds and n/a |

## App check: on-screen numbers vs. Assignment 6 and Power BI

Filters: **Year 2024, all tiers, all regions** (the app's defaults; the same filters as my Power BI report's saved state). Screenshots in `screenshots/`.

| On-screen number (app page) | App shows | Assignment 6 verified value | Assignment 7 Power BI (same filters) | Match |
|---|---|---|---|---|
| Ending AUM (Growth Overview card) | **$12.73B** | $12,729,572,078.86 (`hw06/reports/measure_reconciliation.csv`, Ending AUM, year=2024) | $12.73bn (page 1 card; `hw07/reports/powerbi_values.csv`: 12,729,572,078.86) | ✅ |
| AUM YoY % (Growth Overview card delta) | **19.58%** | 0.1958295798 (AUM YoY %, year=2024) | 19.58% (page 1 card; powerbi_values: 0.1958295798) | ✅ |
| Organic Growth Rate (Growth Overview card) | **0.73%** | 0.0072816591 (Organic Growth Rate, year=2024) | 0.73% (page 1 card; powerbi_values: 0.0072816591) | ✅ |
| Fee Yield, Retail (Growth Overview → Segment detail, tier Retail) | **82.81 bps** | 82.8105364654 (Fee Yield (bps), tier=Retail (2024)) | 82.81 (page 2 card, Retail drill-through) | ✅ |
| AUM-Weighted Alpha, Retail (Segment detail) | **2.40%, Outperforming** | 0.0240410089, Outperforming | 2.40% Outperforming (page 2 card) | ✅ |

Net Flows ($77.5M) and Market Change ($2.01B) also match: Market Change was first defined in Assignment 7, and both are in `hw07/reports/kpi_reconciliation.csv` (all 43 rows match) and asserted in `test_2024_firm_kpis` and `test_2024_growth_split`.

## Claude Code review

I ran a Claude Code review of the whole `hw08/` folder (balances vs. flows, caching, empty states, deployment readiness), asking it to report findings without editing files. It found no bugs that give wrong numbers today. I checked each finding against the code and the data before deciding.

| # | Finding (file) | Severity | Decision | What I did / why |
|---|---|---|---|---|
| 1 | Managing director summary is still a placeholder (`about.py`) | High | **Fix** | Replaced with the audited AI-assisted summary and audit table (Part F). |
| 2 | Balance dates (Dec 1 snapshot) and flow dates (Jan 1 to Dec 31) don't line up, so December flows land in Market Change (`data.py`, `metrics.py`) | Medium | **Won't fix the calculation, documented** | It is the definition my Assignment 6 and 7 numbers use; changing it would break the reconciliation the assignment requires. Added a note on the About page. |
| 3 | Client Explorer lists clients who left before December with a non-zero "Ending AUM" (`client_explorer.py`) | Medium | **Fix** | Verified: 162 clients left during 2023. The list now uses only the selection's last month (the same month Ending AUM uses), and a caption says how many departed clients are not listed. |
| 4 | Net flows include `is_post_departure_txn = 1` deposits and withdrawals (`data.py`) | Medium-low | **Won't fix, documented** | Verified: +$1.6M net in 2023, none in 2024. My Assignment 6 Net Flows measure (and the $77.5M 2024 value) includes them; filtering would break the match. Documented on the About page. |
| 5 | Split-chart title always says "Markets fell" when it switches to dollars, even if net flows were the negative part (`growth_overview.py`) | Low-medium (latent) | **Fix** | Title now names whichever part went negative. |
| 6 | Trend titles measured January to December while the cards' YoY measures December to December; `first == 0` would print "fell nan%" (`growth_overview.py`, `advisor_explorer.py`) | Medium-low | **Fix** | New shared `year_trend()` helper starts the line at the prior December, so the title's % equals AUM YoY % (Retail 2024: 19.13% on both). NaN shows a "no prior-year balance" title. |
| 7 | `last_month_rows` uses the last month with AUM > 0, so an advisor whose book emptied mid-year would show an older balance (`metrics.py`) | Low (latent) | **Won't fix** | Claude Code and I both checked: no advisor's book ends before December in any year. The rule mirrors my ICE 13 and Assignment 6 Ending AUM. |
| 8 | Advisor with no fee basis gets flag "In line" instead of n/a (`metrics.py`) | Low (latent) | **Fix** | `advisor_scorecard()` now returns "n/a" when the gap is NaN. |
| 9 | About page says 175 departures in 2023; Claude Code counted 162 (`about.py`) | Low | **Won't fix the number, clarified wording** | Both are right but count different things: 175 clients had a Dec 2022 balance and no Dec 2023 balance ($400.4M, verified in HW7); 162 is only those whose last snapshot fell during 2023. The About page now states the exact definition. |
| 10 | Waterfall bars are grey although blue means net new money elsewhere (`growth_overview.py`) | Low | **Won't fix** | Plotly's waterfall, like Power BI's, can only colour by increase / decrease / total, so colouring Net flows blue would also colour Market change blue. Same decision as my HW7 design critique: grey steps keep blue meaning net flows everywhere else. |
| 11 | A gap of exactly 0 reads "trailed"; the ±2% alpha labels are applied to single clients (`client_explorer.py`) | Nit | **Partly fixed** | A 0 gap now reads "matched". The ±2% labels stay, to keep one signal definition across the app; suspect months are already marked and warned about on the chart. |
| - | Top-10 tables would show an empty table instead of a warning (`growth_overview.py`, `advisor_explorer.py`) | Low | **Fix** | Added `stop_if_empty` before both tables. |
| - | `@st.cache_data` returns a copy of the 130k-row table on every rerun; `cache_resource` would avoid it | Low | **Won't fix** | The assignment asks for `@st.cache_data`, and the copy takes well under a second. |

## Known limitations

- **Synthetic data:** Wildcat Capital is a made-up firm.
- **Market Change is a residual:** it includes fees and client departures without a recorded withdrawal (2023: 175 clients, $400.4M), not just investment returns.
- **Balance vs. flow dates:** Ending AUM is the December 1 snapshot while Net Flows run January 1 to December 31, so December's flows fall into Market Change. Kept to match my Assignment 6 and 7 definitions.
- **Post-departure transactions** (+$1.6M net in 2023, none in 2024) stay in Net Flows, as in Assignment 6.
- **Suspect returns** (3,875 of 129,547 snapshots) count in AUM but are excluded from alpha.
- **Region = advisor's region**, not the client's address.
- **No cross-filtering:** clicking a bar does not filter the other charts as in Power BI; the sidebar filters do that job.
- **100% stacked bars** switch to dollar bars in years when a part is negative (2022, and Retail in 2023), because shares of a negative total mislead.
- **Free hosting:** the Streamlit Community Cloud app sleeps after inactivity and takes a few seconds to wake.

## AI use

See `claude/ai_use_log.md`: six prompts with what I used, what I changed and the errors my tests and checks caught, plus the Claude Code review above. The managing director summary on the About page is AI-assisted, edited and audited (audit table on the page).
