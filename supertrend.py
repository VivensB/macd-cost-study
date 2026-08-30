"""
Backtest of the SuperTrend strategy in aspli-v1/src/super-trend/batman.js.

Replicated as written, not as the textbook defines it:
  Heikin-Ashi candles -> SuperTrend(period 14, multiplier 3) on HA closes
  entry gated on ADX(14) > 20
  exit on ATR-based stop (1.5x) or target (2.0x), whichever the bar touches

Conservative fill rule: when a bar's range covers both stop and target, the
stop is taken. Intrabar order is unknowable from OHLC, so assume the worse.
"""
import numpy as np, pandas as pd

FEE = 0.0004
BARS_PER_YEAR = 24 * 365

def heikin_ashi(df):
    ha = pd.DataFrame(index=df.index)
    ha["close"] = (df["open"] + df["high"] + df["low"] + df["close"]) / 4
    o = [ (df["open"].iloc[0] + df["close"].iloc[0]) / 2 ]
    for i in range(1, len(df)):
        o.append((o[-1] + ha["close"].iloc[i-1]) / 2)
    ha["open"] = o
    ha["high"] = pd.concat([df["high"], ha["open"], ha["close"]], axis=1).max(axis=1)
    ha["low"]  = pd.concat([df["low"],  ha["open"], ha["close"]], axis=1).min(axis=1)
    return ha

def wilder_atr(h, l, c, period=14):
    pc = c.shift(1)
    tr = pd.concat([h - l, (h - pc).abs(), (l - pc).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1/period, adjust=False).mean()

def supertrend_as_written(ha, atr, multiplier=3):
    """Faithful port of calculateSupertrend, including its quirks."""
    trend, upper_b, lower_b = None, None, None
    out = []
    for i in range(len(ha)):
        a = atr.iloc[i]
        if np.isnan(a):
            out.append(None); continue
        close = ha["close"].iloc[i]
        upper, lower = close + multiplier * a, close - multiplier * a
        if trend == "up" and close < lower_b:
            trend = "down"
        elif trend == "down" and close > upper_b:
            trend = "up"
        if trend == "up":
            upper_b = upper
            lower_b = max(lower_b if lower_b is not None else lower, lower)
        elif trend == "down":
            lower_b = lower
            upper_b = min(upper_b if upper_b is not None else upper, upper)
        else:
            # close > close + 3*atr is never true, so the seed is always "down"
            trend = "up" if close > upper else "down"
            upper_b, lower_b = upper, lower
        out.append(trend)
    return pd.Series(out, index=ha.index)

def wilder_adx(h, l, c, period=14):
    up, dn = h.diff(), -l.diff()
    plus_dm  = np.where((up > dn) & (up > 0), up, 0.0)
    minus_dm = np.where((dn > up) & (dn > 0), dn, 0.0)
    atr = wilder_atr(h, l, c, period)
    pdi = 100 * pd.Series(plus_dm,  index=h.index).ewm(alpha=1/period, adjust=False).mean() / atr
    mdi = 100 * pd.Series(minus_dm, index=h.index).ewm(alpha=1/period, adjust=False).mean() / atr
    dx = 100 * (pdi - mdi).abs() / (pdi + mdi).replace(0, np.nan)
    return dx.ewm(alpha=1/period, adjust=False).mean()

def run(df, adx_min=20.0, sl_mult=1.5, tp_mult=2.0, use_adx=True):
    """Event driven: enter on a trend flip, exit only on the ATR stop or target."""
    ha  = heikin_ashi(df)
    atr = wilder_atr(ha["high"], ha["low"], ha["close"])
    st  = supertrend_as_written(ha, atr)
    adx = wilder_adx(ha["high"], ha["low"], ha["close"])

    o, h, l = df["open"].values, df["high"].values, df["low"].values
    trend, adxv, atrv = st.values, adx.values, atr.values

    equity, trades = 1.0, []
    pos = None                                  # (dir, entry, sl, tp, i)
    for i in range(1, len(df) - 1):
        if pos is not None:
            d, entry, sl, tp, _ = pos
            hit_sl = (l[i] <= sl) if d > 0 else (h[i] >= sl)
            hit_tp = (h[i] >= tp) if d > 0 else (l[i] <= tp)
            if hit_sl or hit_tp:                # stop wins ties, deliberately
                px = sl if hit_sl else tp
                r = d * (px - entry) / entry - 2 * FEE
                equity *= (1 + r); trades.append(r); pos = None

        if pos is None and trend[i] is not None and trend[i-1] is not None:
            flipped = trend[i] != trend[i-1]
            gate = (not use_adx) or (adxv[i] > adx_min)
            if flipped and gate and not np.isnan(atrv[i]):
                d = 1 if trend[i] == "up" else -1
                entry = o[i+1]                  # fill next bar's open, no lookahead
                pos = (d, entry, entry - d*sl_mult*atrv[i], entry + d*tp_mult*atrv[i], i+1)
    return equity, np.array(trades)

def summarise(label, equity, trades, bars):
    if len(trades) == 0:
        return dict(label=label, total=0.0, sharpe=0.0, wr=0.0, n=0, maxdd=0.0)
    eq = np.cumprod(1 + trades)
    dd = float((eq / np.maximum.accumulate(eq) - 1).min())
    per_bar = trades.sum() / bars
    sharpe = (trades.mean() / trades.std() * np.sqrt(BARS_PER_YEAR / (bars / len(trades)))) if trades.std() > 0 else 0.0
    return dict(label=label, total=equity - 1, sharpe=sharpe,
                wr=float((trades > 0).mean()), n=len(trades), maxdd=dd)
