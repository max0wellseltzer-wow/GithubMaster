---
name: lock-preflight
description: Before any action that cannot be undone - locking a CONFIRM card, pushing a pre-registration, appending to a chain, enabling a scheduled task - print what it will cause and where every parameter came from. From a card JSON (draft or locked) plus its PREREGISTRATION file it computes TIME TO VERDICT (needed firings / firing rate) against every wait the prereg promises, the PASS BAR change for every other CONFIRM card (0.05 / number of CONFIRM cards) and which ones the lock under-sizes, flags any value copied from a tests/ fixture (FIXTURE_COPY), tags every cost by role - FEED venue vs EXECUTION venue vs REFERENCE - and lists card values the prereg never states. Use this whenever Max or a session is about to lock a card, run `cards create` / `confirm_route lock`, push a preregistration, size a test, quote an expected wait, or pick a fee or slippage figure, even if nobody says "preflight". Pairs with pre-register, forward-pipeline, sprt-sequential, market-impact and date-duration-claims.
---

# lock-preflight

Where it came from (session beadd1d3, 2026-10-19). CF1 was locked with
`"power": {"times": 100, "assets": 1, "rho": 0.5, "gap_noise": [0.12, 0.08], "seed": 11}` - inputs copied from a
test fixture of the Brier power model into a returns strategy. After the lock, `ready` printed `"need_times": 1901`.
Claude: "because of a mistake of mine its one look is about 6 years away instead of the 4 to 8 months I told you".
The fix cost an amendment, a second card (CF2) and halved the pass bar of every card (0.05 to 0.025). The same hour
Claude priced the card's cost from Gemini's base-tier taker fee (1.2%); Max: "how tf would gemini's base-tier taker
fee be relivent?" - Gemini is only the price feed. This skill folds in the cost-role tag (skill idea #17).

## Procedure

1. Write the card content (draft JSON) and the PREREGISTRATION file first, as pre-register says.
2. Run the preflight (below) with the cards dir, the tests dir and a firing rate. Prefer `--fires FILE` (timestamps
   of the signal's real firings) over a rate stated in prose; the tool says which one it used.
3. Read the CONSEQUENCES block to Max in plain words: time to verdict, the new pass bar, which locked cards it
   under-sizes. A lock is OK only on `VERDICT CLEAR`, or `REVIEW` with every WARN answered in the prereg.
4. `BLOCK` means do not lock: fix the card or the prereg (a wrong wait, a fixture copy, a feed-venue fee, an
   alpha that is not the post-lock threshold) and run it again.

## The tool

```
python lock_preflight.py CARD.json --prereg PREREG.md --cards-dir tv-tests/data/cards --tests tv-tests/tests
python lock_preflight.py DRAFT.json --harness C:/Autotrade/tv-tests --fires fires.csv   # derive required_times
python lock_preflight.py CARD.json --rate-per-year 296 --exec-venue Alpaca --feed-venue Gemini --json
python lock_preflight.py --selftest                                                       # 16 checks
```

Pure stdlib, read-only. `--harness` imports `harness.cards.required_times` with bytecode writing off (nothing is
written into the repo). Exit 1 on BLOCK. Findings: WAIT_MISMATCH / WAIT_MATCH, UNDERSIZED_AFTER_LOCK,
ALPHA_MISMATCH, FIXTURE_COPY (2+ keys of one card dict equal one test dict literal), PRODUCTION_DEFAULT (the same
values are also a literal in the project's own code, e.g. `cards.DEFAULT_REGIME`: no leak), FIXTURE_VALUE (NOTE),
COST_FROM_FEED_VENUE, COST_REFERENCE, COST_EXECUTION, COST_UNSOURCED, COST_DIFFERS_FROM_PARENT, FEED_FEE_NOT_USED,
UNSTATED, POWER_MODEL_NOT_GATE, RATE_UNKNOWN, SIZE_UNKNOWN.

## Receipt (real data, 2026-10-19, read-only)

`lock_preflight.py tv-tests/data/cards/c1fc85354064.json --prereg PREREGISTRATION_CF1_2026-10-19.md --cards-dir
tv-tests/data/cards --tests tv-tests/tests` (NOTE lines omitted):
```
  TIME TO VERDICT: 6.4 years (binding: required_times)
  PASS BAR: CONFIRM cards before this lock 1; threshold 0.05 -> 0.025 for every CONFIRM card (resolvable with 1000 nulls: True)
  BLOCK WAIT_MISMATCH: prereg says 'about 4 to 8 months', computed 6.4 years
  OK    WAIT_MATCH: prereg says 'about 6.4 years', computed 6.4 years
  BLOCK FIXTURE_COPY power: keys ['gap_noise', 'rho', 'seed'] equal one test dict at C:\Autotrade\tv-tests\tests\test_card_power.py:53
  OK    PRODUCTION_DEFAULT regime: keys ['choppy_adx_below', 'min_share'] equal test AND code literals (code: C:\Autotrade\tv-tests\harness\cards.py:47); a default, not a leak
  OK    COST_REFERENCE cost_per_trade = 0.001: no execution venue chosen; source: Binance [Binance=REFERENCE] (same as parent (0.001))
  OK    FEED_FEE_NOT_USED (prose) = 0.012: the feed venue's fee 1.2% is named and not used
  WARN  UNSTATED: power.gap_noise = [0.12, 0.08] is not stated by name in the prereg
VERDICT BLOCK
```
Both real CF1 bugs are caught (the wait, the fixture power), and the amendment's "6.4 years" matches. The same run
on CF2 (`b1d25678728f`) gives `TIME TO VERDICT: 6.9 months`, `WAIT_MATCH ... 'about 7 months'`,
`UNDERSIZED_AFTER_LOCK: card c1fc85354064 (brier) sized at alpha 0.05 ...; its pass bar becomes 0.025` and
`VERDICT REVIEW`. With `--harness C:/Autotrade/tv-tests` on CF2's bare content it derives `required_times 171`, the
locked number.

## Uses and limits

- The firing rate from prose is a claim, not a measurement; the tool labels it so. Use `--fires` when a signal log
  exists.
- Time to verdict counts firings; overlapping trades and gaps make the real wait longer, never shorter.
- The fixture scan reads Python literals only (dicts, keyword args, `NAME = literal`) in the dirs given; values built
  at run time are invisible. Common values (0, 1, 0.8, 0.05, ...) are ignored.
- UNSTATED is a co-occurrence heuristic (name token and value in one bullet, parent key in its context); a
  coincidental match can hide an unstated value (CF1's `power.times = 100` matches the amendment's "need_trades 100").
- Venue roles come from venue names in the same bullet as the cost; a fee sourced from a venue the tool does not
  know is COST_REFERENCE "stated without a venue".
- It does not check that a dry run equals the lock inputs; run the project's own dry run for that.
