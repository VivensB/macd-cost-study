"""
Backtest of the MACD crossover in aspli-v1/src/macd-signal.js.

Replicated exactly: MACD(12, 26, 9), EMA-based (the JS lib's
SimpleMAOscillator/SimpleMASignal are both false), long on a cross of MACD
above signal, short on a cross below.

Two rules that decide whether a backtest means anything:
  no lookahead  - a signal from bar t is filled at the OPEN of bar t+1
  costs         - taker fee charged on every side of every position change
"""
import sys, numpy as np, pandas as pd

FEE = 0.0004          # Binance USDT-M taker, 0.04% per side
BARS_PER_YEAR = 24 * 365

def macd(close, fast=12, slow=26, signal=9):
    ema_f = close.ewm(span=fast,  adjust=False).mean()
    ema_s = close.ewm(span=slow,  adjust=False).mean()
    line  = ema_f - ema_s
    sig   = line.ewm(span=signal, adjust=False).mean()
    return line, sig

def run(df, long_only=False):
    close = df["close"]
    line, sig = macd(close)

    above = line > sig
    cross_up   =  above & ~above.shift(1, fill_value=False)
    cross_down = ~above &  above.shift(1, fill_value=False)

    # Desired position, held until the opposite cross.
    pos = pd.Series(np.nan, index=df.index)
    pos[cross_up]   = 1.0
    pos[cross_down] = 0.0 if long_only else -1.0
    pos = pos.ffill().fillna(0.0)

    # Signal on bar t is acted on at t+1's open, so shift before applying.
    pos_eff = pos.shift(1).fillna(0.0)

    # Bar return measured open-to-open, matching where fills happen.
    op = df["open"]
    bar_ret = op.pct_change().shift(-1).fillna(0.0)

    gross = pos_eff * bar_ret
    turnover = pos_eff.diff().abs().fillna(0.0)
    cost = turnover * FEE
    net = gross - cost

    eq = (1 + net).cumprod()
    return pd.DataFrame({"time": df["time"], "pos": pos_eff, "net": net,
                         "equity": eq, "turnover": turnover})

def stats(net, eq, label):
    n = len(net)
    total = eq.iloc[-1] - 1
    years = n / BARS_PER_YEAR
    cagr = eq.iloc[-1] ** (1 / years) - 1 if years > 0 else float("nan")
    sharpe = (net.mean() / net.std() * np.sqrt(BARS_PER_YEAR)) if net.std() > 0 else 0.0
    dd = (eq / eq.cummax() - 1).min()
    trades = int((net != 0).sum())
    wins = net[net > 0]
    losses = net[net < 0]
    wr = len(wins) / max(len(wins) + len(losses), 1)
    return dict(label=label, bars=n, total=total, cagr=cagr, sharpe=sharpe,
                maxdd=dd, winrate=wr, active_bars=trades)

def show(rows):
    print(f"\n  {'':<26}{'return':>10}{'CAGR':>10}{'Sharpe':>9}{'maxDD':>9}{'win%':>8}")
    print("  " + "-" * 72)
    for r in rows:
        print(f"  {r['label']:<26}{r['total']*100:>9.1f}%{r['cagr']*100:>9.1f}%"
              f"{r['sharpe']:>9.2f}{r['maxdd']*100:>8.1f}%{r['winrate']*100:>7.1f}%")

if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "data_BTCUSDT_1h.parquet"
    df = pd.read_parquet(path).reset_index(drop=True)
    split = int(len(df) * 0.7)

    rows = []
    for name, sub in [("in-sample (70%)", df.iloc[:split].reset_index(drop=True)),
                      ("out-of-sample (30%)", df.iloc[split:].reset_index(drop=True)),
                      ("full period", df)]:
        r = run(sub)
        rows.append(stats(r["net"], r["equity"], f"MACD L/S  {name}"))
        # buy and hold over the same window, for reference
        bh = sub["open"].pct_change().fillna(0.0)
        rows.append(stats(bh, (1 + bh).cumprod(), f"buy & hold  {name}"))
    show(rows)

    full = run(df)
    print(f"\n  position changes: {int(full['turnover'].sum())}"
          f"   fees paid: {full['turnover'].sum()*FEE*100:.2f}% of equity"
          f"   time in market: {(full['pos']!=0).mean()*100:.0f}%")
