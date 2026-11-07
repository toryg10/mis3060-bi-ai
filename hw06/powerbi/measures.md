# HW6: DAX Measure Library: AUM & Performance

All measures live in the `_Measures` table of `powerbi/hw06.pbix`. Every value below is reconciled to an independent pandas calculation in `reports/measure_reconciliation.csv` (91 rows, all match).

**Additivity patterns used**
- **SUM**: additive flows, safe to add across any dimension (fees, transactions)
- **Last balance**: semi-additive balances (`aum`); sum across clients, but take only the last snapshot date with data in the filter, never add across months. Snapshots fall on the 1st of the month, so `LASTNONBLANK` is used instead of `LASTDATE` / `ENDOFMONTH`
- **Recompute-and-weight**: non-additive rates and ratios; rebuild them from additive parts (and weight by `aum` where needed), never sum or average them

---

## Part A: Measure library

### Base measures (from the ICEs)

| Measure | Format | Pattern |
|---|---|---|
| `Total Fees = SUM ( fact_fees[amount] )` | $ | SUM |
| `Net Flows = CALCULATE ( SUM ( fact_transactions[amount] ), fact_transactions[txn_type] = "Deposit" ) - CALCULATE ( SUM ( fact_transactions[amount] ), fact_transactions[txn_type] = "Withdrawal" )` | $ | SUM |

### 0. `AUM (naive SUM)`: **WRONG on purpose. Never put it on a report.**
```DAX
AUM (naive SUM) = SUM ( fact_portfolio_snapshot[aum] )
```
- **Pattern:** SUM applied to a balance, which is the wrong pattern
- **Format:** $ (2 decimals)
- **Meaning:** It adds 60 monthly balances together and reports $566.7B for a firm that manages $12.7B. It is kept only to show the trap; pandas makes exactly the same mistake (`total` row, both sides $566,681,084,542.48).

### 1. `Ending AUM`
```DAX
Ending AUM =
CALCULATE (
    SUM ( fact_portfolio_snapshot[aum] ),
    LASTNONBLANK ( dim_date[date], CALCULATE ( COUNTROWS ( fact_portfolio_snapshot ) ) )
)
```
- **Pattern:** last balance
- **Format:** $ (2 decimals)
- **Meaning:** How much Wildcat manages at the end of the selected period: $12.73B at Dec 2024.

### 2. `Ending Clients`
```DAX
Ending Clients =
CALCULATE (
    DISTINCTCOUNT ( fact_portfolio_snapshot[client_id] ),
    LASTNONBLANK ( dim_date[date], CALCULATE ( COUNTROWS ( fact_portfolio_snapshot ) ) )
)
```
- **Pattern:** last balance (a distinct count taken on the last snapshot date)
- **Format:** whole number
- **Meaning:** How many clients hold money with us at the end of the period: 2,325 at Dec 2024.

### 3. `Avg AUM per Client`
```DAX
Avg AUM per Client = DIVIDE ( [Ending AUM], [Ending Clients] )
```
- **Pattern:** recompute (ratio of two last-balance measures)
- **Format:** $ (2 decimals)
- **Meaning:** The typical relationship size at period end ($5.48M overall; $39.5M for UHNW vs $0.38M for Retail), which tells a manager how much servicing effort each dollar carries.

### 4. `Ending AUM LY` and `AUM YoY %`
```DAX
Ending AUM LY = CALCULATE ( [Ending AUM], SAMEPERIODLASTYEAR ( dim_date[date] ) )
AUM YoY %     = DIVIDE ( [Ending AUM] - [Ending AUM LY], [Ending AUM LY] )
```
- **Pattern:** last balance (shifted one year), then recompute the ratio
- **Format:** $ (2 decimals); % (2 decimals)
- **Meaning:** How much assets grew over the year (+19.58% in 2024). It is blank for 2020 because there is no 2019 data; there is no `, 0` in `DIVIDE`, so a missing year is never shown as a fake 0%.

### 5. `Ending AUM PM` and `AUM MoM %`
```DAX
Ending AUM PM = CALCULATE ( [Ending AUM], DATEADD ( dim_date[date], -1, MONTH ) )
AUM MoM %     = DIVIDE ( [Ending AUM] - [Ending AUM PM], [Ending AUM PM] )
```
- **Pattern:** last balance (shifted one month), then recompute the ratio
- **Format:** $ (2 decimals); % (2 decimals)
- **Meaning:** Short-term momentum: AUM rose 4.25% from Nov to Dec 2024.

### 6. `Avg Monthly AUM`
```DAX
Avg Monthly AUM =
DIVIDE (
    SUM ( fact_portfolio_snapshot[aum] ),
    DISTINCTCOUNT ( fact_portfolio_snapshot[snapshot_date] )
)
```
- **Pattern:** recompute (Σ balances ÷ number of months = the average balance)
- **Format:** $ (2 decimals)
- **Meaning:** The average assets we actually managed through the period ($11.29B in 2024), which is the right base for anything earned over time, such as fees.

