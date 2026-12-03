# HW7 Design Plan: Where Did 2024 Growth Come From?

## Part A, item 1: Audience and question

**Audience.** The managing director of Wildcat Capital, who knows the business well but has well under a minute per page and does not build Power BI reports.

**Question.** Where did Wildcat's 2024 AUM growth come from, investment markets or net new client money, and which client tiers and advisor regions drove it?

**What the reader must conclude in 10 seconds.** AUM grew 19.6% in 2024 to $12.73B, but almost all of the $2.08B increase (about $2.01B, or 96%) came from markets rather than new money ($77.5M of net flows); Retail is the only tier where new money is a meaningful share of growth.

*Every visual on Page 1 must support this sentence. Page 2 lets the reader check it for one tier at a time.*

## Part A, item 2: Wireframes

Both pages are 16:9. Each box is numbered and labelled with its fields or measures and the question it answers.

**Page 1: Growth Drivers** (`design/wireframe_page1.png`)

![Page 1 wireframe](design/wireframe_page1.png)

**Page 2: Segment Detail, drill-through** (`design/wireframe_page2.png`)

![Page 2 wireframe](design/wireframe_page2.png)

Reading order follows the question: the title gives the answer, the cards give the four headline numbers, the waterfall shows markets vs. new money, and the two bar charts show which tiers and regions drove it. The caveat sits at the bottom where every reader passes it.

## Part A, item 3: Visual choices

Week 11 framework: what data types are shown, how many measures, and what type of analysis the reader needs.

| # | Visual | Data types | Measures | Analysis type | Why this visual |
|---|---|---|---|---|---|
| P1-4 to 7 | KPI tiles (Ending AUM, Net Flows, Market Change, Organic Growth Rate), built as one-value **tables** because Card visuals do not render on Apporto (approved by the professor in HW6) | Single numeric values for the selected year | 1 each (+ AUM YoY % as the comparison on Ending AUM) | Headline KPI | One number per card is the fastest thing to read; the YoY reference label gives context without another visual. |
| P1-8 | Waterfall | One small categorical field (2 growth components + total) and one currency measure | 1 (Growth Amount = Net Flows or Market Change) | Composition of a change | A waterfall is built for "how did we get from A to B"; the two steps sum visibly to the total change. Zero-based, unlike Claude's prototype, so the flows step is shown at its true, small size. |
| P1-9 | 100% stacked bar by client tier | Nominal category (3 tiers) and two additive measures | 2 | Part-to-whole share, compared across categories | Shows the share of each tier's growth that came from new money; horizontal bars keep labels readable; sorted by flow share so Retail (52%) is on top. |
| P1-10 | 100% stacked bar by region | Nominal category (5 regions) and two additive measures | 2 | Part-to-whole share, compared across categories | Same encoding as the tier chart so the two can be read together; sorted by flow share. |
| P1-2, 3 | List slicers (year, region) | Ordinal (year) and nominal (region) | 0 | Filtering | The newer list slicer in my Power BI has no dropdown style, so both are compact lists in the top-right corner; year is single-select so every growth measure has one prior year. |
| P1-11 | Text box | Text | 0 | Context | The Market Change caveat must be visible, not hidden in a tooltip. |
| P2-4 to 8 | Cards | Single numeric values (Alpha Signal as text label) | 1 each | Segment KPI | Same card style as Page 1 so the reader recognises the pattern. |
| P2-9 | Line chart | Continuous time (month) and one currency measure | 1 (Ending AUM) | Trend over time | Lines are the standard encoding for a balance over time; y-axis from $0 so growth is not exaggerated. |
| P2-10 | Table (Top N = 10) | Client names (nominal) and one currency measure | 1 (Ending AUM) + region as context | Ranking / exact lookup | A ranking of named clients needs exact names and values; data bars add a quick visual comparison. |

