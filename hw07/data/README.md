# `growth_extract.csv`

Built by `scripts/00_make_extract.py` with pandas from the eight "Wildcat Capital Clean" CSVs in `../hw06/data/` (not from Power BI).

**Grain:** one row per **year × client tier × region**: 5 years (2020–2024) × 3 tiers (HNW, Retail, UHNW) × 5 regions (Mid-Atlantic, Midwest, Northeast, Southeast, West) = **75 rows**. Every combination exists in every year.

## Columns

| Column | Type | Meaning | Can it be added across years? |
|---|---|---|---|
| `year` | key | Calendar year | n/a |
| `client_tier` | key | `dim_client[client_tier]` of the client | n/a |
| `region` | key | `dim_advisor[region]` of the advisor on each fact row (the same relationship as the Power BI model) | n/a |
| `ending_aum` | **balance** | AUM on the year's December snapshot (dated `YYYY-12-01`; snapshots fall on the 1st of the month) | **No.** It is a point-in-time snapshot. It can be added across tiers and regions **within one year** only. |
| `ending_aum_ly` | **balance** | The same December balance one year earlier, for the same tier and region. **Blank for 2020** (no 2019 data). | **No**, for the same reason. |
| `net_flows` | **flow** | Deposits minus withdrawals, summed over the calendar year (same definition as the `Net Flows` measure). Advisory fees, buys, sells and dividends are not flows. | **Yes.** It is summed over the year, so years can be added. |
| `market_change` | **flow** | `ending_aum − ending_aum_ly − net_flows`: the part of the year's AUM change not explained by net new money. **Blank for 2020.** | **Yes**, it is a change over one year. Adding years gives the cumulative change over those years. |

## Caveats

- **`market_change` is not pure investment return.** It also absorbs advisory fees (a `fact_transactions` type that is not a flow), other cash effects, and the timing of flows during the year.
- **Departing clients are counted as market loss.** A client who leaves drops out of the December snapshot without a matching Withdrawal record. 175 clients holding **$400.4M** in December 2022 had no December 2023 snapshot, so 2023 `market_change` is understated by about $400M. The Power BI `Market Change` measure behaves the same way.
- **Do not add `ending_aum` or `ending_aum_ly` across years.** For example, summing `ending_aum` over 2020–2024 gives about $50.8B for a firm that manages $12.7B.
