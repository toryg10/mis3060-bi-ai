"""Final Trades Scorecard: did following CNBC Halftime Report 'Final Trades' picks from 2025 beat the market?

Run with:  streamlit run app.py
All numbers come from market.py; this file only displays them.
"""
import datetime as dt

import pandas as pd
import plotly.express as px
import streamlit as st

import market

st.set_page_config(page_title="Final Trades Scorecard", page_icon="📈", layout="wide")


# ---------- Helpers ----------
def money(x):
    """$1,234 for gains, -$1,041 for losses (minus sign before the dollar sign)."""
    return f"-${abs(x):,.0f}" if x < 0 else f"${x:,.0f}"


DISCLAIMER = "Educational analysis, not investment advice."
PCT_COLS = {"return", "spy_return", "excess", "avg_return", "avg_spy_return", "avg_excess", "hit_rate"}
BLUE, ORANGE, GREY = "#1f77b4", "#ff7f0e", "#7f7f7f"


def show_table(df):
    """Show a table with returns as percentages, P&L in dollars, and dates without times (still sortable)."""
    out = df.copy()
    config = {}
    for c in out.columns:
        if c in PCT_COLS:
            out[c] = out[c] * 100
            config[c] = st.column_config.NumberColumn(c, format="%.1f%%")
        elif c == "pnl":
            config[c] = st.column_config.NumberColumn("pnl ($)", format="%.0f")
        elif pd.api.types.is_datetime64_any_dtype(out[c]):
            out[c] = out[c].dt.date
    st.dataframe(out, hide_index=True, column_config=config)


@st.cache_data(show_spinner=False)
def load_trades():
    return market.load_trades()


@st.cache_data(ttl=6 * 60 * 60, show_spinner=False)     # remember prices for 6 hours
def load_prices(tickers, start, end, live):
    return market.get_prices(list(tickers), start, end, live=live)


# ---------- Sidebar ----------
trades = load_trades()

st.sidebar.header("Settings")
live = st.sidebar.toggle("Try live prices (Yahoo Finance)", value=False,
                         help="Downloads about 300 tickers, which can take a while. "
                              "Falls back to the saved snapshot if the download fails.")

horizon_labels = list(market.HORIZONS)
horizon_label = st.sidebar.selectbox("Holding period", horizon_labels,
                                     index=horizon_labels.index("12 months (252 trading days)"))
horizon = market.HORIZONS[horizon_label]

all_analysts = sorted(trades["guest"].unique())
chosen = st.sidebar.multiselect("Analysts to include", all_analysts, default=all_analysts)

# ---------- Prices ----------
tickers = tuple(sorted(set(trades["ticker"]) | {market.BENCH}))
end = (dt.date.today() + dt.timedelta(days=1)).isoformat()    # end date is exclusive, so +1 day includes today
with st.spinner("Loading prices..."):
    prices, source = load_prices(tickers, market.PRICE_START, end, live)
last_price_date = prices["date"].max()

# ---------- Results for the current filters ----------
picked = trades[trades["guest"].isin(chosen)]
r = market.mention_returns(picked, prices, horizon)
s = market.summary(r)

# ---------- Title and captions ----------
st.title("📈 Final Trades Scorecard")
st.markdown("Would buying $1,000 of every **2025 CNBC Halftime Report \"Final Trades\"** pick "
            "have beaten simply buying the S&P 500 (SPY) on the same day?")
st.caption(f"Prices: **{source}** · last price date **{last_price_date:%b %d, %Y}** · "
           f"holding period: **{horizon_label}**")
st.caption(f"**{len(r):,} of {len(picked):,} mentions included.** The others are skipped because their "
           f"holding period has not ended by the last price date, or a price is missing on the buy or sell day "
           f"(for example, a stock that stopped trading).")
if live and not source.startswith("live"):
    st.warning("Live download failed or was incomplete, so the saved snapshot is being used.")

if r.empty:
    st.warning("No mentions match these settings. Pick at least one analyst, or choose a shorter holding period.")
    st.info(DISCLAIMER)
    st.stop()

# ---------- KPI cards ----------
k1, k2, k3, k4 = st.columns(4)
k1.metric("Mentions included", f"{s['mentions']:,}")
k2.metric("Average return", f"{s['avg_return']:.1%}", f"{s['avg_excess']:+.1%} vs SPY")
k3.metric("Share that beat SPY", f"{s['hit_rate']:.0%}")
k4.metric("Total P&L ($1,000 each)", money(s["pnl"]))

# ---------- Tabs ----------
tab1, tab2, tab3, tab4 = st.tabs(["Holding period", "Follow the picks", "Analysts", "Mentions"])

