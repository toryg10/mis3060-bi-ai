"""Growth Overview: rebuilds my Assignment 7 Power BI report.

Top: Power BI page 1 (Growth Drivers): KPI cards, waterfall, split by tier
and region, plus an AUM trend.
Bottom: Power BI page 2 (Segment Detail drill-through) as a tier selectbox.
"""

import math

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from app_pages.common import (ACCENT, DARK_GREY, GREY, change_title, filter_caption,
                              filtered_monthly, filtered_snapshots, label_metric, scale,
                              stop_if_empty, style, year_trend)
from wildcat import metrics as m

year, tiers, regions = st.session_state["year"], st.session_state["tiers"], st.session_state["regions"]
filter_caption()

m_all, m_year = filtered_monthly()
stop_if_empty(m_year)

g = m.growth_split(m_all, year)
end, ly, nf, mc = g["ending_aum"], g["ending_aum_ly"], g["net_flows"], g["market_change"]
no_prior = math.isnan(ly)
total = end - ly

# ---------------------------------------------------------------------------
# Insight title (same wording rules as my Power BI "Page 1 Title" measure)
# ---------------------------------------------------------------------------
if no_prior:
    title = f"In {year}, AUM ended at {m.money(end)}; {year} is the first year of data, so growth can't be split"
elif mc >= 0 and nf >= 0 and total > 0:
    title = f"In {year}, markets drove {mc / total:.0%} of AUM growth; net new money added {m.money(nf)}"
elif mc < 0 and total < 0:
    title = f"In {year}, markets cut AUM by {m.money(-mc)}, more than offsetting {m.money(nf)} of net new money"
else:
    title = f"In {year}, AUM changed by {m.money(total)}: {m.money(nf)} from net flows and {m.money(mc)} from markets"
st.title(title)

# ---------------------------------------------------------------------------
# KPI cards
# ---------------------------------------------------------------------------
c1, c2, c3, c4 = st.columns(4)
c1.metric("Ending AUM", m.money(end),
          delta=None if no_prior else f"{m.pct(g['aum_yoy_pct'])} YoY", border=True,
          help="AUM in the last month of the year (a balance: never summed across months).")
c2.metric("Net Flows", m.money(nf), border=True,
          help="Deposits minus withdrawals over the year.")
c3.metric("Market Change", m.money(mc), border=True,
          help="(Ending AUM - Ending AUM last year) - Net Flows. Includes returns, fees and departures.")
c4.metric("Organic Growth Rate", m.pct(g["organic_growth"]), border=True,
          help="Net Flows / Ending AUM last year.")

if no_prior:
    st.info(f"{year} is the first year in the data, so there is no prior-year balance. "
            "Market Change, AUM YoY % and Organic Growth are shown as n/a, and the growth "
            "charts are skipped. Pick a later year to see the split.", icon=":material/info:")


def segment_split(column):
    """Net flows and market change per value of column (client_tier or region)."""
    rows = []
    for value, seg in m_all.groupby(column):
        if seg[seg["year"] == year].empty:
            continue
        s = m.growth_split(seg, year)
        rows.append({column: value, "net_flows": s["net_flows"],
                     "market_change": s["market_change"],
                     "total": s["net_flows"] + s["market_change"]})
    return pd.DataFrame(rows)


