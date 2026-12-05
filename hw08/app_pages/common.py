"""Helpers shared by the pages: filters, captions, empty states and chart style.

Not a page itself (it is not listed in st.navigation).
"""

import pandas as pd
import streamlit as st

# One accent colour (blue = net new money / the thing being highlighted),
# neutral greys for everything else. Colour-blind-safe pair.
ACCENT = "#1F6FD1"
GREY = "#A3A9B0"
DARK_GREY = "#5F6368"


def current_filters():
    """Return (year, tiers, regions) from the shared sidebar."""
    return (
        st.session_state["year"],
        st.session_state.get("tiers", []),
        st.session_state.get("regions", []),
    )


def filter_caption(extra=""):
    """Show a caption stating the active filters (every page calls this)."""
    year, tiers, regions = current_filters()
    tier_txt = "all" if len(tiers) == 3 else (", ".join(tiers) or "none")
    n_regions = st.session_state["monthly"]["region"].nunique()
    region_txt = "all" if len(regions) == n_regions else (", ".join(regions) or "none")
    text = f"**Filters:** Year {year} · Tiers: {tier_txt} · Regions: {region_txt}"
    if extra:
        text += f" · {extra}"
    st.caption(text)


def stop_if_empty(df, message="No data matches these filters. Select at least one tier and one region, or widen the filters."):
    """Show a warning and stop the page if df has no rows (never an error or empty chart)."""
    if df is None or len(df) == 0:
        st.warning(message, icon=":material/filter_alt_off:")
        st.stop()


def filtered_monthly():
    """Monthly table filtered by tier and region: (all years, selected year only).

    All years are kept in the first table so growth_split() can find the
    prior year.
    """
    year, tiers, regions = current_filters()
    m = st.session_state["monthly"]
    m_all = m[m["client_tier"].isin(tiers) & m["region"].isin(regions)]
    return m_all, m_all[m_all["year"] == year]


def filtered_snapshots():
    """Client-month table filtered by year, tier and region."""
    year, tiers, regions = current_filters()
    s = st.session_state["snapshots"]
    return s[(s["year"] == year) & s["client_tier"].isin(tiers) & s["region"].isin(regions)]


def scale(values):
    """Pick a readable unit for an axis: (divisor, suffix) for $B, $M or $K."""
    biggest = pd.Series(values).abs().max()
    if biggest >= 1e9:
        return 1e9, "B"
    if biggest >= 1e6:
        return 1e6, "M"
    return 1e3, "K"


def label_metric(col, label, value, note, **kwargs):
    """st.metric whose delta is a text label (e.g. an alpha signal): grey, no arrow."""
    try:
        col.metric(label, value, delta=note, delta_color="off", delta_arrow="off", **kwargs)
    except TypeError:   # older Streamlit without delta_arrow
        col.metric(label, value, delta=note, delta_color="off", **kwargs)


def year_trend(df, year):
    """Monthly Ending AUM from December of the prior year to December of year.

    Starting at the prior December makes the trend's % change the same
    number as the AUM YoY % on the cards. Returns (table, change, start_label);
    change is NaN when there is no prior year or the start is 0.
    """
    by_month = df.groupby("month", as_index=False)["ending_aum"].sum()
    by_month = by_month[(by_month["month"] >= pd.Timestamp(year - 1, 12, 1))
                        & (by_month["month"] <= pd.Timestamp(year, 12, 1))]
    has_prior = (by_month["month"] == pd.Timestamp(year - 1, 12, 1)).any()
    start_label = f"December {year - 1}" if has_prior else f"January {year}"
    first, last = by_month["ending_aum"].iloc[0], by_month["ending_aum"].iloc[-1]
    change = (last - first) / first if has_prior and first else float("nan")
    return by_month, change, start_label


def change_title(name, change, start_label, year):
    """'X grew 18.3% from December 2023 to December 2024' (or fell / no prior year)."""
    if change != change:            # NaN
        return f"{name} by month in {year} (no prior-year balance to compare)"
    verb = "grew" if change >= 0 else "fell"
    return f"{name} {verb} {abs(change):.1%} from {start_label} to December {year}"


def style(fig, title, subtitle=None, height=380):
    """Apply the app's chart style: insight title, white background, no clutter."""
    full = f"<b>{title}</b>"
    if subtitle:
        full += f"<br><span style='font-size:12px;color:{DARK_GREY}'>{subtitle}</span>"
    fig.update_layout(
        title=dict(text=full, x=0, xanchor="left", font=dict(size=15)),
        template="plotly_white",
        height=height,
        margin=dict(l=10, r=10, t=70, b=50),
        legend=dict(orientation="h", yanchor="top", y=-0.18, x=0),
        hoverlabel=dict(bgcolor="white"),
    )
    return fig