### 7. `Fee Yield (bps)`
```DAX
Fee Yield (bps) = DIVIDE ( [Total Fees] * 12 * 10000, SUM ( fact_portfolio_snapshot[aum] ) )
```
- **Pattern:** recompute from additive parts across **two fact tables** (fees ÷ Σ monthly aum, annualized)
- **Format:** decimal number (2 decimals), read as basis points
- **Meaning:** The annual revenue earned per dollar managed: 43.15 bps in 2024, ranging from 36 bps for UHNW to 83 bps for Retail.

### 8. `Organic Growth Rate`
```DAX
Organic Growth Rate = DIVIDE ( [Net Flows], [Ending AUM LY] )
```
- **Pattern:** recompute (an additive flow ÷ the prior-year balance)
- **Format:** % (2 decimals)
- **Meaning:** Growth from net new client money alone, excluding market returns: 0.73% in 2024.

### 9. `AUM-Weighted Alpha`
```DAX
AUM-Weighted Alpha =
VAR LastSnap =
    LASTNONBLANK ( dim_date[date], CALCULATE ( COUNTROWS ( fact_portfolio_snapshot ) ) )
RETURN
    CALCULATE (
        DIVIDE (
            SUMX ( fact_portfolio_snapshot, fact_portfolio_snapshot[aum] * fact_portfolio_snapshot[active_alpha_ytd] ),
            SUM ( fact_portfolio_snapshot[aum] )
        ),
        LastSnap,
        fact_portfolio_snapshot[is_return_suspect] = 0
    )
```
- **Pattern:** recompute-and-weight (SUMX of aum × alpha ÷ Σ aum), at the last snapshot only
- **Format:** % (2 decimals)
- **Meaning:** How much the average client dollar beat its benchmark this year (+1.45% in 2024), counting only returns we trust.

### 10. `Alpha Signal`
```DAX
Alpha Signal =
VAR a = [AUM-Weighted Alpha]
RETURN
    SWITCH (
        TRUE (),
        ISBLANK ( a ), BLANK (),
        a >= 0.02, "Outperforming",
        a <= -0.02, "Lagging",
        "In line"
    )
```
- **Pattern:** a text label on top of the recompute-and-weight measure
- **Format:** text
- **Meaning:** A one-word verdict a manager can scan: 2022 overall and the Retail tier in 2024 are "Outperforming"; everything else is "In line".

### 11. `Top 10 Client Share` (built with Claude in Part D)
```DAX
Top 10 Client Share =
VAR _LastDate =
    LASTNONBLANK ( dim_date[Date], CALCULATE ( COUNTROWS ( fact_portfolio_snapshot ) ) )
VAR _ClientBalances =
    CALCULATETABLE (
        ADDCOLUMNS (
            VALUES ( fact_portfolio_snapshot[client_id] ),
            "@Balance", CALCULATE ( SUM ( fact_portfolio_snapshot[aum] ) )
        ),
        _LastDate
    )
VAR _Top10 =
    TOPN ( 10, _ClientBalances, [@Balance], DESC, fact_portfolio_snapshot[client_id], ASC )
VAR _Top10AUM = SUMX ( _Top10, [@Balance] )
RETURN
    DIVIDE ( _Top10AUM, [Ending AUM] )
```
- **Pattern:** last balance (ranked per client on one fixed date), then recompute the ratio
- **Format:** % (2 decimals)
- **Meaning:** Concentration risk. The 10 largest relationships hold 6.16% of all AUM, and 8.13% within UHNW, so losing a single top client would visibly dent that tier.
- **Filter context:** the period's last snapshot date is found **once**, outside the iterator. `TOPN` ranks only the clients visible in the current filter (a tier row keeps only that tier's clients) who have a row on that date, so departed clients are never ranked and no row can exceed 100%. See `claude/verification.md`.

---

## Part C: Design questions

All figures come from pandas on the clean CSVs and agree with Power BI.

### (a) `Ending AUM` vs `SUMX ( VALUES ( dim_client[client_id] ), [Ending AUM] )`

| Calculation | No filters |
|---|---:|
| `Ending AUM` | **$12,729,572,078.86** |
| `SUMX ( VALUES ( dim_client[client_id] ), [Ending AUM] )` | **$13,149,297,713.80** |
| Difference | **$419,725,634.94** |

**Why they differ:** `Ending AUM` finds one last date for the whole filter (Dec 2024) and sums every balance on that date. Inside `SUMX`, context transition evaluates `[Ending AUM]` once per client, so `LASTNONBLANK` finds **each client's own** last snapshot date. Clients who left still have an old "last" balance. In pandas, 175 clients have a final snapshot before Dec 2024 (13 left in 2022, 162 in 2023; all are `is_active = False`). Their final balances add up to exactly $419,725,634.94.

