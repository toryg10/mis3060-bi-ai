"""Advisor Explorer: extends the Power BI report down to each advisor.

Scorecard of all advisors (Ending AUM, clients, fee rate, gap vs. firm,
flag) and a drill into one advisor: KPIs, AUM trend and top 10 clients.
"""

import plotly.graph_objects as go
import streamlit as st

from app_pages.common import (ACCENT, change_title, filter_caption, filtered_monthly,
                              filtered_snapshots, label_metric, scale, stop_if_empty, style,
                              year_trend)
from wildcat import metrics as m

year = st.session_state["year"]
filter_caption()

m_all, m_year = filtered_monthly()
stop_if_empty(m_year)

firm_rate = m.effective_fee_rate_bps(m_year)
card = m.advisor_scorecard(m_year)
stop_if_empty(card)

n_above = int((card["flag"] == "Above firm").sum())
n_below = int((card["flag"] == "Below firm").sum())
th = f"{m.FLAG_BPS:.0f} bps"
if n_above + n_below == 0:
    who = "The one advisor shown charges" if len(card) == 1 else f"All {len(card)} advisors charge"
    st.title(f"{who} within {th} of the firm's fee rate in {year}")
else:
    st.title(f"{year}: {n_above} advisor{'s' if n_above != 1 else ''} above the firm's fee rate, "
             f"{n_below} below (by more than {th})")

c1, c2, c3 = st.columns(3)
c1.metric("Firm effective fee rate", m.bps(firm_rate), border=True,
          help="Fees x 12 x 10,000 / fee basis, for the current filters.")
c2.metric("Advisors shown", f"{len(card)}", border=True)
c3.metric("Flagged (above or below)", f"{n_above + n_below}", border=True,
          help=f"Gap vs. firm more than {m.FLAG_BPS:.0f} bps either way.")

# ---------------------------------------------------------------------------
# Scorecard
# ---------------------------------------------------------------------------
st.subheader("Advisor scorecard")
st.caption(f"Sorted by Ending AUM. Gap vs. firm = advisor fee rate - firm fee rate "
           f"({m.bps(firm_rate)}). Flag: more than {m.FLAG_BPS:.0f} bps above or below the firm.")
table = card.assign(ending_aum_m=card["ending_aum"] / 1e6)
st.dataframe(
    table[["advisor", "region", "ending_aum_m", "clients", "fee_rate_bps", "gap_vs_firm_bps", "flag"]],
    hide_index=True,
    width="stretch",
    column_config={
        "advisor": st.column_config.TextColumn("Advisor"),
        "region": st.column_config.TextColumn("Region"),
        "ending_aum_m": st.column_config.ProgressColumn(
            "Ending AUM ($M)", format="$%.1fM", min_value=0,
            max_value=float(table["ending_aum_m"].max())),
        "clients": st.column_config.NumberColumn("Clients", format="%d"),
        "fee_rate_bps": st.column_config.NumberColumn("Fee rate (bps)", format="%.2f"),
        "gap_vs_firm_bps": st.column_config.NumberColumn("Gap vs. firm (bps)", format="%+.2f"),
        "flag": st.column_config.TextColumn("Flag"),
    },
)

# ---------------------------------------------------------------------------
# Drill into one advisor
# ---------------------------------------------------------------------------
st.divider()
st.header("Advisor detail")
names = card.sort_values("advisor")["advisor"].tolist()
default = card.iloc[0]["advisor"]                    # largest book
# Start on the largest book; reset if the filters removed the last pick.
if st.session_state.get("advisor_pick") not in names:
    st.session_state["advisor_pick"] = default
pick = st.selectbox("Drill into an advisor", names, key="advisor_pick")

row = card[card["advisor"] == pick].iloc[0]
adv_all = m_all[m_all["advisor_id"] == row["advisor_id"]]
adv_year = adv_all[adv_all["year"] == year]
stop_if_empty(adv_year, f"No data for {pick} with these filters.")
g = m.growth_split(adv_all, year)

st.subheader(f"{pick} ({row['region']}): fee rate {row['gap_vs_firm_bps']:+.2f} bps vs. firm, "
             f"flag: {row['flag'].lower()}")
k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Ending AUM", m.money(g["ending_aum"]),
          delta=None if g["aum_yoy_pct"] != g["aum_yoy_pct"] else f"{m.pct(g['aum_yoy_pct'])} YoY",
          border=True)
k2.metric("Ending Clients", f"{m.ending_clients(adv_year):,}", border=True)
k3.metric("Fee rate", m.bps(row["fee_rate_bps"]),
          delta=f"{row['gap_vs_firm_bps']:+.2f} bps vs. firm", delta_color="off", border=True)
k4.metric("Net Flows", m.money(g["net_flows"]), border=True)
alpha = m.weighted_alpha(adv_year)
label_metric(k5, "AUM-Weighted Alpha", m.pct(alpha), m.alpha_signal(alpha),
             border=True, help="Suspect returns excluded. Outperforming >= +2%, Lagging <= -2%.")

left, right = st.columns([3, 2])
with left:
    tr, change, start_label = year_trend(adv_all, year)
    div, suffix = scale(tr["ending_aum"])
    fig = go.Figure(go.Scatter(
        x=tr["month"], y=tr["ending_aum"] / div, mode="lines",
        line=dict(color=ACCENT, width=3),
        customdata=tr["ending_aum"].map(m.money),
        hovertemplate="%{x|%b %Y}: %{customdata}<extra></extra>",
    ))
    fig.update_yaxes(tickprefix="$", ticksuffix=suffix, rangemode="tozero")
    style(fig, change_title(f"{pick}'s book", change, start_label, year),
          f"Ending AUM by month, ${suffix} (axis starts at $0)")
    st.plotly_chart(fig, width="stretch")

with right:
    snaps = filtered_snapshots()
    top = m.top_clients(snaps[snaps["advisor_id"] == row["advisor_id"]], 10)
    stop_if_empty(top, f"No clients for {pick} with these filters.")
    st.markdown(f"**Top 10 clients of {pick} by Ending AUM**")
    st.dataframe(
        top[["client_name", "client_tier", "aum"]],
        hide_index=True,
        width="stretch",
        column_config={
            "client_name": st.column_config.TextColumn("Client"),
            "client_tier": st.column_config.TextColumn("Tier"),
            "aum": st.column_config.ProgressColumn(
                "Ending AUM", format="dollar", min_value=0,
                max_value=float(top["aum"].max()) if len(top) else 1.0),
        },
    )
