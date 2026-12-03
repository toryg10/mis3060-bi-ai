# Executive Summary: Where Did 2024 Growth Come From?

*To: Managing Director, Wildcat Capital · Source: HW7 dashboard (`dashboard/hw07.pbix`); every figure reconciled in `reports/kpi_reconciliation.csv`*

Wildcat's AUM grew 19.6% in 2024, from $10.64 billion to $12.73 billion, but almost none of that growth came from new money. Net flows were only $77.5 million (0.73% organic growth). The other $2.01 billion, or 96% of the $2.08 billion increase, was market change.

By tier, UHNW drove most of the dollar growth: $1.57 billion from markets against just $8.1 million of net flows. HNW added $393 million from markets and $25.2 million of new money. Retail is the one exception. It brought in $44.2 million of net flows, 57% of the firm's total, so about half of its growth came from new money. Retail also earns 82.81 bps in fees, almost double the firm's 43.15 bps, and its AUM-weighted alpha was 2.40%.

By region, the Northeast, Mid-Atlantic and Southeast produced about 89% of the growth, and no region got more than 4.4% of its growth from net flows.

One limitation: Market Change is a residual, not pure investment return. It is net of advisory fees and would also absorb clients who leave without a recorded withdrawal. No clients left in 2024, but 175 departures (about $400 million) in 2023 make year-over-year comparisons less clean.

---

## Audit table

Every number and claim in the summary, the measure behind it, and the reconciliation row that supports it. Reconciliation rows are `measure | slice` in `reports/kpi_reconciliation.csv` unless stated otherwise. "Correct" means the figure in the summary agrees with the reconciled value; "corrected" means the Claude draft's wording or figure was changed.

| # | Number or claim in the summary | Measure | Supporting row(s) | Reconciled value | Status |
|---|---|---|---|---|---|
| 1 | AUM grew **19.6%** in 2024 | AUM YoY % | `AUM YoY % \| year=2024` | 0.1958295798 | Correct |
| 2 | from **$10.64 billion** | Ending AUM LY | `Ending AUM LY \| year=2024` | $10,644,971,737.00 | Correct |
| 3 | to **$12.73 billion** | Ending AUM | `Ending AUM \| year=2024` | $12,729,572,078.86 | Correct |
| 4 | Net flows were only **$77.5 million** | Net Flows | `Net Flows \| year=2024` | $77,513,055.26 | Correct |
| 5 | **0.73%** organic growth | Organic Growth Rate | `Organic Growth Rate \| year=2024` | 0.0072816591 | Correct |
| 6 | The other **$2.01 billion** was market change | Market Change | `Market Change \| year=2024` | $2,007,087,286.60 | Correct |
| 7 | **96%** of the increase | Market Change ÷ (Ending AUM − Ending AUM LY) | rows 2, 3 and 6 | 2,007,087,286.60 ÷ 2,084,600,341.86 = 96.28% | **Corrected**: Claude wrote 96.3%; rounded to 96% to match the dashboard title |
| 8 | the **$2.08 billion** increase | Ending AUM − Ending AUM LY | rows 2 and 3 | $2,084,600,341.86 | Correct |
| 9 | UHNW drove most of the dollar growth | Net Flows + Market Change by tier | `Net Flows \| tier=UHNW (2024)`, `Market Change \| tier=UHNW (2024)` | $1,580,576,488.73 of $2,084,600,341.86 = 75.8% | Correct |
| 10 | UHNW **$1.57 billion** from markets | Market Change | `Market Change \| tier=UHNW (2024)` | $1,572,474,887.34 | Correct |
| 11 | UHNW **$8.1 million** of net flows | Net Flows | `Net Flows \| tier=UHNW (2024)` | $8,101,601.39 | Correct |
| 12 | HNW **$393 million** from markets | Market Change | `Market Change \| tier=HNW (2024)` | $393,139,597.65 | Correct |
| 13 | HNW **$25.2 million** of new money | Net Flows | `Net Flows \| tier=HNW (2024)` | $25,227,406.26 | Correct |
| 14 | Retail brought in **$44.2 million** of net flows | Net Flows | `Net Flows \| tier=Retail (2024)` | $44,184,047.61 | Correct |
| 15 | **57%** of the firm's total net flows | Net Flows (Retail) ÷ Net Flows (firm) | rows 4 and 14 | 44,184,047.61 ÷ 77,513,055.26 = 57.0% | Correct (derived by Claude; checked) |
| 16 | **about half** of Retail's growth came from new money | Net Flows ÷ (Net Flows + Market Change) | `Net Flows \| tier=Retail (2024)`, `Market Change \| tier=Retail (2024)` | 44,184,047.61 ÷ 85,656,849.22 = 51.58% (the tier chart's label) | **Corrected**: added; replaces the draft's "clearest organic-growth engine", which was an opinion |
| 17 | Retail earns **82.81 bps** in fees | Fee Yield (bps) | `Fee Yield (bps) \| tier=Retail (2024)` | 82.8105364654 | Correct |
| 18 | the firm's **43.15 bps** | Fee Yield (bps) | `hw06/reports/measure_reconciliation.csv`: `Fee Yield (bps) \| year=2024` (same measure, reconciled in HW6) | 43.154344109 | Correct |
| 19 | **almost double** | ratio of rows 17 and 18 | rows 17 and 18 | 82.81 ÷ 43.15 = 1.92× | Correct |
| 20 | Retail AUM-weighted alpha **2.40%** | AUM-Weighted Alpha | `AUM-Weighted Alpha \| tier=Retail (2024)` | 0.0240410089 | Correct |
| 21 | Northeast, Mid-Atlantic and Southeast produced **about 89%** of the growth | Net Flows + Market Change by region | `Net Flows` and `Market Change` rows for `region=Northeast`, `Mid-Atlantic`, `Southeast (2024)` | $1,852,308,480.55 of $2,084,600,341.86 = 88.9% | Correct (derived by Claude; checked) |
| 22 | no region got more than **4.4%** of its growth from net flows | Net Flows ÷ (Net Flows + Market Change) by region | `Net Flows \| region=Northeast (2024)`, `Market Change \| region=Northeast (2024)` (the highest) | 32,200,393.44 ÷ 735,281,889.54 = 4.38% | Correct |
| 23 | Market Change is a residual, net of advisory fees | Market Change definition | `Market Change \| year=2024`; definition in `design_plan.md` and `data/README.md` | Ending AUM − Ending AUM LY − Net Flows; "Advisory Fee" transactions are not flows | Correct (**limitation**) |
| 24 | **No clients left in 2024** | Ending Clients / snapshot comparison | pandas check of the Dec 2023 vs. Dec 2024 snapshots (`claude/design_critique.md`, suggestion 5) | 0 clients in Dec 2023 without a Dec 2024 snapshot | Correct |
| 25 | **175 departures (about $400 million)** in 2023 | Ending AUM (Dec 2022 snapshot) | Claude Code review of the extract script (`README.md`) and `data/README.md` | 175 clients, $400.4M in Dec 2022, no Dec 2023 snapshot | Correct. I checked Claude's assumption that these exits were not recorded as withdrawals: in 2023 these clients had $26.6M of withdrawals but $32.5M of deposits, so their ~$400M of balances left the snapshot with no matching withdrawal. |