**Principles applied on both pages:** bars sorted by value; one accent colour (blue for net flows, the thing the MD asked about) with market change in neutral grey on the bar charts. Power BI's waterfall can only colour by increase / decrease / total, so after the design critique (Part E) both growth steps in the waterfall are grey and the total dark grey, which keeps blue meaning net flows everywhere; all bar and line axes start at zero; colour-blind-safe blue/grey pair with data labels, so colour is never the only cue; insight titles that state the finding rather than name the chart.

## Part A, item 4: Interaction plan

- **Slicers (Page 1):** `dim_date[year]` (list, single select, saved with **2024**) and `dim_advisor[region]` (list with checkboxes, multi-select, saved with **All**). Both filter every visual on the page.
- **Edited interactions:** the tier bar chart and the region bar chart **filter** each other instead of the default **highlight** (highlighting inside a 100% stacked bar is hard to read). Clicking a bar in either chart still filters the cards and the waterfall, so the headline numbers always match the selection. Neither slicer is excluded from any visual.
- **Drill-through:** right-click a client tier bar on Page 1 → **Drill through → Segment Detail**. Page 2's drill-through field is `dim_client[client_tier]` with **Keep all filters ON**, so the year and region selections carry over. A back button on Page 2 returns to Page 1.
- **Tooltips:** the tooltips on the waterfall and the two bar charts show Net Flows and Market Change in dollars, plus **Total Growth** on the bar charts (added after the design critique), so the dollar contribution behind each % is one hover away. The tier chart's subtitle tells the reader to right-click a tier to drill through.
- **Known limit:** a 100% stacked bar is only meaningful when both parts are positive. In 2024 they are; in a year with negative Market Change (2022: −$777.7M) the bar charts would mislead, so the report is saved with 2024 selected and the waterfall (which handles negatives) carries the story for other years.

## Part A, item 5: Prototypes with Claude

**Extract.** `scripts/00_make_extract.py` builds `data/growth_extract.csv` (75 rows, year × client tier × region) with pandas from the HW6 source CSVs; `data/README.md` labels `ending_aum` and `ending_aum_ly` as **balances** and `net_flows` and `market_change` as **flows**. Claude Code's review and my decisions are in `README.md`.

**Prompt.** I uploaded the CSV and its README to Claude Desktop and asked for at least three visual options, available in Power BI Desktop without custom visuals, for the 2024 split of AUM growth into net flows vs. market change at firm, tier and region level. It drew three prototypes (saved in `design/prototypes/`) and described a fourth (a matrix) in text.

**Comparison in Week 11 terms.** All four show the same data: one or two categorical dimensions (client tier, region) and two additive measures (net flows, market change) that sum to the year's AUM change.

| Option | File | Analysis type | Measures shown | Strength for the MD | Weakness for the MD |
|---|---|---|---|---|---|
| 1. Waterfall | `option1_waterfall.png` | Composition of a change (how Dec 2023 becomes Dec 2024) | 2 + start/end balances | Tells the whole story left to right: one small flows step, one large market step | Claude's version starts the y-axis at $10B and mixes a firm-level flows bar with tier-level market bars |
| 2. 100% stacked bar | `option2_100pct_stacked_bar.png` | Part-to-whole share, compared across categories | 2 (as % of growth) | Makes the one non-obvious finding jump out: Retail's growth is 52% new money, every other bar is under 7% | Hides size (Retail's $86M looks as big as UHNW's $1.58B) unless total labels are added, as Claude did |
| 3. Scatter (bubble) | `option3_scatter.png` | Relationship between two measures across 15 tier × region points | 2 + AUM as size | Shows tier and region at once; UHNW clusters high-and-left, Retail low-and-right | Has to be learned before it pays off; labels overlap; the axes differ about 30× in scale |
| 4. Matrix with conditional formatting | (text only) | Exact lookup | 2 + share | Every number is checkable; easiest to build | Hands the reader no conclusion; 15 dense cells to scan |

