"""Why does it lose? Separate the signal's edge from the cost of trading it."""
import numpy as np, pandas as pd, backtest as bt

df = pd.read_parquet("data_BTCUSDT_1h.parquet").reset_index(drop=True)

print("\n  1. Is there any edge before costs?")
saved = bt.FEE
bt.FEE = 0.0
r0 = bt.run(df)
bt.FEE = saved
r1 = bt.run(df)
print(f"     gross of fees : {(r0['equity'].iloc[-1]-1)*100:>7.1f}%   Sharpe {r0['net'].mean()/r0['net'].std()*np.sqrt(8760):>6.2f}")
print(f"     net of fees   : {(r1['equity'].iloc[-1]-1)*100:>7.1f}%   Sharpe {r1['net'].mean()/r1['net'].std()*np.sqrt(8760):>6.2f}")

print("\n  2. What fee would it break even at?")
for fee in [0.0, 0.00005, 0.0001, 0.0002, 0.0004]:
    bt.FEE = fee
    r = bt.run(df)
    print(f"     {fee*100:>6.3f}% per side -> {(r['equity'].iloc[-1]-1)*100:>7.1f}%")
bt.FEE = saved

print("\n  3. Long-only instead of long/short?")
for lo in [False, True]:
    r = bt.run(df, long_only=lo)
    s = bt.stats(r["net"], r["equity"], "")
    print(f"     {'long only' if lo else 'long/short':<12} return {s['total']*100:>7.1f}%  Sharpe {s['sharpe']:>6.2f}  maxDD {s['maxdd']*100:>6.1f}%")

print("\n  4. Does the signal predict the next bar at all?")
line, sig = bt.macd(df["close"])
pos = np.sign(line - sig).shift(1).fillna(0)
fwd = df["open"].pct_change().shift(-1).fillna(0)
hit = ((pos * fwd) > 0).mean()
corr = pos.corr(fwd)
print(f"     directional hit rate : {hit*100:.2f}%   (coin flip = 50%)")
print(f"     signal/return corr   : {corr:+.4f}")
