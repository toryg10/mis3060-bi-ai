# HW8 AI Use Log

**Tools:** Claude (desktop app, with access to my `mis3060-bi-ai` folder) for drafting files, and Claude Code for the review. Claude wrote and edited files in `hw08/` with my permission. I ran the tests and the app myself in VS Code and pasted the results back, and I made the decisions recorded below.

**How I checked Claude's work:** pytest against my Assignment 6 verified values (`tests/test_metrics.py`, 11 tests, all pass), my HW6/HW7 reconciliation files (`hw06/reports/measure_reconciliation.csv`, `hw07/reports/kpi_reconciliation.csv`), and clicking through every page of the running app.

---

## Prompt 1: App spec from my Power BI report (screenshot-to-page)

**Prompt (summary):** "Here is the HW8 assignment. Walk me through it." Claude read my two Assignment 7 page screenshots (`design/pbi_page1_growth_drivers.png`, `design/pbi_page2_segment_detail.png`) and `hw07/design_plan.md`, and I asked it to draft `spec.md`: users and questions per page, each Power BI visual mapped to a Streamlit element (marked Same / Add / Change), balances vs. flows, and shared vs. page filters.

**What I used:** the whole structure of `spec.md`, including the decision to turn my Segment Detail drill-through into a "Segment detail" section with a tier selectbox (Streamlit has no right-click drill-through), and a single-year selectbox instead of the ICE 13 year slider (so every growth measure has one prior year, as in Power BI).

**What I changed:** Claude first proposed flagging advisors whose fee rate is more than **5 bps** from the firm. Once the scorecard existed, we checked the real spread: 2024 advisor fee rates run from 42.1 to 53.8 bps (standard deviation 2.7 bps), so 5 bps flagged only **1 of 25** advisors. I changed it to **2 bps** (8 flagged) and recorded the reason in `spec.md`.

**Also caught during setup:** my root `.gitignore` has `*.csv`, and its exception `!hw*/*.csv` only reaches one folder level, so `hw08/data/wildcat/*.csv` would never have reached GitHub and the deployed app would have crashed. `git check-ignore` confirmed it. Added `!hw08/data/wildcat/*.csv`.

## Prompt 2: Data layer (`wildcat/data.py`)

**Prompt (summary):** "Split my ICE 13 `wildcat_data.py` into `wildcat/data.py`: load `dim_benchmark` too with the path one folder up, add `alpha_num` / `alpha_den` (suspect returns excluded) to `build_monthly()`, and add `client_snapshots()` for the Client Explorer."

**What I used:** all three functions. The path uses `Path(__file__).resolve().parent.parent`, as the assignment warns.

**Error Claude made (caught by running the checks):** the first version of `client_snapshots()` crashed with `ValueError: The column label 'month' is not unique`. `fact_portfolio_snapshot.csv` already has its own `month` column holding the month **number** (1-12), and Claude renamed `snapshot_date` to `month` on top of it. Fixed by dropping the number column first. After the fix the checks matched my verified values: 4,500 rows with no duplicates, 2024 Ending AUM $12,729,572,079, Retail $533.5M / 1,394 clients / 82.81 bps / 2.40% alpha.

## Prompt 3: Metrics module and tests (`wildcat/metrics.py`, `tests/test_metrics.py`)

**Prompt (summary):** "Write the KPI functions (ICE 13 ones plus `ending_clients`, `fee_yield_bps`, `growth_split`, `weighted_alpha`, `alpha_signal`, with `money()` handling negatives and NaN), then pytest tests against my Assignment 6 values, including a trap test and a first-year test."

**What I used:** all functions and 11 tests. The expected values come from my HW6 and HW7 reconciliation files, not from Claude.

**What I changed / checked:** I compared every 2024 value with my reconciliation files before accepting them (all matched to the cent). I added a second trap test after seeing that leaving the 148 suspect Retail rows in would make Retail alpha **7.62% instead of 2.40%**. I ran `python -m pytest -q` myself: `11 passed`.

## Prompt 4: The Streamlit pages

**Prompt (summary):** "Write `streamlit_app.py` (cached data, shared sidebar with `key=`, `st.navigation`) and the four pages from `spec.md`: insight titles, one accent color, `st.column_config` tables, `width="stretch"`, empty states with `st.warning` + `st.stop()`."

**What I used:** the entry point, the four pages and the shared helpers in `app_pages/common.py`.

**Errors Claude made (caught by checking the running app at laptop width):**
1. On Growth Overview, the top-10 clients table was too wide and **cut off the Ending AUM column**, the one number the table is for. Fixed by dropping the Advisor column and giving the table half the width.
2. The legend on the tier and region bar charts **overlapped the axis labels**.
3. The alpha signal showed a **green ↑ arrow even for "In line"**, so every signal read as good news. Now plain grey text with no arrow.
4. The AUM slider showed raw numbers (`82387`) instead of dollars.

## Prompt 5: Claude Code review of the whole `hw08/` folder

**Prompt:** "Review my whole hw08/ folder… Do not edit any files; only report findings. Check: 1. correctness of balances vs. flows… 2. caching… 3. empty states… 4. deployment readiness… 5. anything else that could be a bug or confuse the managing director."

**What I used:** 11 findings plus 2 smaller notes. None changed a number. We verified each claim against the data before deciding (e.g. 162 clients did leave during 2023; post-departure flows are +$1.6M, all in 2023). The full table with fix / won't fix and the reason for each is in `README.md` ("Claude Code review").

**Where Claude Code was partly wrong:** it flagged my "175 departures in 2023" as wrong (it counted 162). Both numbers are correct but count different things: 175 clients had a Dec 2022 balance and no Dec 2023 balance ($400.4M, verified in HW7), while 162 counts only clients whose last snapshot fell *during* 2023. I kept 175 and made the About page state the exact definition.

## Prompt 6: Audited summary for the managing director

**Prompt (summary):** "Here are my verified 2024 numbers (Ending AUM, LY, YoY, Net Flows, Market Change, Organic Growth, tier and region splits, fees, fee rate, alpha). Write a 120-150-word summary for the managing director."

**What I used:** most of the 132-word draft, now 143 words on the About page, labelled AI-assisted and audited, with an audit table (number → metric function → test or reconciliation row).

**Error Claude made (caught by the audit):** the draft said new money supplied "3-4%" of growth in **every** region. That figure came from my Power BI subtitle, but the exact shares are **2.65% (West)** to 4.38% (Northeast), so West is below 3%. Changed to "under 5% in each".

**What else I changed:** removed Claude's closing advice ("winning new money outside Retail would make it more resilient"). The data shows where growth came from, not what would make the firm more resilient, so I replaced it with a factual closing sentence.
