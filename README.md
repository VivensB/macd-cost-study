# Strategy backtests

Honest backtests of strategies running in a live Bybit bot, on Binance USDT-M
futures data. Each study asks one question: does this survive contact with real
execution?

Neither has come out in the strategy's favour, which is the point of running them.

## Studies

**[MACD crossover: does it survive costs?](MACD.md)**
The signal has a small real edge, +9.4% gross with a Sharpe of 0.44. Trading it
1,205 times at a 0.04% taker fee turns that into -32.5%. Breakeven sits between
0.005% and 0.010% per side, so costs are four to eight times too high for the
turnover. Out of sample it lost 17.4% while holding made 2.4%.

**[SuperTrend with ATR stops: a different way to lose](SUPERTREND.md)**
Not a cost problem. Gross of fees it is still negative. It fails because a 1.5x
ATR stop against a 2.0x target needs a 42.9% win rate and the signal delivers
40.6%. Widening the stop moves it above breakeven and survives an out-of-sample
split, but at 73 trades the mean sits 0.84 standard errors from zero, so it is
a direction to test rather than a result.

The ADX > 20 filter in that strategy makes no useful difference. Removing it
changes the return by 0.7 points, in the strategy's favour.

## Two rules that decide whether any of this means anything

**No lookahead.** A signal computed on bar `t` is filled at the **open of bar
`t+1`**. The price that decides and the price that fills are never the same bar.

**Costs on every side.** Fees are charged on each position change, not once per
round trip. In the MACD study that single term is the entire result.

For stop and target exits, when one bar's range covers both, the **stop is
taken**. Intrabar order cannot be recovered from OHLC, so the pessimistic
assumption is the only defensible one.

## Reproduce

```sh
python -m venv .venv && ./.venv/bin/pip install pandas numpy pyarrow
./.venv/bin/python fetch.py BTCUSDT 1h 8000
./.venv/bin/python backtest.py      # MACD
./.venv/bin/python analyse.py       # cost decomposition
```

Data used in both studies is committed as `data_BTCUSDT_1h.parquet`, 8,000
hourly bars from 2025-10-01 to 2026-08-30, so the numbers reproduce exactly.
