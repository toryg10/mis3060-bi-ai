"""Final Trades data layer (MIS3060 Week 14).

2025 CNBC Halftime Report "Final Trades" picks + daily prices -> long-term returns on $1,000 per
mention vs SPY, a holding-period curve, and a "follow the picks" portfolio over time.
"""
from pathlib import Path
import os
import pandas as pd

DATA_DIR = Path(os.environ.get("FT_DATA_DIR", Path(__file__).parent / "data"))
TRADES_FILE = "final_trades_2025.csv"     # instructor-provided: episode_date, guest, ticker, company
SNAPSHOT_FILE = "prices_snapshot.csv"     # built by build_market_snapshot.py: date, ticker, close
BENCH = "SPY"
STAKE = 1_000.0
PRICE_START = "2024-12-31"                # prices are needed from just before the first 2025 episode

# Holding periods in trading days (about 21 trading days per month)
HORIZONS = {
    "3 months (63 trading days)": 63,
    "6 months (126 trading days)": 126,
    "12 months (252 trading days)": 252,
    "To latest close": None,
}
CURVE_DAYS = (63, 126, 189, 252)          # 3, 6, 9 and 12 months


def load_trades(data_dir: Path = DATA_DIR) -> pd.DataFrame:
    t = pd.read_csv(Path(data_dir) / TRADES_FILE, parse_dates=["episode_date"])
    t["ticker"] = t["ticker"].str.strip().str.upper()
    t["mention_id"] = range(1, len(t) + 1)
    return t


def load_snapshot(data_dir: Path = DATA_DIR) -> pd.DataFrame:
    p = pd.read_csv(Path(data_dir) / SNAPSHOT_FILE, parse_dates=["date"])
    return p[["date", "ticker", "close"]]


def download_prices(tickers, start, end) -> pd.DataFrame:
    """Live adjusted closes from Yahoo Finance via yfinance, in long format. Raises on failure."""
    import logging
    import yfinance as yf
    logging.getLogger("yfinance").setLevel(logging.CRITICAL)      # silence per-ticker error spam
    tickers = sorted(set(tickers))
    raw = yf.download(tickers, start=start, end=end, auto_adjust=True, progress=False)
    close = raw["Close"] if isinstance(raw.columns, pd.MultiIndex) else raw[["Close"]].rename(columns={"Close": tickers[0]})
    long = close.reset_index().melt(id_vars="Date", var_name="ticker", value_name="close").dropna()
    long = long.rename(columns={"Date": "date"})
    if long.empty:
        raise RuntimeError("yfinance returned no data")
    return long


def get_prices(tickers, start, end, live: bool = False, data_dir: Path = DATA_DIR):
    """Try live data if asked; fall back to the committed snapshot. Returns (prices, source).
    Live is used only if every ticker that is in the snapshot also came back live."""
    snap = load_snapshot(data_dir)
    snap = snap[snap["ticker"].isin(set(tickers))]
    if live:
        try:
            live_prices = download_prices(tickers, start, end)
            if set(snap["ticker"]) <= set(live_prices["ticker"]):
                return live_prices, "live (Yahoo Finance)"
        except Exception:
            pass
    return snap, "snapshot CSV"


def price_table(prices: pd.DataFrame) -> pd.DataFrame:
    """Prices pivoted wide: one row per trading day, one column per ticker."""
    return prices.pivot_table(index="date", columns="ticker", values="close").sort_index()


def mention_returns(trades: pd.DataFrame, prices: pd.DataFrame, horizon_days) -> pd.DataFrame:
    """TODO (ICE 14 Task 3, with Claude): one row per mention with mention_id, episode_date, guest, ticker,
    company, entry_date, exit_date, trading_days, return, spy_return, excess, pnl ($1,000 stake) and beat_spy.
    Entry = close on the episode date or the next trading day; exit = horizon_days trading days later,
    or the latest close when horizon_days is None. SPY over the same two dates is the benchmark.
    Skip mentions whose holding period has not been reached yet or whose prices are missing."""
    table = price_table(prices)          # one row per trading day, one column per ticker
    days = table.index                   # the trading days, oldest to newest
    last = len(days) - 1                 # row number of the latest trading day
    rows = []

    for _, m in trades.iterrows():       # look at one mention at a time
        # BUYING DAY: the first trading day on or after the episode date
        entry_pos = days.searchsorted(m["episode_date"])
        if entry_pos > last:
            continue                     # no prices that late: skip

        # SELLING DAY: horizon_days rows later, or the latest trading day if horizon_days is None
        exit_pos = last if horizon_days is None else entry_pos + horizon_days
        if exit_pos > last:
            continue                     # holding period not reached yet: skip

        ticker = m["ticker"]
        if ticker not in table.columns or BENCH not in table.columns:
            continue                     # no prices at all for this ticker: skip
        buy, sell = table[ticker].iloc[entry_pos], table[ticker].iloc[exit_pos]
        spy_buy, spy_sell = table[BENCH].iloc[entry_pos], table[BENCH].iloc[exit_pos]
        if pd.isna([buy, sell, spy_buy, spy_sell]).any():
            continue                     # a price is missing on one of the two dates: skip

        ret = sell / buy - 1             # e.g. bought at 100, sold at 110 -> 0.10 (10%)
        spy_ret = spy_sell / spy_buy - 1
        rows.append({
            "mention_id": m["mention_id"],
            "episode_date": m["episode_date"],
            "guest": m["guest"],
            "ticker": ticker,
            "company": m["company"],
            "entry_date": days[entry_pos],
            "exit_date": days[exit_pos],
            "trading_days": int(exit_pos - entry_pos),
            "return": float(ret),
            "spy_return": float(spy_ret),
            "excess": float(ret - spy_ret),
            "pnl": float(STAKE * ret),
            "beat_spy": bool(ret > spy_ret),
        })

    columns = ["mention_id", "episode_date", "guest", "ticker", "company", "entry_date", "exit_date",
               "trading_days", "return", "spy_return", "excess", "pnl", "beat_spy"]
    return pd.DataFrame(rows, columns=columns)   # same columns even when no rows survive


