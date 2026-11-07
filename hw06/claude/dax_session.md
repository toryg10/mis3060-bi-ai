# Part D: Claude DAX session: `Top 10 Client Share`

Workflow: **Draft → Test → Debug → Review** (Week 10). Tool: Claude Desktop, new chat, with `claude/model_metadata.md` attached.

---

## Prompt 1 (Draft)

> I'm building a DAX measure in Power BI Desktop. The attached `model_metadata.md` is exported from my model with `INFO.VIEW.COLUMNS`, `INFO.VIEW.RELATIONSHIPS` and `INFO.VIEW.MEASURES`. Use only the tables, columns and measures it lists. Do not invent any names.
>
> **What the metadata can't tell you:**
> - Grain: `fact_portfolio_snapshot` has one row per client per month (`client_id`, `snapshot_date`). 60 monthly snapshots, Jan 2020 – Dec 2024. `snapshot_date` is always the 1st of the month.
> - `aum` is a **balance** (semi-additive): it can be summed across clients but never across months. `active_alpha_ytd` is a year-to-date rate.
> - Facts relate to `dim_date[Date]` (marked as the date table) and to `dim_client[client_id]`, many-to-one, single direction.
> - I already have `[Ending AUM]`, which returns the balance at the last snapshot date in the current filter using `LASTNONBLANK`. Reuse it rather than rewriting it.
>
> **Business definition:** `Top 10 Client Share` = the share of `[Ending AUM]` held by the 10 largest clients **within the current filter context**. For example, in a table by `dim_client[client_tier]` filtered to 2024, each tier row must show the share of that tier's Ending AUM held by that tier's own top 10 clients, so no row can exceed 100%. Clients are ranked by their own Ending AUM.
>
> Please give me:
> 1. The DAX measure, formatted for readability
> 2. A plain-English explanation of its filter context: what TOPN iterates over, how the ranking and the `[Ending AUM]` values change on a tier row, on a year row, and at the grand total, and what happens with ties at rank 10
> 3. A DAX query (`EVALUATE …`) I can run in DAX query view to test it: the grand total, by `dim_date[Year]`, and by `dim_client[client_tier]` for 2024

## Claude's response 1

Claude Desktop, full response, verbatim:

