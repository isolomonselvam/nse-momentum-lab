# HISTORY

Why this repository exists, what was corrected while building it, and what was
rejected. The code records what we did. This file records why, and what did not
survive.

## What it was built to answer

One question: does a rules-based stock strategy beat a plain index fund in
India, after real costs? Not "can we build a trading system". Nothing in this
repository has ever had a broker connection, an order path, or a rupee behind
it.

It was built in December 2026. The first version was written to produce an
answer rather than to be correct, and it did produce one, confidently, within
about an hour. Most of this document is the cost of that hour.

## The corrections, 26 December 2026

Five things were wrong. Four were coding errors, one was a labelling error.
Here is the sequence, with the numbers as they were reported and why each was
withdrawn.

| Reported | Sleeve | Baseline | Withdrawn because |
|---|---|---|---|
| 16:47 | 26.9% | 21.1% | Yahoo prices, and the universe was today's Nifty 100 names: survivorship |
| 16:54 | 8.5% | 7.5% | The baseline had the strategy's trend filter applied to it, and the market proxy was computed across stocks instead of across time |
| 16:59 | 7.99% | 8.77% | The engine ran on unadjusted prices, and the momentum window was 12-0 while the label said 12-1 |
| 17:00 | 4.69% | 7.85% | Nothing. These stand |

The first number deserves its own line, because it is the largest error of the
day and the easiest to make. Measured on today's Nifty 100 names the sleeve
looked like 23.7% a year. With index membership enforced at each point in time
it is 8.5%. The 15.2-point difference is the name list, not the strategy: the
stocks that survived to be in today's index are the ones that went up.

**1. The baseline was run with a filter.** The row that was supposed to be the
honest benchmark, buy and hold with no rules at all, was passing every name
through the strategy's own trend filter first. It made the market look several
points a year worse than it was, which flattered the strategy by comparison. A
benchmark that shares the strategy's filters is not a benchmark.

**2. The market proxy was computed across stocks instead of across time.** A
regime signal needs one number per date. This one averaged the wrong axis, so
the switch that was supposed to protect the downside was responding to noise.
It looked plausible for exactly that reason: an average of returns is an average
of returns whichever axis you take it on.

**3. The corporate action adjustment was built but never applied.** Splits and
bonuses were detected, and then the raw prices went into the engine anyway. A
1:1 bonus read as a 50% one-day crash, dropped out of the universe, and the
adjusted series that had been computed sat unused next to it.

**4. The momentum window was 12-0, not 12-1.** The ranking divided by the price
231 sessions ago and read the price today, which is the most recent month, the
one month the 12-1 rule exists to skip. It is a one-month reversal being
collected as if it were momentum.

**5. A row labelled "no trend filter" carried a per-stock filter.** Every row in
the table required each stock to be above its own 200-day average with positive
momentum. The only thing the "no trend filter" row removed was the market-level
switch. That per-stock filter is worth 4 to 6 points a year, and hiding it in a
label is what made an independent rebuild disagree with us for an hour.

The four coding errors were each caught by hand-checking a single number
against something outside the code: a filing, a date, an axis. The labelling
error survived all of the code review, because the code was doing exactly what
it was written to do. Nothing in the code was wrong. The sentence describing it
was. That is the one worth remembering: review finds code that misbehaves, and
it does not find code that behaves as written while the description lies about
it.

## How the numbers were re-established

- **An independent implementation**, written from the documented rules rather
  than from the code, reproduced the results to within a few tenths of a point:
  top 10 at 6.2 to 6.5% against 6.52% published, top 20 at 8.9 to 9.1% against
  8.88%, and the equal-weight baseline at 7.67% against 7.85%. The residual is
  explained by a traded-value column that moved position at the 2024 file
  format change, and by two different treatments of a handful of contaminated
  names. It changes no verdict, and it is not being chased.
- **Corporate actions were verified by hand**, against NSE filings and company
  announcements, rather than by the shape of the price move. The ten largest
  retained events were all genuine: RELIANCE 1:1 ex 28-Oct-2024 and
  07-Sep-2017, HDFCBANK 1:1 ex 26-Aug-2025, INFY 1:1 ex 04-Sep-2018, TCS 1:1 ex
  31-May-2018, BPCL 1:1 ex 21-Jun-2024, ITC 1:2 ex 01-Jul-2016, OIL 1:2 ex
  02-Jul-2024, IRCTC 1:5 record 29-Sep-2021. The four largest rejections were
  also correct: INDUSINDBK 11-Mar-2025 was derivatives accounting, IEX
  24-Jul-2025 was market coupling, ADANIENT 01-02-Feb-2023 was the Hindenburg
  report. The detector now requires a fall, exempts market-wide stress days, and
  requires the day's traded quantity to be consistent with the new share count.
  The old rule, "round ratio means split", read penny-stock circuit moves as
  bonuses: one name doubled eight times in 2019 at five paise a share, and every
  doubling halved its history.
- **One rebalance month was reproduced by hand** to six decimals.

## The verdict