**Which answers "How much do we manage today?":** `Ending AUM`, at $12.73B. The SUMX version adds $420M of money that already walked out the door. It answers "what was each client's last known balance, ever?", which is not a firm-level total. This is the same trap Claude's first `Top 10 Client Share` draft fell into in Part D.

### (b) Why 2024 `Fee Yield (bps)` is lower than the ICE 9 `Effective Fee Rate (bps)`

| 2024 | Numerator | Denominator | Result |
|---|---|---|---:|
| Fee Yield (bps) | Σ fees × 12 × 10,000 | Σ `fact_portfolio_snapshot[aum]` = $135.46B (27,900 client-months) | **43.15** |
| Effective Fee Rate (bps) | Σ fees × 12 × 10,000 | Σ `fact_fees[aum_basis]` = $128.39B (26,216 client-months) | **45.53** |

The numerators are the same ($48.71M of fees). The denominators differ by **$7.07B**. Matching the two tables on (`client_id`, month) in pandas, **1,684 snapshot rows in 2024 (1,082 clients) have AUM but no fee record at all**. Every fee row does have a matching snapshot. If you drop those 1,684 unbilled client-months from the denominator, Fee Yield becomes exactly 45.53 bps, the Effective Fee Rate. The gap appears in every year (7,350 unbilled client-months in 2020–2024) and in every tier (Retail 1,054, HNW 472 and UHNW 158 in 2024).

**Data limitation revealed:** `fact_fees` does not cover every account-month in `fact_portfolio_snapshot`. The data can't tell us whether those months were genuinely fee-free (waivers, promotions, accounts below a minimum) or whether fee records are missing. So the Effective Fee Rate overstates what the **whole** book earns, and Fee Yield understates the price paid by clients who are billed. A manager quoting either number should say which base it uses.

### (c) `AUM-Weighted Alpha`: last snapshot only, and excluding suspects

**Why last snapshot only:** `active_alpha_ytd` is a **year-to-date** figure, so each month's value already contains every earlier month of the year. The December value is the full-year number. Adding or averaging January through December would count the early months many times over (January would be counted 12 times), and mixing months also mixes different holding periods. Reading only the last snapshot gives one clean year-to-date figure per client.

**Why exclude `is_return_suspect = 1`:** these rows have returns flagged as unreliable (148 of the 2,325 clients at Dec 2024). Because the measure is weighted by `aum`, a single large account with a bad return can move the firm-wide number by itself. Excluding them keeps the measure to returns we can defend.

| Dec 2024 snapshot | Value |
|---|---:|
| AUM-weighted, suspects **excluded** (the measure) | **1.45%** |
| Simple mean of `active_alpha_ytd`, same rows (suspects excluded) | **0.88%** |
| AUM-weighted, suspects **included** | **1.67%** |

The simple mean (0.88%) treats a $300K Retail account the same as a $70M UHNW account, so it describes the typical *client*, not the typical *dollar*. The weighted figure is higher because larger accounts beat their benchmarks by more. Including suspects would inflate the result by about 0.22 points (1.67% vs 1.45%), which shows the flagged returns skew positive and would make performance look better than we can support.

### (d) Organic Growth Rate by client tier, 2024

| Tier (2024) | AUM YoY % | Organic Growth Rate | Market / other growth (YoY − organic) | Net flows ($) | Ending AUM LY |
|---|---:|---:|---:|---:|---:|
| HNW | 19.64% | 1.18% | 18.46 pts | ≈ $25.2M | $2.13B |
| Retail | 19.13% | **9.87%** | 9.26 pts | ≈ $44.2M | $0.45B |
| UHNW | 19.59% | 0.10% | 19.49 pts | ≈ $8.1M | $8.07B |
| **Firm** | 19.58% | 0.73% | 18.85 pts | ≈ $77.5M | $10.64B |

**What it says:** all three tiers grew about 19–20%, but almost all of that came from **markets**, not new money. **Retail is the only tier growing through client deposits**, at nearly 10% organic growth and more than half of the firm's net new money in dollars. UHNW, which is 76% of AUM, brought in almost no net new money (0.10%); its growth is essentially market performance. If markets had been flat in 2024, Wildcat's AUM would have grown less than 1%.

**What it does not tell you:**
- **Why flows happened.** Net flows mix new clients, existing clients adding money, and withdrawals by clients who left, so a near-zero UHNW rate could hide strong new business offset by departures.
- **Value of the growth.** A Retail dollar earns 83 bps and an UHNW dollar 36 bps, so dollars of flow aren't equally valuable, and Retail's 9.87% is on a small $0.45B base ($44M in absolute terms).
- **Timing.** A deposit in January and one in December count the same, even though only the January dollar earned fees for most of the year.
- **Market growth exactly.** YoY − organic is only an approximation of investment return, because flows also earn returns during the year.
- **Persistence.** One year of flows says nothing about whether Retail's inflows will continue.