> One thing to check before the code: the metadata file you attached only has columns and relationships. It has no INFO.VIEW.MEASURES section, so [Ending AUM] isn’t listed. I’ve reused it as you asked, assuming it’s spelled exactly that way. Every other name below is from the file.
>
> 1. The measure
> dax
> Top 10 Client Share =
> VAR _Clients =
>     FILTER (
>         VALUES ( dim_client[client_id] ),           -- clients visible in the current filter
>         NOT ISBLANK ( [Ending AUM] )                -- drop clients with no balance in the period
>     )
> VAR _Top10 =
>     TOPN (
>         10,
>         _Clients,
>         [Ending AUM], DESC,                         -- rank by each client's own Ending AUM
>         dim_client[client_id], ASC                  -- tie-breaker: always exactly 10 rows
>     )
> VAR _Top10AUM = SUMX ( _Top10, [Ending AUM] )
> VAR _TotalAUM = [Ending AUM]                        -- Ending AUM of the whole current context
> RETURN
>     DIVIDE ( _Top10AUM, _TotalAUM )
>
> Set the format to Percentage.
>
> 2. How the filter context works
>
> What TOPN iterates over. It ranks the dim_client[client_id] values that are visible in the current filter context, after removing clients whose [Ending AUM] is blank. For each client it calls [Ending AUM] inside a row context. Because that’s a measure, DAX applies context transition: the current client_id becomes a filter and is added on top of the outer filters. Each client is therefore ranked by its own balance on the last snapshot date in the period. SUMX over _Top10 adds up those same client-level values. The denominator _TotalAUM is evaluated outside any iterator, so it’s the Ending AUM of the whole cell.
>
> On a tier row (filtered to 2024). dim_client[client_tier] filters dim_client directly, so VALUES returns only that tier’s clients. Each client’s [Ending AUM] is its Dec 2024 balance, and the denominator is the tier’s total Dec 2024 balance. That way the top 10 always comes from the tier being measured. A tier with 10 or fewer active clients shows 100%.
>
> On a year row. The dim_date[Year] filter reaches fact_portfolio_snapshot, but it doesn’t reach dim_client, because the relationships run one way, from dim to fact. So VALUES ( dim_client[client_id] ) returns every client, including ones with no snapshot that year. The NOT ISBLANK filter removes those clients so they can’t take places in the top 10. Rankings and the denominator both use December of that year, since that’s the last snapshot date inside the year.
>
> At the grand total. There’s no date or client filter. All clients are ranked by their balance on the last snapshot date in the model (Dec 2024), and the denominator is total AUM on that date.
>
> Ties at rank 10. By default, TOPN returns every row tied at the cutoff, so a tie could produce 11 or more “top 10” clients. The second sort key, dim_client[client_id] ASC, breaks ties deterministically so you always get exactly 10. The lower client_id wins, which is arbitrary but reproducible. If you’d rather include everyone tied at rank 10, delete that line.
>
> ⚠️ A risk to test, which depends on how [Ending AUM] is written. Suppose it uses something like LASTNONBLANK ( dim_date[Date], <sum of aum> ). Then context transition makes LASTNONBLANK find each client’s own last date, not the period’s last date. A client who left in June 2024 would get their June balance at client level but contribute nothing to the tier’s December total. That balance would land in the numerator but not the denominator. In the worst case, a row could go over 100%. The test query below checks for this. If it fails, the fix is to calculate the period’s last snapshot date once, outside the iterator, and apply it to every client.
>
> 3. Test query (DAX query view)
> dax
> DEFINE
>     MEASURE fact_portfolio_snapshot[Top 10 Client Share] =
>         VAR _Clients =
>             FILTER ( VALUES ( dim_client[client_id] ), NOT ISBLANK ( [Ending AUM] ) )
>         VAR _Top10 =
>             TOPN ( 10, _Clients, [Ending AUM], DESC, dim_client[client_id], ASC )
>         RETURN
>             DIVIDE ( SUMX ( _Top10, [Ending AUM] ), [Ending AUM] )
>
>     -- Sanity checks
>     MEASURE fact_portfolio_snapshot[Clients Ranked] =
>         COUNTROWS ( FILTER ( VALUES ( dim_client[client_id] ), NOT ISBLANK ( [Ending AUM] ) ) )
>     MEASURE fact_portfolio_snapshot[Sum of Client Ending AUM] =
>         SUMX ( VALUES ( dim_client[client_id] ), [Ending AUM] )
>     MEASURE fact_portfolio_snapshot[Denominator Gap] =
>         [Sum of Client Ending AUM] - [Ending AUM]      -- should be 0
>
> -- 1. Grand total
> EVALUATE
> ROW (
>     "Ending AUM", [Ending AUM],
>     "Top 10 Client Share", [Top 10 Client Share],
>     "Clients Ranked", [Clients Ranked],
>     "Denominator Gap", [Denominator Gap]
> )
>
> -- 2. By year
> EVALUATE
> SUMMARIZECOLUMNS (
>     dim_date[Year],
>     "Ending AUM", [Ending AUM],
>     "Top 10 Client Share", [Top 10 Client Share],
>     "Clients Ranked", [Clients Ranked],
>     "Denominator Gap", [Denominator Gap]
> )
> ORDER BY dim_date[Year]
>
> -- 3. By client tier, 2024 only
> EVALUATE
> SUMMARIZECOLUMNS (
>     dim_client[client_tier],
>     TREATAS ( { 2024 }, dim_date[Year] ),
>     "Ending AUM", [Ending AUM],
>     "Top 10 Client Share", [Top 10 Client Share],
>     "Clients Ranked", [Clients Ranked],
>     "Denominator Gap", [Denominator Gap]
> )
> ORDER BY dim_client[client_tier]
>
> What to look for:
>
> No share above 100%. A tier with Clients Ranked of 10 or fewer should show exactly 100%.
> Denominator Gap = 0 on every row. If it isn’t, the per-client LASTNONBLANK problem described above is happening.
> The 2024 row in query 2 should match the grand total in query 1, because both use Dec 2024.
> Tier rows should be higher than the 2024 total share, since each tier’s top 10 is drawn from a smaller group.
>
> I used dim_date[Year] rather than fact_portfolio_snapshot[Year] because only the date table filters every fact table.

---

## Test: Claude's test query, run unchanged in DAX query view

