"""KPI functions for the Wildcat Capital Insights app.

Plain pandas functions, no Streamlit code, so pytest can test them
directly. Each one mirrors an Assignment 6 measure (the same measures
behind the Assignment 7 Power BI report).

Most functions take an already-filtered copy of the monthly table from
wildcat.data.build_monthly() and return one number.

Business rules:
* AUM is a balance: take the last month in the selection, never sum
  across months.
* Flows and fees are summed.
* Rates are recomputed from sums, never averaged.
* The first year (2020) has no prior year: growth measures return NaN,
  not zero.
"""

import math

import pandas as pd

NAN = float("nan")

# Alpha Signal thresholds (same as Assignment 6).
ALPHA_OUTPERFORM = 0.02   # at or above +2%  -> "Outperforming"
ALPHA_LAG = -0.02         # at or below -2%  -> "Lagging"

# Advisor flag threshold for the Advisor Explorer scorecard.
FLAG_BPS = 2.0


# ---------------------------------------------------------------------------
# Balances (last month only)
# ---------------------------------------------------------------------------

def last_month_rows(df):
    """Rows of df in its last month that has AUM above 0 (empty if there is none)."""
    with_aum = df[df["ending_aum"] > 0]
    if with_aum.empty:
        return df.iloc[0:0]
    return df[df["month"] == with_aum["month"].max()]


def ending_aum(df):
    """Ending AUM = sum of AUM in the last month of df (a balance, never summed across months); 0 if none."""
    return float(last_month_rows(df)["ending_aum"].sum())


def ending_clients(df):
    """Ending Clients = number of clients in the last month of df (a balance)."""
    return int(last_month_rows(df)["clients"].sum())


def avg_aum_per_client(df):
    """Avg AUM per Client = Ending AUM / Ending Clients, both at the last month; NaN if no clients."""
    clients = ending_clients(df)
    return ending_aum(df) / clients if clients else NAN


def weighted_alpha(df):
    """AUM-Weighted Alpha = alpha_num / alpha_den at the last month (suspect returns excluded); NaN if none."""
    last = last_month_rows(df)
    den = last["alpha_den"].sum()
    return float(last["alpha_num"].sum() / den) if den else NAN


def alpha_signal(alpha):
    """Alpha Signal = "Outperforming" if alpha >= +2%, "Lagging" if <= -2%, "In line" otherwise, "n/a" if missing."""
    if alpha is None or (isinstance(alpha, float) and math.isnan(alpha)):
        return "n/a"
    if alpha >= ALPHA_OUTPERFORM:
        return "Outperforming"
    if alpha <= ALPHA_LAG:
        return "Lagging"
    return "In line"


# ---------------------------------------------------------------------------
# Flows (summed)
# ---------------------------------------------------------------------------

def total_fees(df):
    """Total Fees = sum of fee dollars in df (a flow)."""
    return float(df["fees"].sum())


def net_flows(df):
    """Net Flows = sum of Deposits minus Withdrawals in df (a flow)."""
    return float(df["net_flows"].sum())


# ---------------------------------------------------------------------------
# Rates (recomputed from sums)
# ---------------------------------------------------------------------------

def effective_fee_rate_bps(df):
    """Effective Fee Rate (bps) = fees x 12 x 10,000 / sum of fee basis; NaN if the basis is 0."""
    basis = df["fee_basis"].sum()
    return float(df["fees"].sum() * 12 * 10_000 / basis) if basis else NAN


def fee_yield_bps(df):
    """Fee Yield (bps) = fees x 12 x 10,000 / sum of monthly AUM; NaN if AUM is 0."""
    aum = df["ending_aum"].sum()
    return float(df["fees"].sum() * 12 * 10_000 / aum) if aum else NAN


def growth_split(df, year):
    """Growth split for one year: Ending AUM, LY, YoY %, Net Flows, Market Change, Organic Growth (NaN with no prior year).

    df is the monthly table already filtered by tier/region but with ALL
    years, so the prior year can be found.
    Market Change = (Ending AUM - Ending AUM LY) - Net Flows.
    Organic Growth Rate = Net Flows / Ending AUM LY.
    """
    this_year = df[df["year"] == year]
    prior_year = df[df["year"] == year - 1]

    end = ending_aum(this_year)
    flows = net_flows(this_year)
    ly = ending_aum(prior_year)
    if prior_year.empty or ly == 0:
        ly = NAN                      # first year: no prior year, not zero

    return {
        "ending_aum": end,
        "ending_aum_ly": ly,
        "aum_yoy_pct": (end - ly) / ly,          # NaN when ly is NaN
        "net_flows": flows,
        "market_change": (end - ly) - flows,     # NaN when ly is NaN
        "organic_growth": flows / ly,            # NaN when ly is NaN
    }


# ---------------------------------------------------------------------------
# Tables (return DataFrames for the pages)
# ---------------------------------------------------------------------------

def advisor_scorecard(df):
    """Scorecard per advisor: Ending AUM, clients, fee rate (bps), gap vs. firm (bps) and flag.

    Gap vs. firm = advisor effective fee rate - firm effective fee rate
    (same filters). Flag: "Below firm" if the gap < -2 bps, "Above firm"
    if > +2 bps, otherwise "In line"; "n/a" if the rate can't be computed.
    """
    firm_rate = effective_fee_rate_bps(df)
    rows = []
    for (advisor_id, advisor, region), g in df.groupby(["advisor_id", "advisor", "region"]):
        rate = effective_fee_rate_bps(g)
        gap = rate - firm_rate
        if math.isnan(gap):
            flag = "n/a"                  # no fee basis: can't compare
        elif gap < -FLAG_BPS:
            flag = "Below firm"
        elif gap > FLAG_BPS:
            flag = "Above firm"
        else:
            flag = "In line"
        rows.append({
            "advisor_id": advisor_id,
            "advisor": advisor,
            "region": region,
            "ending_aum": ending_aum(g),
            "clients": ending_clients(g),
            "fee_rate_bps": rate,
            "gap_vs_firm_bps": gap,
            "flag": flag,
        })
    out = pd.DataFrame(rows)
    if out.empty:
        return out
    return out.sort_values("ending_aum", ascending=False).reset_index(drop=True)


def top_clients(snapshots, n=10):
    """Top n clients by Ending AUM at the last month of a client_snapshots() selection."""
    if snapshots.empty:
        return snapshots
    last = snapshots[snapshots["month"] == snapshots["month"].max()]
    cols = ["client_id", "client_name", "client_tier", "advisor", "region", "aum"]
    return last.nlargest(n, "aum")[cols].reset_index(drop=True)


# ---------------------------------------------------------------------------
# Formatting
# ---------------------------------------------------------------------------

def _missing(x):
    """True if x is None or NaN."""
    return x is None or (isinstance(x, float) and math.isnan(x))


def money(x):
    """Format dollars as $12.73B / $48.7M / $512K, sign first (-$1.2M), and NaN as n/a."""
    if _missing(x):
        return "n/a"
    sign = "-" if x < 0 else ""
    x = abs(x)
    if x >= 1e9:
        return f"{sign}${x / 1e9:.2f}B"
    if x >= 1e6:
        return f"{sign}${x / 1e6:.1f}M"
    return f"{sign}${x / 1e3:.0f}K"


def pct(x, decimals=2):
    """Format a ratio as a percent (0.1958 -> 19.58%), and NaN as n/a."""
    return "n/a" if _missing(x) else f"{x * 100:.{decimals}f}%"


def bps(x):
    """Format basis points with 2 decimals (82.81 bps), and NaN as n/a."""
    return "n/a" if _missing(x) else f"{x:.2f} bps"
