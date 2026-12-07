"""Check mention_returns() and summary() at each holding period."""
import pandas as pd
from market import load_trades, load_snapshot, mention_returns, summary, holding_curve, portfolio_curve

trades = load_trades()
prices = load_snapshot()


def pct(x):
    return "n/a" if x is None else f"{x:.2%}"


for horizon in [63, 126, 252, None]:
    r = mention_returns(trades, prices, horizon)
    s = summary(r)
    print(f"=== Holding period: {horizon if horizon is not None else 'to latest close'} ===")
    print("  mentions used:  ", s["mentions"])
    print("  skipped:        ", len(trades) - len(r), "of", len(trades))
    print("  avg return:     ", pct(s["avg_return"]))
    print("  avg SPY return: ", pct(s["avg_spy_return"]))
    print("  avg excess:     ", pct(s["avg_excess"]))
    print("  hit rate:       ", pct(s["hit_rate"]))
    print(f"  total pnl:       ${s['pnl']:,.2f}")
    print()

print("=== 126-day rows for two specific mentions ===")
r126 = mention_returns(trades, prices, 126)
for ticker, date in [("HOOD", "2025-01-03"), ("AMZN", "2025-07-17")]:
    row = r126[(r126["ticker"] == ticker) & (r126["episode_date"] == pd.Timestamp(date))]
    print(f"--- {ticker}, {date} ---")
    if row.empty:
        print("  not in the results (no such mention, or it was skipped)")
    else:
        print(row.T.to_string())     # .T flips the row on its side so it's easy to read
    print()

print("=== Holding curve (same mentions at every point) ===")
curve = holding_curve(trades, prices)
show = curve.copy()
for col in ["avg_return", "avg_spy_return", "avg_excess", "hit_rate"]:
    show[col] = show[col].map(pct)
show["pnl"] = show["pnl"].map(lambda x: f"${x:,.2f}")
print(show.to_string(index=False))
print()

print("=== Follow-the-picks portfolio: first and last day ===")
port = portfolio_curve(trades, prices)
ends = port.iloc[[0, -1]].copy()
for col in ["invested", "picks_value", "spy_value"]:
    ends[col] = ends[col].map(lambda x: f"${x:,.2f}")
ends["date"] = ends["date"].dt.date
print(ends.to_string(index=False))
print("Trading days in the curve:", len(port))