**Decision.** I will build:
- **A waterfall, but zero-based and showing only the change:** Net flows (+$77.5M) and Market change (+$2.01B) stepping up from $0 to the total 2024 change (+$2.08B). This keeps Option 1's story while following the Week 11 rule that bars start at zero, and it avoids Claude's truncated axis.
- **Two 100% stacked bar charts** (Option 2), one by client tier and one by region, each sorted by net-flow share and labelled with total growth in dollars so the size of each segment is not lost.
- The matrix (Option 4) is not on Page 1; exact figures are available in tooltips, and the scatter (Option 3) is rejected because this audience needs a conclusion in 10 seconds, not a chart to learn.

**What Claude got wrong.**
1. **Truncated axis on the waterfall.** The y-axis starts at $10B (Claude even labelled it). It makes Dec 2024 AUM look about five times taller than Dec 2023 when it is 19.6% higher, and it breaks the bars-from-zero principle.
2. **Inconsistent waterfall categories.** Net flows are shown as one firm-level bar while market change is split by tier, so the reader cannot compare flows and markets within a tier.
3. **Rounding error.** The Midwest total growth is labelled **$61M**; the extract gives $60.46M, which rounds to **$60M**. All other labels I checked match (e.g. UHNW market $1,572M, HNW $393M, Retail $41M, Retail flow share 52%).
4. **Its description contradicts its chart.** It says Retail and HNW dots "crowd near the bottom-left", but the scatter shows the Retail triangles furthest to the right (up to $16.2M of flows for Retail Northeast).

**What Claude got right.** It did **not** add balances across years: it used only 2024 for the split and treated Dec 2023 and Dec 2024 AUM as the start and end balances. It also carried the README caveat into its labels ("Market change (incl. fees, departures)").

## Part A, item 6: Claude-assisted formatting measure

**What it is.** `Page 1 Title`, a dynamic insight title. It rewrites the page title from the year and region slicers, so the headline is never stale: 2024 reads *"In 2024, markets drove 96% of AUM growth; net new money added $77.5M"*, and 2022 reads *"In 2022, markets cut AUM by $777.7M, more than offsetting $75.6M of net new money"*. It is shown as the text of a blank button (Button → Style → Text → fx → Field value).

**Prompt to Claude Desktop (summary).** I gave it the existing measures (`Net Flows`, `Market Change`, `Ending AUM`, `AUM YoY %`), the two slicers, and asked for a one-sentence title that takes the year from SELECTEDVALUE, shows Market Change as a share of total change and net flows in $M, mentions selected regions, and handles no year selected, 2020 (no prior year) and years where markets fell.

### Claude's draft

```DAX
Page 1 Title =
VAR SelYear     = SELECTEDVALUE ( dim_date[year] )
VAR NF          = COALESCE ( [Net Flows], 0 )
VAR MC          = [Market Change]
VAR TotalChange = NF + MC

-- Region wording: only when the region slicer actually narrows the data
VAR SelRegions  = COUNTROWS ( VALUES ( dim_advisor[region] ) )
VAR AllRegions  = COUNTROWS ( ALL ( dim_advisor[region] ) )
VAR RegionText  =
    IF (
        ISFILTERED ( dim_advisor[region] ) && SelRegions < AllRegions,
        IF (
            SelRegions = 1,
            " in " & SELECTEDVALUE ( dim_advisor[region] ),
            " in selected regions"
        )
    )

-- Number formatting helpers
VAR NF_Text = FORMAT ( ABS ( NF ) / 1e6, "$#,0.0" ) & "M"
VAR MC_Text = FORMAT ( ABS ( MC ) / 1e6, "$#,0.0" ) & "M"
VAR MktShare = DIVIDE ( MC, TotalChange )
VAR Lead = "In " & SelYear & RegionText & ", "

RETURN
SWITCH (
    TRUE (),
    ISBLANK ( SelYear ),
        "Select a single year to see where AUM growth came from",
    ISBLANK ( MC ),
        Lead & "net new money added " & NF_Text
            & "; market change is not available (no prior-year data)",
    MC < 0 && NF >= 0,
        Lead & "markets cut AUM by " & MC_Text & ", "
            & IF ( NF >= ABS ( MC ), "fully offset by ", "more than offsetting " )
            & NF_Text & " of net new money",
    MC < 0 && NF < 0,
        Lead & "AUM fell on both fronts: markets cut " & MC_Text
            & " and net outflows removed " & NF_Text,
    NF < 0,
        Lead & "markets added " & MC_Text
            & ", offsetting net outflows of " & NF_Text,
    Lead & "markets drove " & FORMAT ( MktShare, "0%" )
        & " of AUM growth; net new money added " & NF_Text
)
```

