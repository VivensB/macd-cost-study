# SuperTrend with ATR stops: a different way to lose

Backtest of the SuperTrend strategy in a live Bybit bot, on the same 8,000
hourly BTCUSDT futures bars as the MACD study.

Strategy as shipped: Heikin-Ashi candles, SuperTrend(14, 3) on HA closes, entry
gated on ADX(14) > 20, exit on an ATR stop at 1.5x or target at 2.0x.

**Result: unlike the MACD crossover, this does not fail on costs. It fails on
the stop being too tight for its own hit rate.**

## Headline

| | return | trades | win% | maxDD |
|---|---|---|---|---|
| SuperTrend + ADX>20, as shipped | -20.6% | 101 | 40.6% | -25.6% |
| SuperTrend, ADX gate removed | -19.9% | 121 | 43.0% | -25.6% |
| SuperTrend + ADX>25 | -21.9% | 71 | 36.6% | -26.6% |
| buy & hold | -32.1% | | | |

**The ADX filter does not help.** Removing it entirely changes the result by
0.7 percentage points, in the strategy's favour. Tightening it to 25 makes
things worse. The trades it screens out were not the losing ones.

## It is not a cost problem

The MACD study lost to fees: positive gross, negative net. This is the opposite.

```
trades          101
fees paid       8.08% of equity
net return    -20.6%
gross of fees -13.9%     <- still negative
```

Turnover is already low, 101 trades against MACD's 1,205 position changes, so
there is nothing for a "trade less" fix to recover.

## Where it actually fails

A stop at 1.5x ATR and a target at 2.0x is a reward:risk of 1.33, which needs a
**42.9%** win rate to break even. The strategy delivers **40.6%**. It is losing
by roughly two percentage points of hit rate, which is a risk-parameter problem
rather than a signal problem.

Sweeping the stop and target bears that out:

| SL | TP | R:R | trades | win% | needs | return |
|---|---|---|---|---|---|---|
| 1.5 | 2.0 | 1.33 | 101 | 40.6% | 42.9% | -20.6% |
| 1.5 | 1.5 | 1.00 | 103 | 51.5% | 50.0% | -10.4% |
| 2.0 | 2.0 | 1.00 | 96 | 51.0% | 50.0% | -12.9% |
| 2.0 | 3.0 | 1.50 | 83 | 45.8% | 40.0% | +1.1% |
| **2.0** | **4.0** | **2.00** | **73** | **43.8%** | **33.3%** | **+17.5%** |

Widening the stop from 1.5x to 2.0x moves the win rate above what the ratio
requires. The 1.5x stop is ejecting trades that would have resolved.

## Why the +17.5% should not be believed yet

That row is the best of twelve configurations chosen on the same data, which is
how curve fits are born. Two checks, both of which belong in the note:

**Out of sample**, holding the parameters fixed across a 70/30 split:

| config | in-sample | trades | out-of-sample | trades |
|---|---|---|---|---|
| SL1.5 TP2.0, as shipped | -22.0% | 76 | +1.8% | 25 |
| SL2.0 TP3.0 | -5.8% | 59 | +7.2% | 24 |
| SL2.0 TP4.0 | +7.1% | 54 | +9.7% | 19 |
| buy & hold | -33.9% | | +2.4% | |

It survives, which is more than most swept parameters manage.

**But the sample is too small to distinguish from luck.** Over the full period
the best configuration averages **+0.25% per trade with a standard error of
0.30%**, putting the mean **0.84 standard errors from zero**. Two standard
errors is the usual bar for saying anything at all. Seventy-three trades cannot
carry that conclusion.

So the honest statement is: the shipped risk parameters are measurably wrong for
this signal's hit rate, and a wider stop is the direction to test next, on more
symbols and a longer window, not a result to trade on.

## Method

Faithful port of `calculateSupertrend` rather than the textbook version, quirks
included: bands are built from the HA close rather than the median price, and the
seeding branch can only ever produce a "down" start because `close > close + 3×ATR`
is never true.

Entries fill at the **next bar's open**. Exits fill at the stop or target level.
When one bar's range covers both, the **stop is taken**, because intrabar order
is unknowable from OHLC and the pessimistic assumption is the only safe one.

## Limits

One symbol, one regime, about eleven months. No funding on the perpetual, no
slippage beyond the taker fee, no position sizing. Fills at the exact stop or
target price, which flatters both sides of a gap.