def split_chart(df, column, label):
    """100% stacked bar (flow share vs. market share), sorted by flow share.

    If any part is negative (e.g. 2022), a 100% bar would mislead, so the
    chart switches to dollar bars that can go below zero.
    """
    all_positive = (df[["net_flows", "market_change"]] >= 0).all().all()
    fig = go.Figure()
    if all_positive:
        df = df.assign(flow_share=df["net_flows"] / df["total"],
                       market_share=df["market_change"] / df["total"])
        df = df.sort_values("flow_share")          # largest flow share ends up on top
        hover = ("%{y}<br>Net flows: %{customdata[0]}<br>Market change: %{customdata[1]}"
                 "<br>Total growth: %{customdata[2]}<extra></extra>")
        custom = list(zip(df["net_flows"].map(m.money), df["market_change"].map(m.money),
                          df["total"].map(m.money)))
        fig.add_bar(y=df[column], x=df["flow_share"], name="Net flows", orientation="h",
                    marker_color=ACCENT, text=df["flow_share"].map(lambda v: f"{v:.0%}"),
                    textposition="inside", customdata=custom, hovertemplate=hover)
        fig.add_bar(y=df[column], x=df["market_share"], name="Market change", orientation="h",
                    marker_color=GREY, text=df["market_share"].map(lambda v: f"{v:.0%}"),
                    textposition="inside", customdata=custom, hovertemplate=hover)
        fig.update_layout(barmode="stack")
        fig.update_xaxes(tickformat=".0%", range=[0, 1])
        top = df.iloc[-1]
        title = f"{top[column]} has the largest share of growth from new money ({top['flow_share']:.0%})"
        subtitle = f"Share of {year} AUM growth by {label}: net flows (blue) vs. market change (grey)"
    else:
        div, suffix = scale(pd.concat([df["net_flows"], df["market_change"]]))
        df = df.sort_values("total")
        fig.add_bar(y=df[column], x=df["net_flows"] / div, name="Net flows", orientation="h",
                    marker_color=ACCENT)
        fig.add_bar(y=df[column], x=df["market_change"] / div, name="Market change",
                    orientation="h", marker_color=GREY)
        fig.update_layout(barmode="relative")
        fig.update_xaxes(tickprefix="$", ticksuffix=suffix, zeroline=True,
                         zerolinecolor=DARK_GREY)
        negatives = [name for name, col in [("markets", "market_change"), ("net flows", "net_flows")]
                     if (df[col] < 0).any()]
        title = (f"{' and '.join(negatives).capitalize()} went negative for at least one {label} "
                 f"in {year}: shown in dollars, not shares")
        subtitle = f"{year} net flows (blue) and market change (grey) by {label}, ${suffix}"
    fig.update_yaxes(title=None)
    return style(fig, title, subtitle, height=320)


if not no_prior:
    left, right = st.columns([2, 3])

    # Waterfall: net flows + market change = total change, from $0 ---------------
    with left:
        div, suffix = scale([nf, mc, total])
        wf = go.Figure(go.Waterfall(
            x=["Net flows", "Market change", "Total change"],
            measure=["relative", "relative", "total"],
            y=[nf / div, mc / div, 0],
            text=[m.money(nf), m.money(mc), m.money(total)],
            textposition="outside",
            increasing=dict(marker=dict(color=GREY)),
            decreasing=dict(marker=dict(color=GREY)),
            totals=dict(marker=dict(color=DARK_GREY)),
            connector=dict(line=dict(color="#D0D4D8")),
            hovertemplate="%{x}: %{text}<extra></extra>",
        ))
        wf.update_yaxes(tickprefix="$", ticksuffix=suffix, rangemode="tozero")
        share_mkt = f", {mc / total:.0%} from markets" if total > 0 and mc >= 0 else ""
        style(wf, f"{year} AUM growth: {m.money(total)}{share_mkt}",
              "Growth from net new money vs. markets, starting at $0", height=420)
        wf.update_layout(showlegend=False)
        st.plotly_chart(wf, width="stretch")
        st.caption("**About Market Change:** the part of the year's AUM change not explained by "
                   "net flows (deposits minus withdrawals). It includes investment returns and "
                   "advisory fees, and would also include clients who leave without a recorded "
                   "withdrawal. See the About page.")

    # Split by client tier and by region --------------------------------------
    with right:
        by_tier = segment_split("client_tier")
        by_region = segment_split("region")
        st.plotly_chart(split_chart(by_tier, "client_tier", "client tier"), width="stretch")
        st.plotly_chart(split_chart(by_region, "region", "region"), width="stretch")

# ---------------------------------------------------------------------------
# AUM trend
# ---------------------------------------------------------------------------
trend = m_all.groupby("month", as_index=False)["ending_aum"].sum()
trend = trend[trend["month"].dt.year.isin([year - 1, year])]
# Start the line at December of the prior year, so it shows the whole year's change.
trend = trend[trend["month"] >= pd.Timestamp(year - 1, 12, 1)]
div, suffix = scale(trend["ending_aum"])
fig = go.Figure(go.Scatter(
    x=trend["month"], y=trend["ending_aum"] / div, mode="lines+markers",
    line=dict(color=ACCENT, width=3),
    customdata=trend["ending_aum"].map(m.money),
    hovertemplate="%{x|%b %Y}: %{customdata}<extra></extra>",
))
fig.update_yaxes(tickprefix="$", ticksuffix=suffix, rangemode="tozero")
fig.update_xaxes(dtick="M1", tickformat="%b %Y")
start_val, end_val = trend["ending_aum"].iloc[0], trend["ending_aum"].iloc[-1]
if no_prior:
    trend_title = f"AUM ended {year} at {m.money(end_val)}"
