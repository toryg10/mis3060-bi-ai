# HW5 Star Schema Design: Wildcat Capital

Evidence for every check below is in `scripts/01_keys_grain.py` and its output, `scripts/keys_grain_output.txt`.

## Part A: Keys

| Table | Type | Primary key | Foreign keys (column → table[column]) |
|---|---|---|---|
| dim_advisor | Dimension | `advisor_id` | — |
| dim_benchmark | Dimension | `benchmark_id` | — |
| dim_client | Dimension | `client_id` | `advisor_id` → dim_advisor[advisor_id] |
| dim_date | Dimension | `date_id` (the facts join on `date`, which is also unique) | — |
| dim_security | Dimension | `security_id` | `benchmark_id` → dim_benchmark[benchmark_id] |
| fact_fees | Fact | `fee_id` | `client_id` → dim_client[client_id]<br>`advisor_id` → dim_advisor[advisor_id]<br>`fee_date` → dim_date[date] |
| fact_portfolio_snapshot | Fact | `snapshot_id` | `client_id` → dim_client[client_id]<br>`advisor_id` → dim_advisor[advisor_id]<br>`benchmark_id` → dim_benchmark[benchmark_id]<br>`snapshot_date` → dim_date[date] |
| fact_transactions | Fact | `txn_id` | `client_id` → dim_client[client_id]<br>`advisor_id` → dim_advisor[advisor_id]<br>`security_id` → dim_security[security_id] *(can be blank)*<br>`txn_date` → dim_date[date] |

**Notes**
- All eight primary keys are unique and have no blanks. All 13 foreign keys have zero orphans: every non-blank value exists in the table it points to.
- The fact date columns hold calendar dates (for example `2020-01-01`). They match `dim_date[date]` 100% and `dim_date[date_id]` 0%.
- **Legitimately blank key:** `fact_transactions[security_id]` is blank on 101,528 rows. These are all Deposit, Withdrawal or Advisory Fee rows. They are cash movements, so no security is involved. Every Buy, Sell and Dividend row has a security.

## Part B: Grain

- **fact_fees:** One row represents one fee charged to one client for one month (dated the 1st of the month), with its type (Management, Advisory, Custodial or Performance) and amount.
- **fact_portfolio_snapshot:** One row represents one client's portfolio as of the first day of one month, with its AUM, year-to-date returns and cash percentage.
- **fact_transactions:** One row represents one individual transaction in a client's account on one date: a buy, sell, dividend, deposit, withdrawal or advisory-fee debit.

**Uniqueness checks** (in `scripts/01_keys_grain.py`)
- `fact_fees`: no duplicates on (`client_id`, `fee_date`). Each client has at most one fee row per month.
- `fact_portfolio_snapshot`: no duplicates on (`client_id`, `snapshot_date`). Each client has at most one snapshot per month. There are 129,547 rows, not 2,500 × 60 = 150,000, because clients join and leave during 2020–2024.
- `fact_transactions`: unique on `txn_id`. A client can have several transactions on the same day (up to 4), so the grain is the transaction, not the client-day.

## Part C: Measures

Test used for each column: *if I add this value across clients, across months, and across both, does the total mean anything?*

### fact_fees

