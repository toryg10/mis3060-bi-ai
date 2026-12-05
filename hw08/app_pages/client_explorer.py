"""Client Explorer: extends the Power BI report down to each client.

Page filters (risk profile, AUM range, exclude suspect returns), a client
list with a CSV download, and one client's return vs. its benchmark.
"""

import plotly.graph_objects as go
import streamlit as st

from app_pages.common import (ACCENT, GREY, filter_caption, filtered_snapshots, label_metric,
                              stop_if_empty, style)
from wildcat import metrics as m

year = st.session_state["year"]
filter_caption()

snaps = filtered_snapshots()
stop_if_empty(snaps)

# One row per client in the LAST month of the selection, the same month
# "Ending AUM" uses everywhere else. Clients who left earlier in the year
# have no balance at year end, so they are not listed (2023: 162 clients).
last_month = snaps["month"].max()
last = snaps[snaps["month"] == last_month]
departed = len(set(snaps["client_id"]) - set(last["client_id"]))
# A client is "suspect" if any of their monthly returns this year is flagged.
suspect_ids = set(snaps.loc[snaps["is_return_suspect"] == 1, "client_id"])
clients = last.assign(has_suspect=last["client_id"].isin(suspect_ids))

# ---------------------------------------------------------------------------
# Page filters
# ---------------------------------------------------------------------------
with st.container(border=True):
    f1, f2, f3 = st.columns([2, 3, 2])
    risk_options = sorted(clients["risk_profile"].unique())
    risk = f1.multiselect("Risk profile", risk_options, default=risk_options, key="risk")
    lo_k = int(clients["aum"].min() // 1000)
    hi_k = int(clients["aum"].max() // 1000) + 1
    # Reset the range if a sidebar change moved the min/max past the last choice.
    saved = st.session_state.get("aum_range")
    if not saved or saved[0] < lo_k or saved[1] > hi_k:
        st.session_state["aum_range"] = (lo_k, hi_k)
    aum_range = f2.slider("Ending AUM range ($K)", lo_k, hi_k, step=10, format="$%dK",
                          key="aum_range")
    exclude = f3.checkbox("Exclude suspect returns", value=True, key="exclude_suspect",
                          help="Drop clients with any month flagged is_return_suspect = 1 this year.")

shown = clients[
    clients["risk_profile"].isin(risk)
    & clients["aum"].between(aum_range[0] * 1000, aum_range[1] * 1000)
]
if exclude:
    shown = shown[~shown["has_suspect"]]

st.caption(f"**Page filters:** Risk: {'all' if len(risk) == len(risk_options) else ', '.join(risk) or 'none'} · "
               f"AUM ${aum_range[0]:,}K-${aum_range[1]:,}K · "
               f"Suspect returns {'excluded' if exclude else 'included'}")
if departed:
    st.caption(f"{departed:,} clients left before {last_month:%B %Y} and have no year-end balance, "
               "so they are not listed.")
stop_if_empty(shown, "No clients match these filters. Widen the risk profile or AUM range.")

beat = (shown["active_alpha_ytd"] > 0).mean()
st.title(f"{len(shown):,} clients match; {beat:.0%} beat their benchmark in {year}")

# ---------------------------------------------------------------------------
# Client list + CSV download
# ---------------------------------------------------------------------------
listing = shown.sort_values("aum", ascending=False).assign(
    return_pct=lambda d: d["return_ytd"] * 100,
    benchmark_pct=lambda d: d["benchmark_return_ytd"] * 100,
    alpha_pct=lambda d: d["active_alpha_ytd"] * 100,
)[["client_id", "client_name", "client_tier", "risk_profile", "advisor", "region",
   "benchmark", "aum", "return_pct", "benchmark_pct", "alpha_pct", "has_suspect"]]

st.dataframe(
    listing,
    hide_index=True,
    width="stretch",
    height=380,
    column_config={
        "client_id": st.column_config.NumberColumn("Client ID", format="%d"),
        "client_name": st.column_config.TextColumn("Client"),
        "client_tier": st.column_config.TextColumn("Tier"),
        "risk_profile": st.column_config.TextColumn("Risk profile"),
        "advisor": st.column_config.TextColumn("Advisor"),
        "region": st.column_config.TextColumn("Region"),
        "benchmark": st.column_config.TextColumn("Benchmark"),
        "aum": st.column_config.NumberColumn("Ending AUM", format="dollar"),
        "return_pct": st.column_config.NumberColumn("Return YTD", format="%.2f%%"),
        "benchmark_pct": st.column_config.NumberColumn("Benchmark YTD", format="%.2f%%"),
        "alpha_pct": st.column_config.NumberColumn("Alpha YTD", format="%+.2f%%"),
        "has_suspect": st.column_config.CheckboxColumn("Suspect return"),
    },
)
st.download_button(
    "Download this list (CSV)",
    data=listing.to_csv(index=False).encode("utf-8"),
    file_name=f"wildcat_clients_{year}.csv",
    mime="text/csv",
    icon=":material/download:",
)

# ---------------------------------------------------------------------------
# One client: return vs. benchmark
# ---------------------------------------------------------------------------
st.divider()
st.header("Client detail")
labels = {row.client_id: f"{row.client_name} (ID {row.client_id})" for row in listing.itertuples()}
ids = list(labels)
if st.session_state.get("client_pick") not in ids:
    st.session_state["client_pick"] = ids[0]            # largest client in the list
cid = st.selectbox("Pick a client", ids, format_func=labels.get, key="client_pick")

one = snaps[snaps["client_id"] == cid].sort_values("month")
info = one.iloc[-1]
gap = info["active_alpha_ytd"]
if gap == 0:
    st.subheader(f"{info['client_name']} matched the {info['benchmark']} in {year}")
else:
    verb = "beat" if gap > 0 else "trailed"
    st.subheader(f"{info['client_name']} {verb} the {info['benchmark']} by "
                 f"{abs(gap) * 100:.2f} points in {year}")
st.caption(f"{info['client_tier']} · {info['risk_profile']} · Advisor: {info['advisor']} "
           f"({info['region']})")

k1, k2, k3, k4 = st.columns(4)
k1.metric("Ending AUM", m.money(info["aum"]), border=True)
k2.metric("Return YTD", m.pct(info["return_ytd"]), border=True)
k3.metric(f"Benchmark YTD ({info['benchmark']})", m.pct(info["benchmark_return_ytd"]), border=True)
label_metric(k4, "Alpha YTD", m.pct(gap), m.alpha_signal(gap), border=True)

fig = go.Figure()
fig.add_scatter(x=one["month"], y=one["return_ytd"], name="Client return YTD",
                mode="lines+markers", line=dict(color=ACCENT, width=3),
                hovertemplate="%{x|%b %Y}: %{y:.2%}<extra>Client</extra>")
fig.add_scatter(x=one["month"], y=one["benchmark_return_ytd"], name=info["benchmark"],
                mode="lines", line=dict(color=GREY, width=3, dash="dash"),
                hovertemplate="%{x|%b %Y}: %{y:.2%}<extra>Benchmark</extra>")
flagged = one[one["is_return_suspect"] == 1]
if len(flagged):
    fig.add_scatter(x=flagged["month"], y=flagged["return_ytd"], name="Suspect return",
                    mode="markers", marker=dict(color="black", symbol="x", size=10))
fig.update_yaxes(tickformat=".0%", zeroline=True)
style(fig, f"Year-to-date return vs. {info['benchmark']}, {year}",
      "Client (blue) vs. benchmark (grey, dashed), cumulative from January")
st.plotly_chart(fig, width="stretch")
if len(flagged):
    st.warning(f"{len(flagged)} month(s) of this client's returns are flagged as suspect "
               "(marked x). Treat this comparison with care.", icon=":material/warning:")
