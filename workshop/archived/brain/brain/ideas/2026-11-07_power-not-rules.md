# Power, not rules: what the 2026-11-07 observatory proved (seed, 2026-11-07)

Status: SEED (planted 2026-11-07 by cloud session 012R3CnZ; ripe for a look on 2026-11-21)

**One line.** Autotrade's binding constraint is evidence, the statistical power of each test, not its rules or its
code. Most verdicts on short series were decided by noise.

## What was measured (re-run: `python -m wild power | observatory | integrate`; records in `wild/runs/2026-11-07/`)

**What a test can see.**
- The smallest annualised Sharpe a test can detect (one-sided 5%, 80% power) is 2.486 / sqrt(years).
- 720 hourly bars: 8.7, and 15.9 out of sample.
- 13 weekly years: 0.69.

**Breadth is smaller than it looks.**
- 38 Kraken USD markets with 6-13 years of weekly history are worth **3.38** independent markets (the participation
  ratio of their correlation matrix).
- Pooled into one equal-weight book, the book's own Sharpe must exceed 1.76 out of sample to be detectable (0.93 in
  per-market units). *(Corrected 2026-11-07, part 3: a pooled book is one return series, so its Sharpe is judged against 2.486/sqrt(years); breadth raises the book's Sharpe but never shrinks its standard error. The first figures mixed book and per-market units.)*

**Nulls must keep correlation.**
- On independent random walks the gate passed 0 of 220 template verdicts.
- On whole-week shuffles of all markets together (correlation and fat tails kept), it passed **35 of 440 (8%)**.
- An independent null makes a correlated universe look cleaner than it is.
- *Corrected after the PR #110 review: the 35 were the gate leaking (its out-of-sample window overlapped selection;
  its deflated Sharpe counted correlation twice). Fixed, the same null passes 0 of 440. The lesson grows: when a
  matched null passes far above alpha, look for the leak before blaming luck.*
- *Corrected 2026-11-07, after the gate fix: that 0 of 440 came from a gate that passed nothing, not even a planted
  edge (fixed in ceee00de). On the fixed gate the same nulls pass 2 of 220 (Wilson 95% upper 3.3%; seeds 101-120 per a
  comment at `wild/runs/2026-11-07/address_four_limits_v3.py` line 60) and 3 of 220 (seeds 700-719). The lesson grows
  again: a null that passes 0 is as suspect as one that passes 8%; plant a known edge and see the gate find it before
  reading either.*

**Trials are counted by independence.**
- 560 grid rows were worth **5.5** effective trials.
- A deflated Sharpe that charges 560 is far too harsh; one that charges 1 is far too kind. Print both.

**Selecting for breadth erases single-market wins.**
- EVO scored on the median across 38 markets peaks at 0.13, below the null's luck line of 0.25.

**The trend family leans positive, and luck explains it.**
- Out of sample it was positive in 23-26 of 38 markets. PBO 0.00-0.09; Reality Check p = 0.052.
- But 1 survivor of 11 templates is what the correlated null predicts (1.25).
- H-TREND-1 is sealed with an amendment (`wild/runs/2026-11-07/hypotheses.chain.jsonl`):
  - 52 weeks gives 9-23% power (corrected; first written as about 27%);
  - 7.6 forward years at face value, about 72 years once deflated (corrected; first written as about 292 weeks);
  - a Wald SPRT can stop it earlier.
- Scored by `python -m wild score`.
- *After the review: the fixed observatory selects nothing on these 38 markets (0 of 11), and H-TREND-1's
  replication on 287 new Binance markets FAILS as sealed (book Sharpe 0.46, t p 0.107; chain seq 6).*
- *Corrected 2026-11-07, after the gate fix: "selects nothing (0 of 11)" came from the gate that passed nothing. On
  the fixed gate 3 of 11 survive on these 38 markets, all trend: vol_target_trend (H-TREND-1's template; annualised
  pooled out-of-sample Sharpe 0.90, timing p 0.021), macd_cross and trend_weight. That is after 11 templates and 560
  rows tried (the log's YIELD line: luck alone expects 0.10 survivors, up to 0.36), on a hand-picked list of "older,
  liquid" Kraken markets. No shuffled null universe reached 3; by arithmetic from the per-universe counts, not a
  logged verdict, that is a permutation p of (0+1)/(20+1), about 0.048. It does not carry to the 330 Binance weekly
  markets (0 survivors, 0 in 10 nulls), and H-TREND-1R, a raw-return t-test and not this gate, still FAILS as sealed
  (seq 6). The gate tests timing beyond each market's drift; buy-and-hold cannot pass it, by design. Suggestive, not
  established (`wild/runs/2026-11-07/address_four_limits_v3.log`, `observatory_weekly_38_v5_gate_fixed.txt`).*
- **More data, still nothing.** 9 years of Binance hourly bars see a Sharpe of 0.82 (from about 16 for a month);
  235 Binance markets are worth 30.8 independent bets once the market factor is removed. 0 survivors in either.
  *(Corrected 2026-11-07, after the gate fix: re-run on the fixed gate, still 0: hourly majors 0 of 11, 0 in 5 nulls;
  cross-sectional DEAD (UNDERPOWERED); `address_four_limits_v3.log`.)*

**wild joins Autotrade.** Its returns equal tv-tests' counted door bit for bit (`wild.integrate.to_door` is the
promotion route).

## What it changes (plan §51: GT581-GT586)

1. Every door verdict states its power first (GT581).
2. Every many-market gate is calibrated on the correlated null (GT582).
3. Breadth comes from markets that move independently: Stooq's stocks, futures and forex, after a terms reading
   (GT583). The same per-market edge (0.49) on 20 independent markets would be a book Sharpe of 2.19: 71% power in
   52 weeks (corrected; first written as about 90%).

## Lessons worth keeping

- Before trusting a null, check that it keeps what the real data has: correlation, fat tails, listing dates. An easy
  null flatters the gate.
- Changing how a gate counts after seeing the results is a forking path. The only defence is re-calibrating the new
  gate on nulls and accepting what that says.
- A sealed test can be underpowered. Amend it with a new chain entry before any forward data exists, never by editing.