# 1) Holding period: does holding longer help?
with tab1:
    curve = market.holding_curve(picked, prices)
    if curve.empty or curve["mentions"].iloc[0] == 0:
        st.warning("None of the selected mentions have reached 12 months yet, so there is no holding-period curve.")
    else:
        n_beat = int((curve["avg_excess"] > 0).sum())
        gap12 = curve["avg_excess"].iloc[-1]
        title1 = (f"Picks beat SPY at {n_beat} of {len(curve)} holding periods; "
                  f"at {curve['months'].iloc[-1]} months they {'lead' if gap12 >= 0 else 'trail'} SPY by {abs(gap12):.1%}")
        long = curve.melt(id_vars="months", value_vars=["avg_return", "avg_spy_return"],
                          var_name="series", value_name="avg")
        long["series"] = long["series"].map({"avg_return": "Picks", "avg_spy_return": "SPY"})
        long["avg"] = long["avg"] * 100
        fig = px.line(long, x="months", y="avg", color="series", markers=True, title=title1,
                      labels={"months": "Months held", "avg": "Average return (%)", "series": ""},
                      color_discrete_map={"Picks": BLUE, "SPY": GREY})
        fig.update_xaxes(tickvals=list(curve["months"]))
        st.plotly_chart(fig)
        show_table(curve)
        st.caption(f"Uses the same {int(curve['mentions'].iloc[0]):,} mentions at every point: only those that have "
                   f"reached 12 months, so differences come from holding longer, not from different picks.")

# 2) Follow the picks: buy every pick and never sell
with tab2:
    port = market.portfolio_curve(picked, prices)
    if port.empty:
        st.warning("No mentions could be bought with these settings.")
    else:
        end_row = port.iloc[-1]
        inv, pv, sv = end_row["invested"], end_row["picks_value"], end_row["spy_value"]
        c1, c2, c3 = st.columns(3)
        c1.metric("Invested", money(inv))
        c2.metric("Picks portfolio", money(pv), f"{pv / inv - 1:+.1%}")
        c3.metric("Same dollars in SPY", money(sv), f"{sv / inv - 1:+.1%}")
        diff = pv - sv
        title2 = (f"Following the picks would have ended {money(abs(diff))} "
                  f"{'ahead of' if diff >= 0 else 'behind'} the same dollars in SPY")
        long = port.melt(id_vars="date", value_vars=["picks_value", "spy_value", "invested"],
                         var_name="series", value_name="dollars")
        long["series"] = long["series"].map({"picks_value": "Picks portfolio", "spy_value": "Same dollars in SPY",
                                             "invested": "Dollars invested"})
        fig = px.line(long, x="date", y="dollars", color="series", title=title2,
                      labels={"date": "", "dollars": "Value ($)", "series": ""},
                      color_discrete_map={"Picks portfolio": BLUE, "Same dollars in SPY": GREY,
                                          "Dollars invested": ORANGE})
        st.plotly_chart(fig)
        st.caption(f"$1,000 in every selected mention on its entry day, never sold, valued through "
                   f"{last_price_date:%b %d, %Y}. This tab ignores the holding-period setting.")

# 3) Analysts: who beat SPY on average?
with tab3:
    a = pd.DataFrame([{"analyst": g, **market.summary(grp)} for g, grp in r.groupby("guest")])
    max_n = int(a["mentions"].max())
    min_n = st.slider("Minimum mentions per analyst", 1, max_n, min(5, max_n)) if max_n > 1 else 1
    a = a[a["mentions"] >= min_n].sort_values("avg_excess")
    if a.empty:
        st.info("No analyst has that many mentions. Lower the slider.")
    else:
        a["result"] = a["avg_excess"].map(lambda x: "Beat SPY" if x >= 0 else "Trailed SPY")
        best = a.iloc[-1]
        n_pos = int((a["avg_excess"] >= 0).sum())
        title3 = (f"{n_pos} of {len(a)} analysts beat SPY on average; "
                  f"best: {best['analyst']} ({best['avg_excess']:+.1%})")
        plot = a.assign(excess_pct=a["avg_excess"] * 100)
        fig = px.bar(plot, x="excess_pct", y="analyst", orientation="h", color="result", title=title3,
                     labels={"excess_pct": "Average excess return vs SPY (%)", "analyst": "", "result": ""},
                     color_discrete_map={"Beat SPY": BLUE, "Trailed SPY": ORANGE},
                     height=max(350, 28 * len(a)))
        fig.update_yaxes(categoryorder="array", categoryarray=list(a["analyst"]))   # keep sorted order
        st.plotly_chart(fig)
        show_table(a.drop(columns="result").sort_values("avg_excess", ascending=False))

# 4) Mentions: the spread of results, best and worst
with tab4:
    med = r["excess"].median()
    title4 = (f"{s['hit_rate']:.0%} of mentions beat SPY; the median mention "
              f"{'beat' if med >= 0 else 'trailed'} SPY by {abs(med):.1%}")
    fig = px.histogram(r.assign(excess_pct=r["excess"] * 100), x="excess_pct", nbins=40, title=title4,
                       labels={"excess_pct": "Excess return vs SPY (%)"}, color_discrete_sequence=[BLUE])
    fig.add_vline(x=0, line_dash="dash", line_color="black")
    fig.update_layout(yaxis_title="Number of mentions")
    st.plotly_chart(fig)

    cols = ["episode_date", "guest", "ticker", "company", "return", "spy_return", "excess", "pnl"]
    st.subheader("Best 10 mentions")
    show_table(r.nlargest(10, "excess")[cols])
    st.subheader("Worst 10 mentions")
    show_table(r.nsmallest(10, "excess")[cols])

    with st.expander("All mentions"):
        show_table(r)
        st.download_button("Download as CSV", r.to_csv(index=False).encode("utf-8"),
                           file_name="final_trades_mentions.csv", mime="text/csv")

st.info(DISCLAIMER)