else:
    trend_title = f"AUM went from {m.money(start_val)} to {m.money(end_val)} in {year}"
st.plotly_chart(style(fig, trend_title, f"Ending AUM by month, ${suffix} (axis starts at $0)"),
                width="stretch")

# ---------------------------------------------------------------------------
# Segment detail (Power BI page 2, drill-through) as a tier selectbox
# ---------------------------------------------------------------------------
st.divider()
st.header("Segment detail")
st.caption("Replaces my Power BI drill-through: pick a tier. The year and region filters still apply.")

tier_options = [t for t in ["Retail", "HNW", "UHNW"] if t in tiers]
# Default to Retail (as in my Power BI drill-through); reset if the tier filter removed it.
if st.session_state.get("seg_tier") not in tier_options:
    st.session_state["seg_tier"] = tier_options[0]
seg_tier = st.selectbox("Drill into a client tier", tier_options, key="seg_tier")

seg_all = m_all[m_all["client_tier"] == seg_tier]
seg_year = seg_all[seg_all["year"] == year]
stop_if_empty(seg_year, f"No {seg_tier} data for these filters.")

alpha = m.weighted_alpha(seg_year)
signal = m.alpha_signal(alpha)
st.subheader(f"{seg_tier} clients, {year}: alpha signal is {signal.lower()}")

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Ending AUM", m.money(m.ending_aum(seg_year)), border=True)
k2.metric("Ending Clients", f"{m.ending_clients(seg_year):,}", border=True)
k3.metric("Avg AUM per Client", m.money(m.avg_aum_per_client(seg_year)), border=True)
k4.metric("Fee Yield", m.bps(m.fee_yield_bps(seg_year)), border=True,
          help="Fees x 12 x 10,000 / sum of monthly AUM.")
label_metric(k5, "AUM-Weighted Alpha", m.pct(alpha), signal, border=True,
             help="Last month, weighted by AUM, suspect returns excluded. "
               "Outperforming >= +2%, Lagging <= -2%.")

left, right = st.columns([1, 1])
with left:
    seg_trend, change, start_label = year_trend(seg_all, year)
    div, suffix = scale(seg_trend["ending_aum"])
    fig = go.Figure(go.Scatter(
        x=seg_trend["month"], y=seg_trend["ending_aum"] / div, mode="lines",
        line=dict(color=ACCENT, width=3),
        customdata=seg_trend["ending_aum"].map(m.money),
        hovertemplate="%{x|%b %Y}: %{customdata}<extra></extra>",
    ))
    fig.update_yaxes(tickprefix="$", ticksuffix=suffix, rangemode="tozero")
    style(fig, change_title(f"{seg_tier} AUM", change, start_label, year),
          f"{seg_tier} Ending AUM by month, ${suffix} (axis starts at $0)")
    st.plotly_chart(fig, width="stretch")

with right:
    snaps = filtered_snapshots()
    top = m.top_clients(snaps[snaps["client_tier"] == seg_tier], 10)
    stop_if_empty(top, f"No {seg_tier} clients for these filters.")
    st.markdown(f"**Top 10 {seg_tier} clients by Ending AUM**")
    st.dataframe(
        top[["client_id", "client_name", "region", "aum"]],
        hide_index=True,
        width="stretch",
        column_config={
            "client_id": st.column_config.NumberColumn("Client ID", format="%d"),
            "client_name": st.column_config.TextColumn("Client"),
            "region": st.column_config.TextColumn("Region"),
            "aum": st.column_config.ProgressColumn(
                "Ending AUM", format="dollar", min_value=0,
                max_value=float(top["aum"].max()) if len(top) else 1.0),
        },
    )
    st.caption(f"Top 10 total: {m.money(top['aum'].sum())}")