The bar is not a strategy, it is a thing you can buy. Nifty 500 index fund, net
of a 0.30% direct-plan expense ratio: **13.73% a year**, maximum drawdown 30%.
Nifty 50 fund: 13.11% net. The index itself, hand-checked: 7,379.30 on
31-01-2017 to 23,871.55 on 31-12-2025, 8.91 years, 14.0763% a year gross.

The strategy, 2016 to 2025, 119 months, corporate-action-adjusted prices, 27 bp
round trip, point-in-time liquidity universe:

| Variant | CAGR | Max drawdown |
|---|---|---|
| Top 10, 12-1 momentum, both filters | 4.69% | -45.1% |
| Top 10, 12-1 momentum, per-stock filter only | 6.52% | -43.4% |
| Top 20, 12-1 momentum, per-stock filter only | 8.88% | -34.6% |
| Top 10, 6-month lookback, per-stock filter only | 0.35% | -47.2% |
| Equal-weight baseline, no filters of any kind | 7.85% | -40.8% |

The table above is one implementation, on the 2016 to 2025 window, and it is
not the last word. A second build of the same rules, on the 2017 to 2025
window, put the sleeve at 10.71% a year with a 47.3% drawdown. A third put it
at 6.2 to 9.1%. Three implementations of one rule set, spread over four points
of return, and the gap between them is not something we closed.

So the strategy lands **roughly 3 to 7.5 points a year behind the fund**,
depending on basket and on implementation, and the implementations disagree at
that level. The direction does not: nothing here clears an index fund in any
build. Maximum drawdowns ran 43 to 47 per cent across the baskets, against the
fund's 30. The equal-weight baseline, which was the old bar and which we spent
a day defending, is itself about 5.6 points behind the fund.

The closest anything came was the rules as written, with neither filter: one
independent rebuild put that about a point a year behind the fund, with a much
worse drawdown. It is also the version we never actually ran, which is the
fifth correction.

Two caveats that apply to every number above. Dividends are not adjusted, so
both the strategy and the fund are understated by roughly the dividend yield;
the comparison holds, the absolute returns are low on both sides. And a
backtest is not an edge: these are monthly decisions on one market over one
decade, which is a small sample of the situations that can happen.

Nothing in this desk was ever bought. Rs 0 of real money, no broker, no F&O,
and the forward paper book was never marked because the sleeve failed before it
started.

## What was rejected, and why

This is the section most likely to save someone a month, so it is the one worth
keeping current. The figures in it come from the 2016 to 2025 run whose levels
the later rebuilds did not reproduce; what survived is the ordering of the
variants, not their absolute returns.

- **Momentum with a trend overlay** (both filters). 4.69% a year, -45.1%
  drawdown, about 9 points behind the fund. The overlay cost return without
  buying drawdown protection: removing it raised the return and slightly
  shallowed the drawdown. A filter that only subtracts is not insurance.
- **Momentum without a trend overlay** (the rules as documented, neither
  filter). Within about a point a year of the fund, with a much worse drawdown
  than the fund's 30%. Not adopted, and worth stating plainly: we never ran it.
  The code always filtered. The number comes from an independent rebuild of the
  written rules, not from the engine.
- **A wider basket** (top 20 instead of top 10). 8.88% a year, -34.6% drawdown.
  The best variant found, and still 4.6 to 4.9 points a year behind the fund.
  Closer is not clear.
- **A shorter lookback** (6 months instead of 12-1). 0.35% a year, -47.2%
  drawdown. No edge at all, and the worst drawdown in the set.
- **The Nifty 50 universe.** The same rules on the 50 largest names, as a check
  on whether the result was a mid-cap artefact. On the 2026 replay it ran +1.39%
  against +0.02% for the Nifty 100 sleeve and +2.61% for the equal-weight
  hundred, over eleven months. That is far too short to settle anything, and the
  desk was stopped before it could. Not adopted.
- **The OpenAlgo engine as the measurement tool.** It is a self-hosted execution
  platform: 39 broker plugins, an order API, and a sandbox mode. Measuring with
  it would mean trusting its fills and its broker session, and it would put a
  live order path inside a desk that must not have one. Measuring and executing
  are separate jobs, and the second one was never ours.
- **The Groww API.** A broker API with order placement and per-symbol candle
  history: daily data back the full history, intraday about three months. A
  point-in-time universe for the whole market across ten years would take tens
  of thousands of authenticated per-symbol calls, and it is an execution path
  besides. One bulk daily file per session answers the same question.
- **Two ideas dropped before the main work.** Short-term dip buying (2-day RSI
  below 10, above the 200-day average, out on RSI above 65 or after five days)
  had no edge before costs. An index trend overlay on NIFTYBEES returned 7.6% a
  year against 12.9% for buy and hold, and one month of signal timing swung 2026
  by 17 points.

## What this repository is not

Not a trading system. No execution path, no broker connection, no order
plumbing, and nothing here can place a trade. Not a source of expected returns:
the numbers above are the output of a backtest on a private dataset, and they
are a reason to be sceptical rather than a forecast. No NSE data is included in
this repository or redistributed with it, and NSE's terms do not permit using
their files for simulated trading, so this stays private research tooling.
