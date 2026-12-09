import pandas as pd
import plotly.express as px
import streamlit as st

import wildcat_data as wd

st.set_page_config(page_title="Wildcat Capital — KPI Overview", layout="wide")

# Light-blue background: a soft fade from pale blue at the top to white at the bottom.
st.markdown(
    """
    <style>
    [data-testid="stApp"] {
        background: linear-gradient(180deg, #DCEEFF 0%, #EEF6FF 45%, #FFFFFF 100%);
        background-attachment: fixed;
    }
    [data-testid="stHeader"] {
        background: transparent;
    }
    [data-testid="stSidebar"] {
        background-color: #E3F0FD;
    }
    </style>
    """,
    unsafe_allow_html=True,
)
st.title("Wildcat Capital — KPI Overview")


@st.cache_data
def get_monthly():
    """Read the CSVs and build the monthly table once; Streamlit reuses the result."""
    return wd.build_monthly(wd.load_tables())


def pct_change(current, previous, previous_year):
    """Percent change as text like '+12.3% vs 2023', or None if there is no base."""
    if previous == 0:
        return None
    change = (current - previous) / abs(previous) * 100
    return f"{change:+.1f}% vs {previous_year}"


monthly = get_monthly()

# ---- Sidebar filters -------------------------------------------------------
all_years = sorted(monthly["year"].unique())
all_tiers = sorted(monthly["client_tier"].unique())
all_regions = sorted(monthly["region"].unique())

st.sidebar.header("Filters")
year = st.sidebar.slider(
    "Year",
    min_value=int(all_years[0]),
    max_value=int(all_years[-1]),
    value=int(all_years[-1]),
    step=1,
)
tiers = st.sidebar.multiselect("Client tier", all_tiers, default=all_tiers)
regions = st.sidebar.multiselect("Region", all_regions, default=all_regions)

st.caption(
    f"Showing: Year {year} · "
    f"Tiers: {', '.join(tiers) or 'none'} · "
    f"Regions: {', '.join(regions) or 'none'}"
)

# ---- Apply the filters in ONE place -----------------------------------------
filtered = monthly[monthly["client_tier"].isin(tiers) & monthly["region"].isin(regions)]

current = filtered[filtered["year"] == year]
previous_year = year - 1
previous = filtered[filtered["year"] == previous_year]

if current.empty:
    st.warning("No data for this selection. Pick at least one client tier and one region.")
    st.stop()

# ---- KPI cards ---------------------------------------------------------------
has_previous = not previous.empty

aum_now, fees_now, flows_now = wd.ending_aum(current), wd.total_fees(current), wd.net_flows(current)
rate_now = wd.effective_fee_rate_bps(current)

if has_previous:
    aum_delta = pct_change(aum_now, wd.ending_aum(previous), previous_year)
    fees_delta = pct_change(fees_now, wd.total_fees(previous), previous_year)
    flows_delta = pct_change(flows_now, wd.net_flows(previous), previous_year)
else:
    aum_delta = fees_delta = flows_delta = None

col1, col2, col3, col4 = st.columns(4)
col1.metric(f"Ending AUM ({year})", wd.money(aum_now), aum_delta, border=True)
col2.metric(f"Total Fees ({year})", wd.money(fees_now), fees_delta, border=True)
col3.metric(f"Net Flows ({year})", wd.money(flows_now), flows_delta, border=True)
col4.metric(f"Effective Fee Rate ({year})", f"{rate_now:.1f} bps", border=True)

# ---- Tabs --------------------------------------------------------------------
BLUE, GREY = "#118DFF", "#C8C8C8"

tab_trend, tab_tier, tab_advisors = st.tabs(["Trend", "Fees by tier", "Top advisors"])

# Trend: all years, selected tiers and regions.
with tab_trend:
    # Add AUM across tiers and advisors within each month only.
    aum_by_month = filtered.groupby("month", as_index=False)["ending_aum"].sum()
    aum_by_month["aum_billions"] = aum_by_month["ending_aum"] / 1e9

    fig = px.line(
        aum_by_month,
        x="month",
        y="aum_billions",
        markers=True,
        title="Ending AUM by Month",
        labels={"month": "Month", "aum_billions": "Ending AUM"},
    )
    fig.update_yaxes(rangemode="tozero", tickprefix="$", ticksuffix="B", tickformat=".1f")
    fig.update_traces(hovertemplate="%{x|%b %Y}<br>Ending AUM: $%{y:.2f}B<extra></extra>")

    st.plotly_chart(fig, width="stretch")

# Fees by tier: selected year.
with tab_tier:
    tier_rows = []
    for tier, group in current.groupby("client_tier"):
        tier_rows.append({"client_tier": tier, "fees": wd.total_fees(group)})
    fees_by_tier = pd.DataFrame(tier_rows).sort_values("fees", ascending=False)

    top_tier = fees_by_tier["client_tier"].iloc[0]
    fees_by_tier["highlight"] = fees_by_tier["client_tier"].eq(top_tier).map(
        {True: "top", False: "other"}
    )

    fig = px.bar(
        fees_by_tier,
        x="fees",
        y="client_tier",
        orientation="h",
        color="highlight",
        color_discrete_map={"top": BLUE, "other": GREY},
        title=f"{top_tier} generates the most fees in {year}",
        labels={"fees": "Total fees", "client_tier": "Client tier"},
    )
    fig.update_layout(showlegend=False)
    fig.update_yaxes(categoryorder="total ascending")  # largest bar on top
    fig.update_xaxes(tickprefix="$", tickformat="~s")
    fig.update_traces(hovertemplate="%{y}: $%{x:,.0f}<extra></extra>")

    st.plotly_chart(fig, width="stretch")

# Top advisors: 10 advisors with the most fees in the selected year.
with tab_advisors:
    advisor_rows = []
    for (advisor, region), group in current.groupby(["advisor", "region"]):
        advisor_rows.append({
            "advisor": advisor,
            "region": region,
            "fees": wd.total_fees(group),
            "fee_rate_bps": wd.effective_fee_rate_bps(group),
        })
    top_advisors = (
        pd.DataFrame(advisor_rows)
        .sort_values("fees", ascending=False)
        .head(10)
        .reset_index(drop=True)
    )

    fig = px.bar(
        top_advisors,
        x="fees",
        y="advisor",
        orientation="h",
        color_discrete_sequence=[BLUE],
        title=f"Top {len(top_advisors)} advisors by fees in {year}",
        labels={"fees": "Total fees", "advisor": "Advisor"},
    )
    fig.update_yaxes(categoryorder="total ascending")  # largest bar on top
    fig.update_xaxes(tickprefix="$", tickformat="~s")
    fig.update_traces(hovertemplate="%{y}: $%{x:,.0f}<extra></extra>")

    st.plotly_chart(fig, width="stretch")

    st.dataframe(
        top_advisors,
        column_config={
            "advisor": st.column_config.TextColumn("Advisor"),
            "region": st.column_config.TextColumn("Region"),
            "fees": st.column_config.NumberColumn("Fees", format="dollar"),
            "fee_rate_bps": st.column_config.NumberColumn("Fee rate (bps)", format="%.1f"),
        },
        hide_index=True,
        width="stretch",
    )

    st.download_button(
        "Download table as CSV",
        data=top_advisors.round({"fees": 2, "fee_rate_bps": 1}).to_csv(index=False),
        file_name=f"top_advisors_{year}.csv",
        mime="text/csv",
        on_click="ignore",
    )
