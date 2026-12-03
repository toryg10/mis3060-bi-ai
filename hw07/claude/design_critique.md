# Part E: Design critique with Claude

**How I asked.** I gave Claude Desktop a screenshot of each page (Page 1 with 2024 selected; Page 2 after a drill-through on Retail, 2024), the audience (Wildcat's managing director: knows the business, under a minute per page, does not build reports) and the business question, and asked for a critique against the Week 11 checklist (chart type, sorting, one accent colour, bars from zero, accessible colour and contrast, insight titles, decluttering, layout and reading order, the 10-second test), at least six specific suggestions, and its top three changes.

**Claude's top three:** (1) show each tier's and region's *dollar* contribution, not only the share; (2) one colour rule plus decluttered labels across Page 1; (3) rebuild Page 2 around the drill-through question.

## Suggestions and decisions

| # | Visual | Claude's suggestion (summary) | Decision | Reason |
|---|---|---|---|---|
| 1 | Page 1 tier and region charts | A 100% stacked bar hides *how much* each segment contributed; switch to a stacked bar in dollars sorted by total growth | **Adapt** | The first half of the question (markets or new money?) is a share question, and in a dollar bar Retail's $44.2M of flows would be invisible next to UHNW's $1.57bn of market change. I kept the 100% bars and added **Total Growth** (Net Flows + Market Change) to their tooltips so the dollar contribution is one hover away. Claude's own rough figures were right: Retail is 4.2% of AUM, grew about $86M, and its $44.2M of flows is more than half of the firm's $77.5M. |
| 2 | Page 1 waterfall | The waterfall colours Market change blue, but blue means Net flows on the bar charts; use one rule everywhere | **Adapt** | Correct, and an inconsistency I had accepted. A Power BI waterfall can only colour by increase / decrease / total, so I cannot make just the Net flows step blue. I changed **Increase to the same grey** as the bar charts and Total to dark grey, so blue now appears only where it means net flows. |
| 3 | Page 1 waterfall | It repeats the KPI cards and takes the most space; drop the duplicate cards or remove the axis and gridlines | **Adapt** | The waterfall is the required "flows vs. market" visual and shows the *composition* the cards cannot, so it stays. I removed its y-axis and gridlines, since the data labels already carry the values. I kept $M labels on the waterfall: in $bn, net flows would read "$0.08bn". |
| 4 | Page 1 bar-chart labels | Two-decimal % labels; white text on light grey is unreadable and white on blue is about 3:1 (below WCAG 4.5:1); remove the redundant axis and gridlines | **Accept** | I checked the contrast: Power BI's default blue #118DFF against white is about 3.4:1. Labels now use **whole percentages** and **dark text**, and the 0–100% axis and gridlines are off. *(This is the before/after change below.)* |
| 5 | Page 1 caveat note | The headline says "markets drove 96%" but the note says market change includes $400M of departures, a **2023** figure on a 2024 page; give the 2024 figure and tone the box down | **Accept** | Good catch. I checked the data: **no clients left in 2024** (all 175 departures were in 2023), so 2024 Market Change contains no departure effect. The note now says so, which strengthens the headline instead of undermining it, and the box is light grey instead of bright yellow. |
| 6 | Page 1 slicers and titles | The year slicer shows a "--" (blank) year; if the MD clicks 2023, every title that says "2024" becomes wrong; make titles dynamic | **Adapt** | The blank year is real (`dim_client[client_since]` has join dates before 2020, outside `dim_date`): I filtered it out of the slicer. But the claim about titles is **wrong** (see below): the page title and the waterfall title are already dynamic DAX measures. The two bar-chart subtitles did hard-code "2024", so I removed the year from them. |
| 7 | Page 1 tier chart title | "Retail is the only tier where new money drives growth" overstates a 52/48 split | **Accept** | Fair: 51.58% is "about half". New title: *"About half of Retail's growth came from new money; under 7% for HNW and UHNW"*. |
| 8 | Page 1 | Nothing tells the MD that a tier can be drilled into | **Accept** | Added *"Right-click a tier to drill through"* to the tier chart's subtitle. |
| 9 | Page 2 title | "Retail clients, 2024: segment detail" is a label, and may be hard-coded; make it an insight | **Reject** | The handout specifies a subtitle that names the segment and year with SELECTEDVALUE, and it is already dynamic (`Page 2 Subtitle`); it changes to HNW or UHNW on drill-through, so the "hard-coded" worry does not apply. |
| 10 | Page 2 line chart | Show Retail's net flows vs. market change by month instead; a line does not need a zero baseline | **Reject** | The handout requires an AUM trend for the segment. I keep the $0 baseline on purpose: it shows Retail grew about 18% in the year without exaggerating the slope, consistent with the bars-from-zero rule on Page 1. |
| 11 | Page 2 top 10 table | Rank by 2024 net flows instead of ending AUM; one "Client" column; $1.08M instead of cents | **Reject** | The handout specifies the top 10 clients **by Ending AUM** (it is a concentration-risk view). Exact values are kept because this table is used to check the reconciliation. |
| 12 | Page 2 KPI cards | 82.81 bps → 83 bps; add "vs. 2023" or "vs. firm" comparisons; name the alpha benchmark; a stray sort arrow under "Avg AUM per Client" | **Reject** | The cards are exactly the five the handout lists, at the precision I reconciled (Fee Yield 82.81 matches pandas to 4 decimals). Comparisons would add five more measures to a page whose job is segment detail. The sort arrow is the table visual's sort indicator (the KPI tiles are one-value tables because Card visuals do not render on Apporto) and does not change any number. |

**Count:** 12 suggestions; 4 accepted, 4 adapted, 4 rejected.

## One claim Claude made about my page that was wrong

> *"If the MD clicks 2023, every title that says '2024' becomes wrong … make the titles dynamic in DAX (e.g. `"In " & SELECTEDVALUE(dim_date[year]) & ", ..."`)."*

This is wrong for the two titles that matter most. The page title is the measure `Page 1 Title` and the waterfall title is the measure `Waterfall Title`, both already built on `SELECTEDVALUE(dim_date[year])`; selecting 2022, for example, changes the page title to *"In 2022, markets cut AUM by $777.7M, more than offsetting $75.6M of net new money"*. From a static screenshot Claude could not tell which titles are measures, so it assumed they were typed. (It made the same assumption about the Page 2 subtitle in suggestion 9.) Only the two bar-chart subtitles hard-coded the year, and those I fixed.

## Before / after (suggestion 4, with 2, 5, 6 and 7)

**Before:** two-decimal white labels on grey and blue bars, blue Market change bar in the waterfall, bright yellow note citing a 2023 figure, a blank "--" year in the slicer.

![Before](before.png)

**After:** whole-percentage dark labels and no redundant axes on the bar charts, grey growth steps in the waterfall so blue only means net flows, a light grey note with the 2024 fact, no blank year.

![After](after.png)