def summary(r: pd.DataFrame) -> dict:
    """TODO (Task 3): dictionary with mentions, avg_return, avg_spy_return, avg_excess,
    hit_rate (share that beat SPY) and pnl (sum). Handle an empty table."""
    if r is None or len(r) == 0:         # empty table: nothing to average
        return {"mentions": 0, "avg_return": None, "avg_spy_return": None,
                "avg_excess": None, "hit_rate": None, "pnl": 0.0}
    return {
        "mentions": int(len(r)),
        "avg_return": float(r["return"].mean()),
        "avg_spy_return": float(r["spy_return"].mean()),
        "avg_excess": float(r["excess"].mean()),
        "hit_rate": float(r["beat_spy"].mean()),     # True counts as 1, False as 0
        "pnl": float(r["pnl"].sum()),
    }


def holding_curve(trades: pd.DataFrame, prices: pd.DataFrame, days=CURVE_DAYS) -> pd.DataFrame:
    """TODO (Task 4): average return, SPY return, excess and hit rate after each holding period in
    `days` (3, 6, 9, 12 months), using the SAME mentions at every point: only those that have reached the
    longest period. One row per period with months, trading_days and the summary() values."""
    days = sorted(days)
    # Step 1: returns at every holding period (3, 6, 9, 12 months)
    results = {d: mention_returns(trades, prices, d) for d in days}

    # Step 2: keep only mentions that appear at EVERY period (in practice: those that reached the longest)
    common = set(results[days[-1]]["mention_id"])
    for d in days:
        common &= set(results[d]["mention_id"])

    # Step 3: one summary row per period, using exactly those same mentions
    rows = []
    for d in days:
        r = results[d]
        same = r[r["mention_id"].isin(common)]
        rows.append({"months": round(d / 21), "trading_days": d, **summary(same)})
    return pd.DataFrame(rows)


def portfolio_curve(trades: pd.DataFrame, prices: pd.DataFrame) -> pd.DataFrame:
    """TODO (Task 4): 'follow the picks'. $1,000 invested in every mention at its entry close and never
    sold, vs the same dollars put into SPY on the same dates. One row per trading day from the first
    entry: date, invested, picks_value, spy_value. An entry needs a real price that day; a ticker that
    stops trading later is carried at its last price."""
    table = price_table(prices)          # one row per trading day, one column per ticker
    filled = table.ffill()               # blank prices filled with the last known price (stopped tickers)
    dates = table.index
    last = len(dates) - 1

    # Running totals for every trading day, starting at zero
    invested = pd.Series(0.0, index=dates)
    picks_value = pd.Series(0.0, index=dates)
    spy_value = pd.Series(0.0, index=dates)
    first_pos = None

    if BENCH in table.columns:
        for _, m in trades.iterrows():
            entry_pos = dates.searchsorted(m["episode_date"])    # same buying day rule as mention_returns
            ticker = m["ticker"]
            if entry_pos > last or ticker not in table.columns:
                continue
            buy = table[ticker].iloc[entry_pos]                  # REAL price that day (not filled)
            spy_buy = table[BENCH].iloc[entry_pos]
            if pd.isna(buy) or pd.isna(spy_buy):
                continue                                         # no real price on entry day: skip

            shares = STAKE / buy                                 # how many shares $1,000 buys
            spy_shares = STAKE / spy_buy
            # From the buying day onward, add this position's daily value to the totals
            invested.iloc[entry_pos:] += STAKE
            picks_value.iloc[entry_pos:] += shares * filled[ticker].iloc[entry_pos:].to_numpy()
            spy_value.iloc[entry_pos:] += spy_shares * filled[BENCH].iloc[entry_pos:].to_numpy()
            first_pos = entry_pos if first_pos is None else min(first_pos, entry_pos)

    columns = ["date", "invested", "picks_value", "spy_value"]
    if first_pos is None:
        return pd.DataFrame(columns=columns)                     # nothing could be bought
    out = pd.DataFrame({"date": dates, "invested": invested.to_numpy(),
                        "picks_value": picks_value.to_numpy(), "spy_value": spy_value.to_numpy()})
    return out.iloc[first_pos:].reset_index(drop=True)           # start at the first purchase