| Slice | Ending AUM | Top 10 Client Share | Clients Ranked | Denominator Gap |
|---|---:|---:|---:|---:|
| Grand total | 12,729,572,078.86 | 0.06 | **2,500** | **419,725,634.94** |
| 2020 | 8,130,190,789.37 | 0.07 | 1,847 | 0 |
| 2021 | 10,010,301,949.11 | 0.06 | 2,157 | 0 |
| 2022 | 9,308,159,286.53 | 0.06 | 2,500 | 0 |
| 2023 | 10,644,971,737.00 | 0.06 | **2,487** | **358,719,676.65** |
| 2024 | 12,729,572,078.86 | 0.06 | 2,325 | 0 |
| HNW (2024) | 2,548,521,154.33 | 0.03 | 687 | 0 |
| Retail (2024) | 533,452,497.89 | 0.02 | 1,394 | 0 |
| UHNW (2024) | 9,647,598,426.64 | 0.08 | 244 | 0 |

The measure runs as written and every value matches pandas. But the Denominator Gap is **not** 0 at the grand total and in 2023, which confirms Claude's own warning: `[Ending AUM]` uses `LASTNONBLANK`, so under context transition each client gets **its own** last snapshot. At the grand total, 2,500 clients are ranked, but only 2,325 exist at Dec 2024: 175 departed clients are scored at their final balance. The shares are still right only because none of those clients is in a top 10 (pandas: the top-10 set is identical either way on every slice).

---

## Prompt 2 (Debug)

> I ran your test query. Every number matches my pandas check, but your warning was right: Denominator Gap is $419,725,634.94 at the grand total (Clients Ranked = 2,500, while only 2,325 clients exist at Dec 2024) and $358,719,676.65 in 2023 (2,487 ranked). All other years and all three 2024 tiers show a gap of 0. My `[Ending AUM]` is:
>
> ```
> Ending AUM = CALCULATE ( SUM ( fact_portfolio_snapshot[aum] ), LASTNONBLANK ( dim_date[date], CALCULATE ( COUNTROWS ( fact_portfolio_snapshot ) ) ) )
> ```
>
> Please rewrite `Top 10 Client Share` so it finds the period's last snapshot date **once**, outside the iterator, and ranks every client by its balance **on that date**. Clients with no row on that date must not be ranked. Keep `[Ending AUM]` unchanged. Also update the `Clients Ranked` and `Denominator Gap` test measures to use the same date logic, so I can rerun the test query and confirm the gap is 0 everywhere.

## Claude's response 2

Claude Desktop, full response, verbatim:

