# HW7: Where Did 2024 Growth Come From? A Two-Page Wildcat Dashboard

**Answer:** Wildcat's AUM grew 19.6% in 2024 to $12.73B, but 96% of the $2.08B increase came from **market change** ($2.01B) and only $77.5M from net new money. Retail is the only tier where new money is a large share of growth (51.58%); every region drew 3–4% of its growth from net flows. All dashboard values reconcile to pandas (43 of 43), and the pandas extract matches them (36 of 36).

## Structure

```
hw07/
├── README.md                     this file: how to run, Claude Code reviews, extract check, filter audit
├── design_plan.md                Part A: audience, wireframes, visual choices, interactions, prototypes, formatting measure
├── executive_summary.md          Part F: summary, audit table, Claude's draft
├── design/
│   ├── wireframe_page1.png       labelled wireframe, Page 1
│   ├── wireframe_page2.png       labelled wireframe, Page 2
│   └── prototypes/               Claude Desktop prototypes (waterfall, 100% stacked bar, scatter)
├── scripts/
│   ├── 00_make_extract.py        Part A: pandas extract, year x tier x region
│   └── 01_reconcile_kpis.py      Part D: reconciliation + extract check
├── data/
│   ├── growth_extract.csv        75 rows (pushed)
│   └── README.md                 balance vs. flow for every column, caveats
├── dashboard/
│   ├── hw07.pbix                 the report (21.9 MB, under GitHub's 100 MB limit)
│   ├── page1.png                 Page 1, 2024 selected, Filters pane open
│   └── page2.png                 Page 2 after a drill-through on Retail (drill-through filter and carried year visible)
├── reports/
│   ├── export_powerbi_values.txt DAX query that exports every value to reconcile
│   ├── powerbi_values.csv        its output (43 rows)
│   └── kpi_reconciliation.csv    measure, slice, powerbi_value, pandas_value, abs_diff, match
└── claude/
    ├── design_critique.md        Part E: 12 suggestions with decisions, one Claude error, before/after
    ├── before.png
    └── after.png
```

## Power BI model notes

- Started from the posted `ICE12.pbix.pbix`. It already had `Total Fees`, `Net Flows` and `Ending AUM`, which match my HW6 versions. **Its `AUM-Weighted Alpha` weighted alpha across every monthly snapshot and included suspect returns**; because `active_alpha_ytd` is year-to-date, that counts early months many times (HW6 Part C). I replaced it with my reconciled HW6 version (last snapshot only, `is_return_suspect = 0`).
- `dim_date` is **marked as a date table** (date column `date`), which the time-intelligence measures (`Ending AUM LY`, `Market Change`) rely on.
- Added the eight missing measures (Ending AUM LY, AUM YoY %, Ending Clients, Avg AUM per Client, Fee Yield (bps), Organic Growth Rate, Alpha Signal, Top 10 Client Share) with my reconciled HW6 DAX; all yearly values match HW6.
- **`Market Change` has an `ISBLANK` guard:** `IF ( ISBLANK ( [Ending AUM LY] ), BLANK (), ( [Ending AUM] - [Ending AUM LY] ) - [Net Flows] )`. Without it, DAX treats the missing 2019 balance as $0 and 2020 shows a "market change" of about $8.08B; with it, 2020 is blank, as the extract requires. The calculation is otherwise exactly the handout's formula.
- Display measures: `Growth Amount` (with the disconnected `Growth Component` table, for the waterfall), `Flow Share of Growth` (sorting), `Total Growth` (tooltips), `Page 1 Title`, `Waterfall Title`, `Page 2 Subtitle`, and the `Alt …` measures for dynamic alt text on every data visual.
- **KPI tiles are one-value tables, not Card visuals**, because Card visuals do not render on Apporto (the same issue as HW6, where the professor confirmed a table is acceptable).

## How to run