**Limitation sentences:** the last paragraph (rows 23–25) states the limitation of the Market Change measure.

## Claude's draft (for reference)

Claude Desktop was given the verified values above as text (no screenshot) and asked for a 150–200 word summary. Its draft:

> AUM grew 19.6% in 2024, from $10.64 billion to $12.73 billion. Markets, not new money, drove it: net flows were just $77.5 million (0.73% organic growth), while market change contributed $2.01 billion, or 96.3% of the $2.08 billion increase.
> UHNW clients produced most of the gain, $1.57 billion of market change against only $8.1 million of net flows; HNW added $393 million from markets and $25.2 million in new money. Retail is the exception: it brought in $44.2 million, 57% of firm-wide net flows, and earns 82.81 bps in fees versus the firm's 43.15 bps while delivering 2.40% AUM-weighted alpha, making it our clearest organic-growth engine despite holding only $533 million.
> Regionally, the Northeast, Mid-Atlantic and Southeast produced about 89% of total growth; no region drew more than 4.4% of its growth from net flows.
> Market Change is a residual, not pure investment return: it is net of advisory fees and would absorb client exits without a recorded withdrawal. None occurred in 2024, but 175 such exits (about $400 million) in 2023 cloud year-over-year comparisons.

Claude flagged three figures it had derived (57%, about 89%, and the assumption that the 2023 exits had no recorded withdrawal); all three are checked in rows 15, 21 and 25.

**What changed from the draft:** shorter sentences and plainer wording; 96.3% rounded to 96% to match the dashboard; "about half of its growth came from new money" (51.58%, the figure on the tier chart) added for Retail; the opinion "our clearest organic-growth engine" and the "$533 million" aside removed; "almost double" added to make the fee comparison concrete; the limitation kept as its own paragraph.
