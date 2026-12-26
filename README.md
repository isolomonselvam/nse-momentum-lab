# nse-momentum-lab

A small, testable backtest kit for Indian cash equities, written after a day in
which five separate errors produced a confident and wrong answer. The code is
unremarkable on purpose. What matters is that every rule can be pointed at a
test that fails if the rule changes.

**What it is for, in one line:** a measurement instrument for testing whether a
strategy beats an index fund. It is not a trading system. It has no execution
path and no broker connection, and nothing in it can place an order.

No market data is included in this repository. You fetch your own (see below).

## What this is

A research harness for rules-based long-only equity strategies on NSE:

- `panel.py` — builds a price and turnover panel keyed on **ISIN**, not symbol.
  A rename splits a symbol's history in two; an ISIN survives renames.
- `corporate_actions.py` — detects splits and bonuses by **evidence**, not by
  the shape of the price move.
- `universe.py` — a point-in-time liquidity universe, rebuilt every session
  from data available at that moment.
- `strategy.py` — the strategy spec, its momentum ranking, and a label guard
  that refuses to describe a strategy as something its flags do not say.
- `backtest.py` — rebalance mechanics and the cost model.
- `metrics.py` — CAGR, drawdown, Sharpe.

## What this is not

Be clear about the limits before using any number that comes out of it.

- **The universe is a liquidity screen, not historical index membership.** Free
  sources do not publish point-in-time Nifty membership. `liquidity_universe`
  ranks by trailing traded value, which is reproducible and does not look
  ahead, but it is not "the Nifty 100 of the day" and it will not match one.
- **Dividends are not adjusted.** Returns are price returns. Both a strategy
  and its benchmark are understated by roughly the dividend yield, so a
  comparison is fair but an absolute return is not.
- **Corporate actions below 25% are not handled.** The detector scans for moves
  larger than 25%. A small bonus (say 1:10) passes through unadjusted and
  understates that name's return slightly.
- **Consolidations are not inferred.** Only falls are treated as actions.
- **No intraday data, no impact model.** Fills are assumed at the next
  session's close for the whole order.
- **The data licence matters.** NSE's terms do not permit using their files for
  simulated or virtual trading. Treat this as private research tooling, do not
  redistribute the data, and check the current terms yourself before relying on
  any of it.

## The five bugs, and the tests that guard them

These five tests are not coverage. They are scars. Every one of them exists
because a number was reported on 26 December 2026 and was later found to be
wrong, and each test is written so that the same mistake cannot come back
quietly. A test that cannot name the wrong number it would have caught does not
belong in this file. When you add a rule to the strategy, add its scar at the
same time, not afterwards.

Each of these shipped, and each produced a number that was reported before it
was caught. They are the reason this repository exists.

| Bug | What it did | Test |
|---|---|---|
| A baseline ran with the strategy's trend filter applied | The "honest benchmark" was market-timed and understated the market by several points a year | `TestBaselineAppliesNoFilters` |
| The market proxy was computed across stocks instead of across time | The regime signal was noise, so a filter that was supposed to protect the downside did nothing coherent | `TestMarketProxyIndexedByTime` |
| The engine was handed the raw price array after adjustment | Splits were detected and then never applied, so a 1:1 bonus read as a 50% crash | `TestEngineReceivesAdjustedPrices` |
| Momentum used `close_t / close_{t-231}` while the label said 12-1 | The most recent month leaked into the signal, which is the one month the rule exists to skip | `TestMomentumWindow` |
| A row labelled "no trend filter" was produced by code that filtered | The variant was reported as filter-free when it was not; the filter was worth 4 to 6 points a year | `TestLabelMatchesFlags` |

The corporate action detector also had to be rebuilt: it originally called any
round-ratio move a split or bonus, which read penny-stock circuit moves (one
name doubled eight times in 2019 at five paise a share) and genuine crashes as
corporate actions. The rule is now evidence: only a fall qualifies, a broad
market stress day is exempt, and the traded quantity must be consistent with
the new share count.

## Running it

```bash
python3 -m pip install -r requirements.txt
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

There are no dependencies beyond numpy, and no network access in the tests.

## Getting data

Nothing is bundled. NSE publishes a daily bhavcopy; fetch it yourself and
respect their terms.

```bash
python3 scripts/fetch_bhavcopy.py --from 2024-01-01 --to 2024-12-31 --out data/
```

The parser you write for these files handles two formats: the unified one
(2024 onward) and the older ISIN-bearing one. Watch the column that means
"traded value". It moved when the format changed, and reading the wrong column
silently changes every universe ranking downstream. That fault was found on the
same day as the five above and has no guard test here, because the parsing
lived outside this repository.

## A worked example

```python
from nselab import Panel, StrategySpec, liquidity_universe, run, summarise

spec = StrategySpec(top_n=10, use_per_stock_trend=True, use_market_regime=False,
                    label="12-1 momentum, per-stock trend filter")
spec.validate_label()

result = run(panel.close, spec, lambda i: liquidity_universe(panel, i),
             market_regime=regime, start_idx=250,
             rebalance_idx=month_ends, cost_bps_round_trip=27)
print(summarise(result.equity, start=250))
```

Quote the filters from `spec.describe()` and never from a hand-written string.
That is the whole lesson of the fifth bug.

## Licence

Code: MIT. Data: not included, and not redistributable.