Claude also suggested placing it in a visual's Title (fx) or a Card (new), and, if `dim_advisor[region]` had a blank row, replacing `AllRegions` with a version that excludes blanks.

### My final DAX

```DAX
Page 1 Title =
VAR SelYear     = SELECTEDVALUE ( dim_date[year] )
VAR NF          = COALESCE ( [Net Flows], 0 )
VAR MC          = [Market Change]
VAR TotalChange = NF + MC
VAR SelRegions  = COUNTROWS ( VALUES ( dim_advisor[region] ) )
VAR AllRegions  = COUNTROWS ( ALL ( dim_advisor[region] ) )
VAR RegionText  =
    IF (
        ISFILTERED ( dim_advisor[region] ) && SelRegions < AllRegions,
        IF ( SelRegions = 1,
            " (" & SELECTEDVALUE ( dim_advisor[region] ) & ")",
            " (selected regions)" )
    )
VAR NF_Text    = FORMAT ( ABS ( NF ) / 1e6, "$#,0.0" ) & "M"
VAR MC_Text    = FORMAT ( ABS ( MC ) / 1e6, "$#,0.0" ) & "M"
VAR MktShare   = DIVIDE ( MC, TotalChange )
VAR TitleStart = "In " & SelYear & RegionText & ", "
RETURN
    SWITCH ( TRUE (),
        ISBLANK ( SelYear ),
            "Select a single year to see where AUM growth came from",
        ISBLANK ( MC ),
            TitleStart & "net new money added " & NF_Text
                & "; market change is not available (no prior-year data)",
        MC < 0 && NF >= 0,
            TitleStart & "markets cut AUM by " & MC_Text & ", "
                & IF ( NF >= ABS ( MC ), "fully offset by ", "more than offsetting " )
                & NF_Text & " of net new money",
        MC < 0 && NF < 0,
            TitleStart & "AUM fell on both fronts: markets cut " & MC_Text
                & " and net outflows removed " & NF_Text,
        NF < 0,
            TitleStart & "markets added " & MC_Text & ", offsetting net outflows of " & NF_Text,
        TitleStart & "markets drove " & FORMAT ( MktShare, "0%" )
            & " of AUM growth; net new money added " & NF_Text
    )
```

### What I changed and why

| # | Change | Why |
|---|---|---|
| 1 | Renamed the variable `Lead` to `TitleStart` | **Claude's draft did not compile.** Power BI rejected it with *"The syntax for 'Lead' is incorrect"*: my version of Power BI does not accept `Lead` as a variable name. Renaming it fixed the error. |
| 2 | Region wording `" in Northeast"` → `" (Northeast)"` | The draft produced *"In 2024 in Northeast, markets drove…"*, which reads awkwardly; the final reads *"In 2024 (Northeast), markets drove…"*. |
| 3 | Placed it as the text of a **blank button** (fx → Field value) instead of a Card or a visual title | Card visuals do not render on my Apporto Power BI (the same issue as HW6, where the professor approved one-value tables for KPIs). A blank button displays a measure as a page-level title. |
| 4 | **Rejected** Claude's suggested `AllRegions` fix for a blank region | I checked: every advisor has a region and every fact row's `advisor_id` exists in `dim_advisor`, so there is no blank region row and the original count is correct. |

**Claude claims I verified against `data/growth_extract.csv`:** 2024 market share of growth 96.28% → "96%" and net flows $77.5M ✓; 2022 share would be 110.8% (so a "share" is meaningless when the parts have opposite signs, which is why that year has its own wording) ✓; UHNW West in 2023 really has negative net flows (−$0.66M) ✓. I also tested the title in Power BI with 2022 selected.