> The cause is context transition. Inside TOPN and SUMX, [Ending AUM] runs once per client, so its LASTNONBLANK finds each client’s own last snapshot date. A client who left before the end of the period still got ranked on a stale balance. That explains your numbers: at the grand total, 175 clients (2,500 − 2,325) whose last snapshot was before Dec 2024 got into the numerator and the “Sum of Client” check, but not into [Ending AUM]. The same thing happened to clients who left during 2023.
>
> The rewrite finds the period’s last date once, in the outer filter context, with the same LASTNONBLANK expression [Ending AUM] uses. It then applies that date as a fixed filter to every client.
>
> 1. Revised measure
> dax
> Top 10 Client Share =
> VAR _LastDate =                                         -- found ONCE, in the outer filter context
>     LASTNONBLANK (
>         dim_date[Date],
>         CALCULATE ( COUNTROWS ( fact_portfolio_snapshot ) )
>     )
> VAR _ClientBalances =                                   -- only clients with a row ON that date
>     CALCULATETABLE (
>         ADDCOLUMNS (
>             VALUES ( fact_portfolio_snapshot[client_id] ),
>             "@Balance", CALCULATE ( SUM ( fact_portfolio_snapshot[aum] ) )
>         ),
>         _LastDate
>     )
> VAR _Top10 =
>     TOPN (
>         10,
>         _ClientBalances,
>         [@Balance], DESC,
>         fact_portfolio_snapshot[client_id], ASC         -- tie-breaker: exactly 10 rows
>     )
> VAR _Top10AUM = SUMX ( _Top10, [@Balance] )
> RETURN
>     DIVIDE ( _Top10AUM, [Ending AUM] )                  -- [Ending AUM] unchanged
>
> What changed and why:
>
> _LastDate is a one-row table that keeps its lineage to dim_date[Date], so it works as a filter argument. It’s evaluated before any iteration, which means every client gets the same date.
> The clients come from VALUES ( fact_portfolio_snapshot[client_id] ) evaluated under _LastDate. That list contains only clients who have a row on that date. Clients with no row on that date are never ranked, so the NOT ISBLANK filter isn’t needed anymore.
> Tier and other dim_client filters still apply, because dim_client filters the fact table through the client_id relationship.
> @Balance is calculated once per client and reused for both ranking and summing, so the measure no longer calls [Ending AUM] inside the iterator.
> 2. Revised test query
> dax
> DEFINE
>     MEASURE fact_portfolio_snapshot[Top 10 Client Share] =
>         VAR _LastDate =
>             LASTNONBLANK ( dim_date[Date], CALCULATE ( COUNTROWS ( fact_portfolio_snapshot ) ) )
>         VAR _ClientBalances =
>             CALCULATETABLE (
>                 ADDCOLUMNS (
>                     VALUES ( fact_portfolio_snapshot[client_id] ),
>                     "@Balance", CALCULATE ( SUM ( fact_portfolio_snapshot[aum] ) )
>                 ),
>                 _LastDate
>             )
>         VAR _Top10 =
>             TOPN ( 10, _ClientBalances, [@Balance], DESC, fact_portfolio_snapshot[client_id], ASC )
>         RETURN
>             DIVIDE ( SUMX ( _Top10, [@Balance] ), [Ending AUM] )
>
>     -- Sanity checks, same date logic
>     MEASURE fact_portfolio_snapshot[Last Snapshot Date] =
>         MAXX (
>             LASTNONBLANK ( dim_date[Date], CALCULATE ( COUNTROWS ( fact_portfolio_snapshot ) ) ),
>             dim_date[Date]
>         )
>     MEASURE fact_portfolio_snapshot[Clients Ranked] =
>         VAR _LastDate =
>             LASTNONBLANK ( dim_date[Date], CALCULATE ( COUNTROWS ( fact_portfolio_snapshot ) ) )
>         RETURN
>             CALCULATE ( DISTINCTCOUNT ( fact_portfolio_snapshot[client_id] ), _LastDate )
>     MEASURE fact_portfolio_snapshot[Sum of Client Ending AUM] =
>         VAR _LastDate =
>             LASTNONBLANK ( dim_date[Date], CALCULATE ( COUNTROWS ( fact_portfolio_snapshot ) ) )
>         RETURN
>             SUMX (
>                 CALCULATETABLE ( VALUES ( fact_portfolio_snapshot[client_id] ), _LastDate ),
>                 CALCULATE ( SUM ( fact_portfolio_snapshot[aum] ), _LastDate )
>             )
>     MEASURE fact_portfolio_snapshot[Denominator Gap] =
>         [Sum of Client Ending AUM] - [Ending AUM]           -- should be 0
>
> -- 1. Grand total
> EVALUATE
> ROW (
>     "Last Snapshot Date", [Last Snapshot Date],
>     "Ending AUM", [Ending AUM],
>     "Top 10 Client Share", [Top 10 Client Share],
>     "Clients Ranked", [Clients Ranked],
>     "Denominator Gap", [Denominator Gap]
> )
>
> -- 2. By year
> EVALUATE
> SUMMARIZECOLUMNS (
>     dim_date[Year],
>     "Last Snapshot Date", [Last Snapshot Date],
>     "Ending AUM", [Ending AUM],
>     "Top 10 Client Share", [Top 10 Client Share],
>     "Clients Ranked", [Clients Ranked],
>     "Denominator Gap", [Denominator Gap]
> )
> ORDER BY dim_date[Year]
>
> -- 3. By client tier, 2024 only
> EVALUATE
> SUMMARIZECOLUMNS (
>     dim_client[client_tier],
>     TREATAS ( { 2024 }, dim_date[Year] ),
>     "Last Snapshot Date", [Last Snapshot Date],
>     "Ending AUM", [Ending AUM],
>     "Top 10 Client Share", [Top 10 Client Share],
>     "Clients Ranked", [Clients Ranked],
>     "Denominator Gap", [Denominator Gap]
> )
> ORDER BY dim_client[client_tier]
> 3. What to expect on the rerun
> Grand total: Clients Ranked drops from 2,500 to 2,325, and every number matches the 2024 row.
> 2023: Clients Ranked drops below 2,487, to the number of clients with a Dec 2023 snapshot.
> The other years and all three tiers: unchanged, since they had no gap before.
> Denominator Gap: 0 on every row.
>
> One caveat about the gap check: it now uses the same date logic as [Ending AUM], so it will be 0 almost by construction. The independent check is Clients Ranked. Compare it with your pandas count of clients that have a row on each period’s last snapshot date.
>
> Also, the grand-total and 2023 shares may change, because those top 10 lists may have included departed clients with stale balances. Your results are rounded to two decimals (0.06), so a small change wouldn’t show. To compare against pandas, wrap the share in ROUND ( [Top 10 Client Share], 4 ) or show more decimals.