Requires Python 3 with pandas. The source data is the eight "Wildcat Capital Clean" CSVs in `../hw06/data/` (the same files the Assignment 6 script reads; not pushed, `*.csv` is git-ignored). From the `hw07` folder:

```
python scripts/00_make_extract.py     # builds data/growth_extract.csv
python scripts/01_reconcile_kpis.py   # reconciles reports/powerbi_values.csv and runs the extract check
```

## Claude Code review of `scripts/00_make_extract.py`

Claude Code rebuilt every column independently from `../hw06/data` and compared cell by cell (largest difference about 5e-7, rounding only); the yearly Ending AUM, Ending AUM LY, 2024 tier figures and total Net Flows ($327,439,026.62) also match `hw06/reports/powerbi_values.csv`. It passed all five checks (December-only balances never summed across years; prior-year balance blank for 2020; Net Flows = Deposit − Withdrawal by calendar year; region from the fact row's own `advisor_id`; edge cases) and found no bugs. Its findings, most severe first, and what I did:

| Severity | Finding | Decision | Action |
|---|---|---|---|
| Medium | 175 clients holding $400.4M in Dec 2022 have no Dec 2023 snapshot and no Withdrawal record, so their departure is counted as market loss and 2023 `market_change` is understated by about $400M | **Accept (document, no code change)** | Not a script bug: the Power BI `Market Change` measure uses the same formula and behaves the same way. Documented in `data/README.md`, the Page 1 caveat and the executive summary limitation. |
| Low | A tier × region with no December rows would show 0, while Power BI's `LASTNONBLANK` would find that group's own last date | Reject | Claude Code confirmed every tier and region's last snapshot in every year is December, so no number differs. The script already stops if a year has no December snapshot. |
| Low | Empty groups get 0 in the CSV, Power BI shows blank | Reject | There are no empty groups (all 15 tier × region combinations exist in every year). 0 is a reasonable CSV value for "no assets / no flows". |
| Low | Transaction-type match is case- and space-sensitive; Power BI is not | Reject | The data has only the clean values `Deposit` and `Withdrawal`, so nothing differs. |
| Nit | Firm-total checks compare the script with its own December data | Adapt | Kept them (they prove the grid join neither drops nor doubles rows). The independent comparison with Power BI is done in Part D, item 3 (extract check). |
| Nit | `assert len(out) == 75` is hard-coded | Accept | Now computed as years × tiers × regions and also required to equal the 75 the handout specifies. |
| Nit | The `year` column in the snapshot CSV is overwritten with the same values | Reject | Harmless; deriving year from `snapshot_date` keeps one rule for both fact tables. |
| Nit | `sys.exit(0)` at the end is unnecessary | Accept | Removed (and the unused `import sys`). |

After the changes the script was re-run: every value in `data/growth_extract.csv` is identical to the previous run (the only difference is line endings, CRLF from Windows vs LF from Linux).

## Verification (Part D)

### Power BI values and reconciliation

`reports/export_powerbi_values.txt` is the DAX query (same long format as HW6) that exports every value to reconcile; its output, copied unrounded from DAX query view, is `reports/powerbi_values.csv` (43 rows). From the `hw07` folder:

```
python scripts/01_reconcile_kpis.py
```

The script extends the Assignment 6 script with a **region** slice (joined on each fact row's own `advisor_id`, like the model) and the new **Market Change** measure. It recomputes every value independently from `../hw06/data` (it never reads Power BI) and compares with the same tolerance as Assignment 6: 0.01 for currency and counts, 0.0001 for ratios and bps; text must match exactly; blank = blank. It covers, for **2024**:

- every Page 1 card at firm level: Ending AUM, AUM YoY %, Net Flows, Market Change, Organic Growth Rate (plus Ending AUM LY, the base of both growth measures)
- the flows / market split (Net Flows, Market Change, plus Ending AUM and Ending AUM LY) for each of the **3 tiers** and each of the **5 regions**
- the Page 2 cards for the **Retail** tier: Ending AUM, Ending Clients, Avg AUM per Client, Fee Yield (bps), AUM-Weighted Alpha, Alpha Signal

**Result:** `Coverage: all 43 required (measure, slice) pairs present` → **`ALL 43 ROWS MATCH`** → `reports/kpi_reconciliation.csv`.

Not reconciled separately: the display measures `Growth Amount` (a SWITCH between Net Flows and Market Change), `Flow Share of Growth`, the two title measures and the alt-text measures. They only rearrange or format Net Flows, Market Change and the Page 2 measures, which are all reconciled; their text was also checked against each visual in DAX query view.

### Extract check (Part D, item 3)

The same script sums the **2024** rows of `data/growth_extract.csv` to each tier, each region and the firm total, and compares each sum of `ending_aum`, `ending_aum_ly`, `net_flows` and `market_change` with **both** the pandas and the Power BI value in `kpi_reconciliation.csv` (tolerance: 0.01 per extract row, because the CSV is written with 2 decimals).

**Result: 36 of 36 sums match** (3 tiers + 5 regions + firm total, × 4 columns); the largest difference is 0.0000. Because the extract script and the reconciliation script are written differently (the extract picks one December date for the firm; the reconciliation finds each slice's own last date, like `LASTNONBLANK`) and the Power BI value is also compared, an error in any one of the three would show up.

I also tested that the check can fail: with the 2024 West rows removed from a copy of the extract, the script reported `16 of 36` and exited with code 1.

### Filter audit (Part D, item 4)

Every filter and edited interaction in the report, and whether it can change a number without the reader knowing.

**Report level (Filters on all pages):** none.

**Page 1: Growth Drivers**

| Type | Where | Filter / setting | Can it change a number silently? |
|---|---|---|---|
| Slicer | Year slicer | `dim_date[year]`, single select, **saved with 2024** | No: the selection is visible on the page and every title and alt text names the year. |
| Slicer | Region slicer | `dim_advisor[region]`, multi-select, **saved with no selection (all regions)** | No: the selection is visible, and the page title adds "(Northeast)" or "(selected regions)" when it narrows the data. |
| Visual-level filter | Year slicer only | `year` **is not blank**: hides the blank "--" member that appears because `dim_client[client_since]` (inactive relationship to `dim_date`) has join dates before 2020 | No: it only removes an empty option from the slicer list; no fact row has a blank year (HW5/HW6 confirmed every fact date is in `dim_date`). |
| Page-level filter | — | none | — |
| Visual-level filters | All other visuals | none (only the "is (All)" placeholders Power BI adds for fields in a visual) | — |
| Disconnected table | Waterfall | `Growth Component` has **no relationship**; `Growth Amount` uses SWITCH to show Net Flows or Market Change | No: it cannot filter anything; the waterfall's two steps equal the Net Flows and Market Change cards. |
| Edited interaction | Tier chart → region chart, region chart → tier chart | **Filter** instead of the default highlight | No: clicking a bar visibly filters the other charts and the KPI tiles, so all numbers on screen describe the same selection. |
| Edited interaction | Tier chart → waterfall, region chart → waterfall | **Filter** instead of the default highlight | No: same reason. |
| Interaction note | Title button | Buttons do not respond to chart clicks, only to slicers | **Disclosed, not silent:** if the reader clicks the Retail bar, the KPI tiles and waterfall show Retail but the page title keeps describing the slicer selection (e.g. the firm). The title states its scope ("In 2024, …"), and the cross-filter is cleared by clicking the bar again. I accepted this because the title is meant to summarise the page as filtered by the slicers. |

**Page 2: Segment Detail (drill-through)**

| Type | Where | Filter / setting | Can it change a number silently? |
|---|---|---|---|
| Drill-through filter | Page | `dim_client[client_tier]` = the tier right-clicked on Page 1, **Keep all filters: On** | No: the subtitle (`Page 2 Subtitle`) names the tier, the year and any region, and the Visualizations pane shows the drill-through filter (see `dashboard/page2.png`). |
| Carried-over filters | Page | Because Keep all filters is on, the Page 1 year and region selections (and any bar the reader had clicked) carry over | No: they are the reason the page shows 2024 rather than all years, and the subtitle names them. Verified: drilling on Retail with 2024 selected gives the HW6-reconciled Retail 2024 values (Ending AUM $533.5M, 1,394 clients, Fee Yield 82.81 bps, alpha 2.40% Outperforming). |
| Visual-level filter | Top 10 table | `client_id` **Top N = 10 by Ending AUM** | No: the table title says "Top 10 clients by ending AUM", and the total ($9,787,902.89 for Retail 2024) equals Top 10 Client Share × Ending AUM. One edge case: opened *without* a drill-through and with no year (all years), `Ending AUM` per client uses each client's own last snapshot, so a client who left could rank; with a year carried over, departed clients have no balance and cannot appear. |
| Page-level filter | — | none besides the drill-through | — |
| Edited interactions | — | none | — |
| Back button | Top left | Returns to Page 1 | — |

**Conclusion:** no filter or interaction changes a number without the change being visible on the page or stated in a title. The only hidden filter (year is not blank) removes an empty slicer option and cannot change any value.

### Claude Code review of `scripts/01_reconcile_kpis.py`

Claude Code ran the script and found no critical or high-severity issues: all 43 rows match and the extract check passes. It confirmed the pandas logic mirrors the DAX (each slice's own last snapshot date, prior-year windows keep their tier and region filters, alpha picks the last date before excluding suspect returns). Its findings, most severe first, and what I did:

| Severity | Finding | Decision | Action |
|---|---|---|---|
| Medium | Four blank cases differ from DAX (inherited from the HW6 script): Market Change and AUM YoY % when a slice has a prior-year balance but no current balance (DAX treats the blank as 0); Net Flows when a slice has transactions but no deposits or withdrawals (DAX returns blank, pandas 0); Fee Yield when a slice has no fees (DAX blank, pandas 0) | **Accept** | Added `blank_sum` (a SUM over no rows is blank) and `dax_minus` (blank − blank = blank, otherwise blank counts as 0) and used them in Net Flows, Market Change, AUM YoY % and Fee Yield. None of these cases occurs in the 43 rows, so no number changed. |
| Medium | The extract check only looped over segments present in the extract, so a missing tier or region would silently pass (or crash with a KeyError) | **Accept** | It now loops over the expected 3 tiers and 5 regions and reports a missing segment as a failed check. Verified with the negative test above. |
| Low | The extract's firm total and 2020–2023 rows are never tested | **Adapt** | Added the firm total for 2024 (4 more checks, 36 in all). 2020–2023 are not used by the dashboard's 2024 split; the extract script itself asserts that every year's segments add back to the firm total. |
| Low | An unrecognised slice label crashes with a bare `ValueError` | **Accept** | The coverage check now also lists unknown slice labels and exits with a clear message. |
| Low | The region test cannot prove which relationship Power BI uses, because the fact row's advisor always equals the client's advisor in this data | Reject | True, but it cannot change any number in this data. The model's relationships are documented in HW6, and both scripts use the fact row's `advisor_id`, as the model does. |
| Nit | The suspect filter is written `ne(1)` but the DAX says `= 0` | **Accept** | Now `fillna(0).eq(0)`, which mirrors `is_return_suspect = 0` exactly (in DAX, blank = 0 is true). |
| Nit | The display measures (title, Growth Amount) are not reconciled | **Accept** | Explained in one sentence above. |
| Nit | The 0.0001 tolerance on Fee Yield (bps) is very tight | Reject | The handout requires the same tolerance as Assignment 6, and the values match exactly anyway. |

After the changes the script was re-run: still **43 of 43** rows match and the extract check passes (36 of 36).