| Column | Type | What it means for summing / averaging |
|---|---|---|
| `amount` | **Additive** | Fee dollars can be summed across clients, advisors, fee types and months; the total is fee revenue for that slice. |
| `aum_basis` | **Semi-additive** | It is a balance (the AUM the fee was charged on, identical to that month's snapshot `aum`), so it can be summed across clients for one month but never across months; over time take the latest or average value. |
| `bps_charged` | **Non-additive** | It is a rate; summing rates is meaningless, and a plain average is misleading, so recompute it as SUM(`amount`) ÷ SUM(`aum_basis`) × 12 × 10,000 (an AUM-weighted rate). |

### fact_portfolio_snapshot

| Column | Type | What it means for summing / averaging |
|---|---|---|
| `aum` | **Semi-additive** | A month-start balance: summing across clients for one month gives firm AUM, but summing across months multiplies the same money; over time use the last (or average) month. |
| `return_ytd` | **Non-additive** | A percentage that already compounds the year so far; it cannot be summed across clients or months, and averaging across clients should be AUM-weighted (and should exclude `is_return_suspect` rows, where values reach 9,467%). |
| `benchmark_return_ytd` | **Non-additive** | A benchmark's percentage return; it is the same for every client on that benchmark, so it is read for one benchmark and month, never summed. |
| `active_alpha_ytd` | **Non-additive** | Equals `return_ytd` − `benchmark_return_ytd` (verified on 100% of rows), so it is a difference of percentages and follows the same rule: never sum, AUM-weight any average. |
| `cash_pct` | **Non-additive** | A share of one portfolio; summing percentages is meaningless, and the firm-wide cash share must be weighted as SUM(`cash_pct` × `aum`) ÷ SUM(`aum`). |

### fact_transactions

| Column | Type | What it means for summing / averaging |
|---|---|---|
| `amount` | **Additive** (within a `txn_type`) | Dollars can be summed across clients, securities and dates, but every value is positive and the direction is only in `txn_type`, so a total must be filtered or split by type (adding a Deposit to a Withdrawal is not a net flow). |
| `shares` | **Additive** (within one security and `txn_type`) | Shares traded are a flow, so they can be summed across clients and dates for one security; but summing across different securities adds unlike units and mixing Buys with Sells ignores direction, so a total is only meaningful filtered to one security and one `txn_type`. Blank on cash rows. |
| `price` | **Non-additive** | A per-share price; summing prices is meaningless, and an average price should be weighted by shares (SUM(`amount`) ÷ SUM(`shares`)). Blank on cash rows. |

### Numeric columns that are not measures

- **Keys:** `fee_id`, `snapshot_id`, `txn_id` (primary keys); `client_id`, `advisor_id`, `benchmark_id`, `security_id` (foreign keys). Summing an ID has no meaning; count them instead.
- **Date parts:** `fact_portfolio_snapshot[year]` and `[month]` duplicate `snapshot_date` and `dim_date`; use them only for grouping.
- **Flags:** `fact_portfolio_snapshot[is_return_suspect]` and `fact_transactions[is_post_departure_txn]` are 0/1 markers for filtering. (Counting the 1s is a row count, not a measure.)
- **Codes:** `fact_portfolio_snapshot[account_type]` holds values such as `529` that look numeric but are a category label; it must be Text.

### Numeric attributes in the dimension tables that should never be summed

- `dim_advisor`: `years_experience` (describes one advisor), `aum_target_mm` (a goal, not money under management).
- `dim_client`: `age`, `zip_code` (a code, stored as Text), `initial_aum` (a one-time balance when the client joined; describes the client, never totalled across time).
- `dim_security`: `expense_ratio_bps` (a rate), `is_etf` (flag).
- `dim_date`: `date_id`, `year`, `quarter`, `month`, `week_of_year`, and the flags `is_month_end`, `is_quarter_end`, `is_year_end`, `is_trading_day`.
- `dim_client[is_active]` is a True/False attribute.
- Primary keys of every dimension (`advisor_id`, `benchmark_id`, `client_id`, `date_id`, `security_id`).

## Part E: Relationships and design questions

### Relationships built in Power BI (Part D)

All are many-to-one (\*:1), single cross-filter direction (dimension filters fact), on Whole Number keys or Date columns.

| # | From (many side) | To (one side) | Active? |
|---|---|---|---|
| 1 | fact_fees[client_id] | dim_client[client_id] | Active |
| 2 | fact_fees[advisor_id] | dim_advisor[advisor_id] | Active |
| 3 | fact_fees[fee_date] | dim_date[date] | Active |
| 4 | fact_portfolio_snapshot[client_id] | dim_client[client_id] | Active |
| 5 | fact_portfolio_snapshot[advisor_id] | dim_advisor[advisor_id] | Active |
| 6 | fact_portfolio_snapshot[benchmark_id] | dim_benchmark[benchmark_id] | Active |
| 7 | fact_portfolio_snapshot[snapshot_date] | dim_date[date] | Active |
| 8 | fact_transactions[client_id] | dim_client[client_id] | Active |
| 9 | fact_transactions[advisor_id] | dim_advisor[advisor_id] | Active |
| 10 | fact_transactions[security_id] | dim_security[security_id] | Active |
| 11 | fact_transactions[txn_date] | dim_date[date] | Active |
| 12 | dim_security[benchmark_id] | dim_benchmark[benchmark_id] | Active |
| 13 | dim_client[advisor_id] | dim_advisor[advisor_id] | **Inactive** |

**Conformed dimensions:** `dim_client`, `dim_advisor` and `dim_date` are shared by all three fact tables, so one slicer on any of them filters fees, snapshots and transactions consistently. `dim_benchmark` is shared by `fact_portfolio_snapshot` (directly) and `fact_transactions` (through `dim_security`). `dim_security` belongs to `fact_transactions` only.

**(a) Blank `security_id`.** 101,528 transaction rows have no `security_id`. Every one of them is a Deposit, Withdrawal or Advisory Fee, and every Buy, Sell and Dividend row does have one (checked in the script). Those three types move cash in or out of the account and involve no security, so a blank is the correct value, not a defect. `shares` and `price` are blank on exactly the same rows for the same reason. In Power BI these rows show as a `(Blank)` member of `dim_security`; that is expected. Replacing the blank with a fake "Cash" security would require a new row in `dim_security`, which this assignment says not to add.

**(b) `advisor_id` in `dim_client` and on all three facts.** I kept the three direct fact → `dim_advisor` relationships active and made `dim_client` → `dim_advisor` inactive. If both were active, `dim_advisor` could reach each fact two ways (directly, and through `dim_client`), and Power BI only allows one active path. The script shows the fact `advisor_id` equals the client's `advisor_id` on 100% of rows, so both paths currently give the same answer; I chose the direct links because they keep the model a clean star, they let one advisor slicer filter all three facts (tested in Power BI: advisor 1 gives 5,008 fees, 5,304 snapshots and 12,661 transactions, matching the CSVs), and the advisor stored on each fact row would stay correct for that row even if a client were later reassigned, which a path through `dim_client` (current advisor only) would not. The inactive `dim_client` → `dim_advisor` link stays in the model so it can be turned on with `USERELATIONSHIP` in DAX for a question such as "clients by their current advisor".

**(c) Date join.** I joined `fee_date`, `snapshot_date` and `txn_date` to `dim_date[date]`, not to `dim_date[date_id]`. The facts store calendar dates such as `2020-01-01`; the script shows they match `dim_date[date]` on 100% of rows and `date_id` (a counter 1 to 1,827) on 0%. Joining on `date_id` would leave every fact row unmatched and every date slicer would show `(Blank)`. `dim_date[date]` is unique, both sides are typed Date, and the same column is used to mark `dim_date` as the date table.

**(d) Star or snowflake.** Two dimension-to-dimension links exist: `dim_client[advisor_id]` → `dim_advisor` and `dim_security[benchmark_id]` → `dim_benchmark`. I kept `dim_security` → `dim_benchmark` active because it is the only path from a benchmark to transactions, so it creates no ambiguity and lets trades be grouped by benchmark/asset class. Note that a benchmark slicer then means two different things: the client's portfolio benchmark for snapshots and the security's benchmark for transactions. I kept `dim_client` → `dim_advisor` but inactive (see b). The model is therefore a star with one small snowflake branch (security → benchmark); every fact still reaches each dimension by exactly one active path.

## Part F: Reflection

**1. Fees: "How much fee revenue did each fee type earn per year, by client tier?"**
Answerable in one visual with no DAX: a matrix with `dim_date[year]` on rows, `fact_fees[fee_type]` on columns, `dim_client[client_tier]` as a slicer and the default Sum of `amount`. Fee `amount` is fully additive, so the default aggregation is correct. A follow-up question, "what effective rate did each advisor charge?", is *not* safe in one visual: the default Average of `bps_charged` is unweighted, so it needs a SUM(`amount`) ÷ SUM(`aum_basis`) measure.

**2. Portfolio snapshots: "What was each advisor's total AUM at the end of each year?"**
Not answerable in one visual without DAX. `aum` is semi-additive, so putting `year` on the axis with Sum of `aum` adds twelve monthly balances together and overstates AUM about twelvefold. Filtering to one month works for a single year, but a year-by-year trend needs a measure such as `LASTDATE`/`CLOSINGBALANCEYEAR`. There is also a schema problem: snapshots are dated the 1st of the month (last one is 2024-12-01), and none of those dates are flagged `is_month_end` or `is_year_end` in `dim_date`, so the calendar flags cannot pick "year-end" snapshots and the latest data is a 1 December balance, not a 31 December one. **Fix:** add an `is_period_end_snapshot` flag (or a `snapshot_month` key that maps each snapshot to the month it closes) so a simple filter returns one balance per period.

**3. Transactions: "What were net new assets (deposits minus withdrawals) per advisor per quarter?"**
Not answerable in one visual without DAX. Every `amount` is positive and the direction lives only in `txn_type`, so Sum of `amount` adds deposits and withdrawals together. One visual can show deposits and withdrawals side by side (with `txn_type` in the legend), but the net figure needs a measure that subtracts one from the other. **Fix:** store a signed amount (or a `flow_direction` of +1/−1 on each row, or a small `dim_txn_type` table carrying the sign) so a plain Sum gives net flow. A related limitation: 2,410 rows are flagged `is_post_departure_txn`, yet `dim_advisor` has no departure date and the fact `advisor_id` always equals the client's current advisor, so the model cannot show who actually served a client before and after an advisor left. A type-2 history on the client–advisor assignment would fix that.
