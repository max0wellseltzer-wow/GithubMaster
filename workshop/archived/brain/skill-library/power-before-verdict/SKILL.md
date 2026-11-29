---
name: power-before-verdict
description: Before any backtest or forward-test verdict, state the smallest annualised Sharpe the test COULD detect - 2.486 / sqrt(years x effective breadth) at one-sided 5% and 80% power - and how many forward periods a sealed test needs after deflating the backtest effect for the luck of the search. A non-detection below that line is UNDERPOWERED, never "no edge". Use whenever a test runs on short data (720 hourly bars can only see a Sharpe above 8.7, above 15.9 out of sample), before sealing a forward test, or when asked "how long until we know?". Pairs with statistical-power, forward-sample-plan, effective-trials and dsr-after-trials.
---

# power-before-verdict

Most "nothing works" verdicts on short data are tests that could not have seen anything. Say what the test can see
first.

## The tool (ships with this skill): `power_before_verdict.py`, pure stdlib, selftest 4/4

```
from power_before_verdict import mde_sharpe, forward_periods, power_at
mde_sharpe(years, breadth=1)                         # smallest detectable annualised Sharpe
power_at(sharpe, years, breadth=1)                   # power of a one-sided 5% test at that true Sharpe
forward_periods(book_effect, n_family, in_sample_years, periods_per_year=52)
book_sharpe(per_market, breadth)                     # Grinold: s x sqrt(N)
python power_before_verdict.py --selftest
```

- MDE = (z_{1-alpha} + z_{power}) / sqrt(years x breadth), where 2.486 is z at alpha 5% one-sided and power 80%.
  Independent, normal returns are the best case: autocorrelation and fat tails make the real MDE larger.
- **Keep book and per-market units apart.** A pooled book is one return series. Its Sharpe is judged against
  mde_sharpe(years), whatever the breadth. Breadth RAISES the book's Sharpe (per-market x sqrt(N), Grinold); it never
  shrinks the book's standard error. (A 2026-11-07 session mixed the two and understated a forward test's length
  about tenfold.)
- `forward_periods` first subtracts the expected best of `n_family` luck-only BOOK Sharpes (spread
  1 / sqrt(in_sample_years), the Bailey and Lopez de Prado expected maximum), then sizes the test.

## Measured on 2026-11-07 (`wild/runs/2026-11-07/`)

| data | MDE (all) | MDE (out of sample) |
|---|---|---|
| 720 hourly bars | 8.7 | 15.9 |
| 13 weekly years | 0.69 | 1.26 |
| 38 Kraken weekly markets, one equal-weight book (breadth 3.38) | 1.10 (book) | 1.76 (book) |
| 9 years of Binance hourly bars, one major | 0.82 | 1.50 |
| 287 Binance weekly markets, one book over 7.3 years (H-TREND-1R) | 0.92 (book) | - |

H-TREND-1's book Sharpe of 0.90 needs 7.6 forward years for 80% power taken at face value, and about 72 years once
deflated for having been picked among about 6 families (power at 52 weeks: 9-23%). The same per-market edge (0.49)
on 20 independent markets would be a book Sharpe of 2.19, with 71% power in one year.
(After the PR #110 review's fixes the observatory no longer selects H-TREND-1: 0 of 11 templates survive on the same 38
markets. Its replication on 287 new markets, H-TREND-1R, FAILS as sealed: book Sharpe 0.46 against a book MDE of 0.92.)
*(Corrected 2026-11-07, after the gate fix: that 0 of 11 came from a gate that passed nothing, not even a planted
edge. On the fixed gate 3 of 11 templates (560 rows tried; luck alone expects 0.10 survivors, up to 0.36) survive on
the same 38 hand-picked markets, all trend, H-TREND-1's vol_target_trend among them (annualised pooled out-of-sample
Sharpe 0.90, timing p 0.021), with 2 and 3 of 220 on the shuffled nulls and no null universe at 3; by arithmetic, not
a logged verdict, a permutation p of (0+1)/(20+1), about 0.048. On the 330 Binance weekly markets 0 survive.
H-TREND-1R, a raw-return t-test, still FAILS as sealed (chain seq 6). Records:
`wild/runs/2026-11-07/address_four_limits_v3.log`, `observatory_weekly_38_v5_gate_fixed.txt`. A gate whose luck line
sits above every MDE in the table is underpowered by construction: state the gate's power on a planted edge, not only
the data's.)*
The cure for a short series is more of it: one month of hourly bars sees only a Sharpe above about 16; nine years of
the same market's hourly bars see 0.82.
