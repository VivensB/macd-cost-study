# MACD crossover: does it survive costs?

A backtest of the MACD(12, 26, 9) crossover strategy, replicating the signal
logic in a live Bybit bot, on BTCUSDT perpetual futures.

**Result: the signal has a small positive edge, and transaction costs remove it
about four times over.** Gross of fees the strategy returns +9.4% with a Sharpe
of 0.44. Net of a 0.04% taker fee it returns -32.5% with a Sharpe of -0.74.

## Data

8,000 hourly bars of Binance USDT-M `BTCUSDT`, 2025-10-01 to 2026-08-30,
pulled with `fetch.py`.

## Method

Two decisions do most of the work in whether a backtest means anything:

- **No lookahead.** A signal computed on bar `t` is filled at the **open of bar
  `t+1`**. Returns are measured open to open, so the price used to decide and
  the price used to fill are never the same bar.
- **Costs on every side.** Fee charged on `|Δposition|` at each change, not
  once per round trip.

Position is long on a cross of MACD above signal, short on a cross below, held
until the opposite cross. In-sample is the first 70%, out-of-sample the last 30%.

## Results

| | return | CAGR | Sharpe | maxDD | win% |
|---|---|---|---|---|---|
| MACD L/S, in-sample | -19.9% | -29.3% | -0.53 | -32.5% | 47.4% |
| buy & hold, in-sample | -33.9% | -47.6% | -1.18 | -50.1% | 49.8% |
| **MACD L/S, out-of-sample** | **-17.4%** | -50.2% | **-1.47** | -37.0% | 48.9% |
| **buy & hold, out-of-sample** | **+2.4%** | +9.2% | **+0.42** | -25.0% | 49.5% |
| MACD L/S, full | -32.5% | -35.0% | -0.74 | -50.4% | 47.9% |
| buy & hold, full | -32.1% | -34.6% | -0.73 | -53.8% | 49.7% |

1,205 position changes. **48.2% of equity paid in fees.**

The out-of-sample row is the one that matters: the strategy lost 17.4% over a
window in which simply holding made 2.4%.

## Where the loss comes from

| fee per side | return |
|---|---|
| 0.000% | +9.4% |
| 0.005% | +3.0% |
| 0.010% | -3.1% |
| 0.020% | -14.1% |
| 0.040% | -32.5% |

Breakeven sits between 0.005% and 0.010%. Retail taker is 0.04%.

The signal's directional hit rate is **48.61%**, slightly worse than a coin
flip, and its correlation with next-bar returns is **+0.0047**. Yet gross
return is positive, which is the signature of a trend follower: it is wrong
more often than not, and right by more when it is right. That payoff profile
is real but thin, and thin is exactly what costs eat.

## What would have to change

The edge is not the problem, the turnover is. Three directions, in order of how
much they move the number:

1. **Trade less.** 1,205 changes on 8,000 bars is a position change every 6.6
   hours. A higher timeframe or a regime filter that stands aside in chop
   attacks the dominant term directly.
2. **Stop paying taker.** Maker fills at 0.01%, or rebates, land near the
   breakeven band on their own.
3. **Filter, do not just cross.** A trend-strength gate (ADX, realised vol) to
   suppress crossovers inside ranges.

## Reproduce

```sh
python -m venv .venv && ./.venv/bin/pip install pandas numpy pyarrow
./.venv/bin/python fetch.py BTCUSDT 1h 8000
./.venv/bin/python backtest.py
./.venv/bin/python analyse.py
```

## Honest limits

One symbol, one regime, roughly eleven months, mostly a downtrend, which
flatters a strategy able to go short. No slippage beyond the taker fee, no
funding on the perpetual, no position sizing or risk model. Sharpe is
annualised from hourly bars, which overstates precision. None of that changes
the conclusion, since the cost term dominates by a wide margin, but it does
mean these numbers are a starting point rather than a verdict on MACD generally.
