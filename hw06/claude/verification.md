# Part D: Verification of Claude's `Top 10 Client Share`

Workflow: Draft → Test → Debug → Review. Prompts and full responses are in `dax_session.md`; the metadata Claude worked from is in `model_metadata.md`.

## 1. Did Claude's measure run as written? What did its test query return?

**Yes.** Both drafts ran in DAX query view without edits. I ran each test query exactly as Claude wrote it. The only change: for the second run I added one column, `Share x 10000`, because the query view rounds shares to two decimals (0.06).

| Slice | Draft 1: Clients Ranked | Draft 1: Denominator Gap | Draft 2: Clients Ranked | Draft 2: Gap | Share (both drafts) |
|---|---:|---:|---:|---:|---:|
| Grand total | **2,500** | **$419,725,634.94** | 2,325 | 0 | 6.16% |
| 2020 | 1,847 | 0 | 1,847 | 0 | 7.04% |
| 2021 | 2,157 | 0 | 2,157 | 0 | 6.38% |
| 2022 | 2,500 | 0 | 2,500 | 0 | 5.53% |
| 2023 | **2,487** | **$358,719,676.65** | 2,325 | 0 | 6.04% |
| 2024 | 2,325 | 0 | 2,325 | 0 | 6.16% |
| HNW (2024) | 687 | 0 | 687 | 0 | 3.14% |
| Retail (2024) | 1,394 | 0 | 1,394 | 0 | 1.83% |
| UHNW (2024) | 244 | 0 | 244 | 0 | 8.13% |

Draft 1 gave the right shares but **ranked the wrong clients** at the grand total and in 2023. Its `Denominator Gap` sanity check exposed that.

## 2. Which rows of `measure_reconciliation.csv` prove it?

- `Top 10 Client Share, total`: Power BI 0.0615892675 = pandas (diff ≈ 3e-11)
- `Top 10 Client Share, tier=HNW (2024)`: 0.0313967475
- `Top 10 Client Share, tier=Retail (2024)`: 0.0183482183
- `Top 10 Client Share, tier=UHNW (2024)`: 0.0812642675

The pandas side ranks clients by their `aum` on the slice's single last snapshot date, then divides the top-10 sum by Ending AUM.

**Caveat (raised by Claude Code's review):** these four rows alone **cannot tell Draft 1 from Draft 2**. No departed client is large enough to make a top 10, so both drafts produce the same shares. What actually proves the fix is the `Clients Ranked` column above. Pandas counts clients with a row on each period's last snapshot date as 2,325 at the grand total and in 2023, plus 1,847 / 2,157 / 2,500 / 2,325 by year and 687 / 1,394 / 244 by tier. Draft 2 matches all of these; Draft 1 does not (2,500 and 2,487). The same 2,325 also appears as `Ending Clients, total` in the reconciliation file.

## 3. Edge cases checked

1. **Grand total (no filters).** This is where Draft 1 broke: 175 clients whose last snapshot was in 2022–2023 were ranked on stale balances, creating a $419.7M gap between the numerator's universe and `[Ending AUM]`. Draft 2: 2,325 clients ranked, gap 0.
2. **`dim_date[Year]` = 2023.** 162 clients left during 2023, so Draft 1 ranked 2,487 clients against a Dec 2023 denominator that only contains 2,325. Draft 2 fixes it. 2022 is a useful contrast: all 2,500 clients still existed at Dec 2022, so both drafts agree there.
3. **The 2024 tier table.** Each tier ranks only its own clients (687 + 1,394 + 244 = 2,325), and every share is far below 100%. The tier shares (3.1% / 1.8% / 8.1%) don't add up to the firm-wide 6.16%, which is expected because each tier has its own top 10. This is the case the guide's troubleshooting table warns about (`TOPN` over `ALL ( dim_client )` gives > 100%).
4. **Ties at rank 10.** Claude added `client_id ASC` as a tie-breaker so `TOPN` always returns exactly 10 rows. In pandas the 10th and 11th balances differ at the grand total and in every 2024 tier (e.g. $74.42M vs $72.11M firm-wide; HNW $7.80M vs $7.75M), so no tie affects these results.

## 4. What I changed and why

I **replaced Claude's first draft with its second.** Draft 1 called `[Ending AUM]` inside `TOPN` / `SUMX`. Through context transition, `LASTNONBLANK` then ran per client and found **each client's own** last date, so departed clients were ranked at their final balance. That breaks the business definition, "the 10 largest clients **within the current filter**": a client who left in 2023 is not one of our clients at Dec 2024.

Draft 2 finds the period's last date **once**, outside the iterator, and ranks only clients with a row on that date. I kept Draft 2 unchanged. The only addition is the `Share x 10000` test column. I formatted the measure as a percentage with 2 decimals.

## 5. One claim confirmed and one refuted

- **Confirmed: Claude's ⚠️ warning in response 1.** It warned that if `[Ending AUM]` uses `LASTNONBLANK`, context transition would make each client find its own last date, putting departed clients in the numerator but not the denominator. Its own test query proved this: `Clients Ranked` = 2,500 vs 2,325 actual, and a $419,725,634.94 gap. The gap equals, to the cent, the pandas sum of the final balances of the 175 clients whose last snapshot is before Dec 2024 (the same number as Part C(a)).
- **Refuted: "the grand-total and 2023 shares may change"** after the fix (response 2). They did not: 615.89 and 603.79 (× 10⁻⁴) before and after, and pandas shows the top-10 client set is identical under both date rules on every slice.
- **Also refuted: "the metadata file … has no INFO.VIEW.MEASURES section"** (response 1). Section 3 of `model_metadata.md` lists all 15 measures, including `[Ending AUM]`. Claude either received an earlier copy of the file or did not read it fully. It handled this sensibly by stating the assumption that `[Ending AUM]` exists with that exact name.

**Judgment:** Claude used only real table and column names, explained the filter context correctly, and predicted its own failure mode before I tested it. But its first draft would have shipped a measure that is right only by luck on this data. The test query, plus an independent count in pandas, is what caught it.
