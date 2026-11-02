# HW5: Modeling the Wildcat Capital Data as a Star Schema in Power BI

Identify the keys, grain and measures of the eight clean Wildcat Capital tables, prove them in code, and build the star schema in Power BI.

## Structure

```
hw05/
├── README.md                 this file
├── star_design.md            Parts A, B, C, E and F
├── powerbi_guide.md          instructor's Power BI guide (reference)
├── scripts/
│   ├── 01_keys_grain.py      evidence for Parts A, B, C and E (see below)
│   └── keys_grain_output.txt output of the last run
├── powerbi/
│   ├── hw05.pbix             Part D: the model (8 tables, 13 relationships, date table marked, row-count cards)
│   └── model_view.png        Part D: full Model view
└── data/                     the 8 CSVs from "Wildcat Capital Clean" (not pushed; *.csv is in .gitignore)
```

## How to run

Requires Python 3 and pandas (`pip install pandas`). Copy the eight files from the `Wildcat Capital Clean` folder into `hw05/data/`, then from the `hw05` folder:

```
python scripts/01_keys_grain.py
```

It prints every check and saves the same text to `scripts/keys_grain_output.txt`. It ends with `ALL CHECKS PASSED`, and exits with code 1 if any check fails. Checks:

- **Row/column counts** of all 8 tables match the handout
- **Primary keys** (Part A): all 8 unique and never blank; `dim_date[date]` also unique
- **Foreign keys** (Part A): all 13 have zero orphans; `fact_transactions[security_id]` is the only key with blanks (101,528 cash rows)
- **Date join** (Part E c): fact dates match `dim_date[date]` 100% and `dim_date[date_id]` 0%
- **Blank `security_id` by `txn_type`** (Part E a): only Deposit, Withdrawal and Advisory Fee
- **Fact `advisor_id` vs client's `advisor_id`** (Part E b): identical on 100% of rows in all three facts
- **Grain** (Part B): no duplicates on (`client_id`, `fee_date`), (`client_id`, `snapshot_date`) or `txn_id`
- **Measures** (Part C): fee `amount` = `aum_basis` × `bps_charged` ÷ 10,000 ÷ 12; `aum_basis` = that month's snapshot `aum`; `active_alpha_ytd` = `return_ytd` − `benchmark_return_ytd`; transaction amounts are never negative; snapshots fall on the 1st of the month, none flagged month-end

## Power BI model (Part D)

Built on the Apporto virtual desktop following `powerbi_guide.md`:

- Column types set in Power Query for all 8 tables: keys Whole Number; `txn_date`, `fee_date`, `snapshot_date`, `client_since`, `date` as Date; amounts, AUM, returns and rates Decimal; `zip_code` and `account_type` Text; `is_active` and `is_etf` True/False (`is_etf` is stored as the words True/False, not 0/1, so Whole Number would error).
- Auto-detected relationships deleted (Power BI had made `dim_client → dim_advisor` active and the fact → `dim_client` links inactive). 13 relationships built by hand, all many-to-one and single direction; only `dim_client → dim_advisor` is inactive. Full list and reasons in `star_design.md`, Part E.
- `dim_date` marked as the date table on `date`.

Checks run in the report page of `hw05.pbix`:

| Check | Expected (from CSVs) | Power BI |
|---|---|---|
| Row-count cards, all 8 tables | 25 · 8 · 2,500 · 1,827 · 500 · 122,197 · 129,547 · 298,572 | All match |
| `dim_security[ticker]` × Sum of `fact_transactions[amount]` | (Blank) row = 3,573,887,227.67; total = 16,145,257,160.26 | Both match; the only (Blank) row is the cash transactions |
| Slicer `dim_advisor[advisor_id]` = 1 | fees 5,008 · snapshots 5,304 · transactions 12,661 | All three facts filter correctly |

`hw05.pbix` is about 22 MB, under GitHub's 100 MB limit.

## Process

The script was drafted with Claude, run in VS Code, and reviewed by Claude Code before committing. Every claim in `star_design.md` was checked against the script output.

## What Claude Code flagged, and what I did

| Flagged | What I did |
|---|---|
| The rubric asks that row counts reconcile, but the script never compared the files to the handout | Added a row/column-count check for all 8 tables against the handout |
| The script printed FAIL but still finished normally, so a failed check could go unnoticed | It now collects every failure, prints a one-line summary and exits with code 1 if anything failed |
| Grain check tested (`client_id`, `fee_date`, `fee_type`) and (`client_id`, `snapshot_date`, `account_type`), wider keys than the grain written in Part B | Grain checks now test exactly the keys stated in Part B: (`client_id`, `fee_date`) and (`client_id`, `snapshot_date`) |
| Part B said each client has *exactly* one snapshot per month, but 129,547 rows < 2,500 clients × 60 months = 150,000 | Changed to "at most one per month" and added the comparison to the script |
| `shares` was classified semi-additive, but semi-additive means "not over time", and shares traded are a flow that does add up over time | Reclassified as additive *within one security and `txn_type`*, with the reason it can't be totalled across securities |
| Part E (b) claimed the fact `advisor_id` is "the advisor at the time of the event", which the data cannot show (it always equals the client's current advisor) | Reworded to what is proven, and added the Power BI slicer test as evidence |
| Part B claimed a client can have several transactions on one day but the script did not show it | Script now reports the maximum per client per day (4) |
| Data files are covered by `*.csv` in `.gitignore`, so the script cannot run from a fresh clone | Documented where the data comes from in "How to run"; the CSVs are the instructor's files and are not re-published |
