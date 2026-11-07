# HW6: DAX Measure Library: AUM & Performance

This homework builds 12 DAX measures on the Wildcat Capital portfolio snapshot, each with the pattern that matches its additivity class (SUM, last balance, or recompute-and-weight), and proves every number in pandas. **Result: 91 reconciliation rows, all match.**

## Structure

```
hw06/
├── README.md                       this file
├── HW06_DAX_Measure_Library.md     assignment (reference)
├── powerbi_dax_guide.md            instructor's DAX guide (reference)
├── powerbi/
│   ├── hw06.pbix                   posted model + _Measures table (16 measures) + "Measures" report page
│   └── measures.md                 Part A documentation (DAX, pattern, meaning) and Part C answers
├── scripts/
│   └── 01_reconcile_measures.py    Part B: pandas recomputation and comparison
├── reports/
│   ├── export_powerbi_values.txt   DAX query that exports every Power BI value as measure, slice, value
│   ├── powerbi_values.csv          its output, copied unrounded from DAX query view (91 rows)
│   └── measure_reconciliation.csv  measure, slice, powerbi_value, pandas_value, abs_diff, match
├── claude/                         Part D: Top 10 Client Share
│   ├── model_metadata.md           3 INFO.VIEW exports, plus grain, dates and additivity added by hand
│   ├── dax_session.md              prompts, Claude's full responses, test results, decision
│   ├── verification.md             what was tested, edge cases, what changed, claims confirmed and refuted
│   ├── prompt2_debug.txt           the debug prompt as sent
│   └── top10_test_query*.txt       Claude's test queries as run (v2 adds a 4-decimal share column)
└── data/                           the 8 "Wildcat Capital Clean" CSVs (not pushed; *.csv is git-ignored)
```

## How to run

Requires Python 3 with pandas and numpy. Copy the eight `Wildcat Capital Clean` CSVs into `hw06/data/`, then from the `hw06` folder run:

```
python scripts/01_reconcile_measures.py
```

The script:
1. Checks that `reports/powerbi_values.csv` contains every required (measure, slice) pair exactly once: all 16 measures at the grand total; measures 0, 1, 4, 6–10 by year; measures 1, 3, 4, 7–11 by client tier for 2024; measure 5 for December 2024
2. Recomputes each value **independently** from the CSVs, without reading anything from Power BI
3. Compares the two with a tolerance of 0.01 for currency and counts and 0.0001 for ratios and bps (text must match exactly; blank = blank)
4. Writes `reports/measure_reconciliation.csv`, prints a summary, and exits with code 1 if anything is missing or does not match

Last run: `Coverage: all 91 required (measure, slice) pairs present` → `ALL 91 ROWS MATCH`. The largest differences are 9e-5 on currency and 5e-11 on ratios.

To refresh the Power BI side, run the query in `reports/export_powerbi_values.txt` in DAX query view and paste the grid into `reports/powerbi_values.csv`.

## Power BI model notes

- Started from the posted `Wildcat_Star_Model.pbix`. **The model has 12 relationships, not the 11 the handout states.** The extra one is `dim_security[benchmark_id] → dim_benchmark`. All 12 are many-to-one, single direction and active. I left the model unchanged.
- **`dim_date` was not marked as a date table** in the file as downloaded. I marked it, using `date` as the date column, before building any time-intelligence measures.
- `AUM (naive SUM)` is kept only to demonstrate the trap ($566.7B vs $12.7B). It is not on the report page.
- The four KPIs at the top of the **Measures** page are one-value table visuals instead of Card visuals; the professor confirmed a table is acceptable.

## Claude Code review of `01_reconcile_measures.py`

Claude Code ran the script, probed the data, and found nothing that blocked the commit: all 91 rows match, with differences far inside tolerance. Its findings, most severe first, and what I did:

| Severity | Finding | Action |
|---|---|---|
| Medium | Only checked the rows that happened to be in the export, so a missing or duplicated slice would still print "ALL MATCH" | **Fixed.** Added a `REQUIRED` list of all 91 (measure, slice) pairs. The script exits if any is missing, duplicated or unknown. I tested it by deleting rows from a copy, and it failed and listed the missing pairs. |
| Medium | Tolerance chosen by omission: any measure not in the currency list silently got the 0.0001 ratio tolerance | **Fixed.** Every measure now has an explicit type in `MEASURE_TYPE` (currency, count, ratio, text), with an assert that it covers exactly the measures computed. |
| Low | Empty slices returned 0 where DAX `SUM` returns BLANK | **Fixed.** Added a `blank_sum()` helper; `Net Flows` and `Ending Clients` return blank for empty slices. |
| Low | The "total" slice is limited to the `dim_date` range, while the DAX grand total has no date filter | **Fixed.** Added an assert that every fact date falls inside `dim_date`, so the assumption is checked, not assumed. |
| Low | Suspect filter used `.eq(0)` instead of `.ne(1)` | **Fixed.** Now `.ne(1)`, which matches "exclude `is_return_suspect = 1`". |
| Low | The Top 10 rows don't prove the Part D fix (Claude's buggy first draft gives the same shares) | **Addressed in `claude/verification.md`.** The proof uses `Clients Ranked` against pandas' count of clients on each last snapshot date (2,325, etc.), not the shares alone. |
| Optional | Text values stripped on one side only; mixed blank markers in the CSV | **Fixed.** Both sides are stripped, and blank diffs are written consistently. |
| Optional | No `main()` guard; some lambdas re-filter the same slice | Not changed. Claude Code rated it fine at this data size. |

## Mismatches and fixes

**Part B:** every row matched on the first run, so neither side needed fixing.

**Part D:** Claude's first `Top 10 Client Share` draft produced the right shares but for the wrong reason. Its own sanity check showed 2,500 clients ranked at the grand total (2,325 actually exist at Dec 2024) and a $419.7M gap between the ranked universe and `[Ending AUM]`. `[Ending AUM]` uses `LASTNONBLANK`, so inside `TOPN` each client found its own last date, and the 175 clients who left in 2022–2023 were ranked at their final balances. Claude's revised measure finds the period's last date once, outside the iterator. I adopted it; details are in `claude/verification.md`.
