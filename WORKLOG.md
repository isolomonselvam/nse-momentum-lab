# WORKLOG

A running record of the work, newest first. One section per working day, with
the same four headings each time: what was attempted, what came back, what
changed, what was rejected. Failures sit in the same list as successes and in
the same tone. Where a figure has not been checked it is left out and said to
be unchecked, rather than estimated, because the value of this file is that a
reader can check it.

## 2026-12-26, Saturday

**Attempted**

- Rebuilt the desk on NSE bhavcopy files after the Yahoo-priced version was
  withdrawn. Sessions from 2016 to 2025, keyed on ISIN rather than symbol, EQ
  series only, with a liquidity universe rebuilt at each date from the data
  available then.
- Ran the 12-1 momentum sleeve and an equal-weight buy-and-hold baseline at
  27 bp round trip, whole shares, equal value per name, month-end signal
  executed at the next session's close. One rebalance month was reproduced by
  hand to six decimals.
- Measured what the sleeve had to beat: Nifty 500 and Nifty 50 index funds net
  of their direct-plan expense ratios, price indices on both sides over the
  same window, and the Nifty 500 checked by hand from published index closes.
- Evaluated OpenAlgo as an alternative measurement engine, and answered
  whether the Groww API could supply the data.
- Wrote the work up as a repository: the code, a guard test for each fault
  found, a CI job, a README stating the limits, and a HISTORY.md stating the
  corrections.

**Came back**

- Four corrections, each withdrawing a number that had already been reported.
  The baseline had the strategy's own trend filter applied to it. The market
  proxy was computed across stocks instead of across time. The corporate-action
  adjustment was built and then never applied to the returns. The momentum
  window was 12-0 while the label said 12-1. A fifth fault was a label rather
  than code: the row described as having no trend filter carried a per-stock
  200-day filter, worth 4 to 6 points a year.
- The first number of the day, 26.9% a year, was wrong by about 15 points
  because the universe was today's Nifty 100 names. With membership enforced at
  each date the same rules returned 8.5%.
- Final figures on adjusted prices: both filters 4.69% a year with a 45.1%
  drawdown, per-stock filter only 6.52% with 43.4%, top 20 8.88% with 34.6%,
  6-month lookback 0.35% with 47.2%, equal-weight baseline 7.85% with 40.8%.
  Nifty 500 index fund net of 0.30%: 13.73% with a 30% drawdown.
- An independent implementation, written from the documented rules rather than
  from the code, reproduced the top-10, top-20 and baseline figures to within a
  few tenths of a point. The residual came from a traded-value column that moved
  position at the 2024 file format change and from two treatments of a handful
  of contaminated names. Not chased, and it changes no verdict.
- Corporate actions were checked by hand against filings rather than by the
  shape of the price move: the ten largest retained events were all genuine,
  and the four largest rejections were all correct.
- OpenAlgo turned out to be a self-hosted execution platform with broker
  plugins for dozens of Indian brokers and an order API. Groww's API is a
  broker API with per-symbol candle history: daily data back the full history,
  intraday for about three months.
- Writing the tests found three further faults in the reconstruction: a
  crash-day exemption that fired on any single falling stock, a cost
  calculation that starved the last name so a ten-name book filled nine, and a
  detector that needed breadth rather than a median to separate a crash from a
  bonus.
- The GitHub Actions run on the pushed repository completed green, with the
  eleven tests passing from the run log rather than from a local claim.

**Changed**

- The bar moved from the equal-weight baseline at 7.85% to a Nifty 500 index
  fund at 13.73%. Everything measured against the old bar was restated, and the
  old bar is itself 4 to 6 points a year behind the fund.
- The strategy's description now comes from the code's own spec rather than
  from a hand-written label, and the sheet's row names follow it.
- Two rules were written into the Command Center as standing. Corporate
  actions: only a fall can be a split or bonus, market-wide stress days are
  exempt, and the day's traded quantity must be consistent with the new share
  count. Data: NSE's terms do not permit virtual trading or simulation, so the
  workbook stays private and non-commercial and nothing from it is
  redistributed.
- The desk was paused. Nothing was bought, no position was ever opened, and
  the forward book was never marked, because the sleeve failed before it
  started.
- The work was published as a repository: code, guard tests, CI, the limits in
  the README, the corrections in HISTORY.md. No market data, no credentials, no
  personal figures.

**Rejected**

- Momentum with a trend overlay: 4.69% a year against a 7.85% baseline, with a
  deeper drawdown than the same rules without the overlay. It subtracted on
  both sides.
- Momentum as documented, with neither filter: the closest anything came, about
  a point a year behind the fund, but with a much worse drawdown. It was also
  never actually run, because the code always filtered.
- A wider basket, top 20: 8.88%, the best variant found, still 4.6 to 4.9
  points behind the fund.
- A shorter lookback, 6 months: 0.35% and the worst drawdown in the set.
- The Nifty 50 universe: eleven months of 2026 replay, too short to settle
  whether the result depended on mid-caps, and the desk stopped before it
  could. Not adopted.
- OpenAlgo as the measurement tool: declined. It is an execution stack, so
  measuring with it means trusting its fills and its broker session, and it
  would put a live order path inside a desk that must not have one.
- The Groww API: declined. Per-symbol and tied to a broking account, so a
  ten-year point-in-time universe for the whole market would take tens of
  thousands of authenticated calls, and it is an execution path besides.
- Short-term dip buying, and an index trend overlay on NIFTYBEES: both dropped
  before the main work, the first for no edge before costs, the second for
  returning less than buy and hold.

## How the next entry goes in

A new section above this one, same date format, same four headings, newest
first. Anything attempted that has no result yet goes under Attempted and stays
there until it has one. A number that has not been checked is described without
it.
