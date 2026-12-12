---
name: deflated-sharpe
description: Judge a Sharpe ratio after accounting for how many strategies you tried - the Probabilistic Sharpe Ratio (correcting for sample length, skew and fat tails) and the Deflated Sharpe Ratio (Bailey & Lopez de Prado), whose benchmark is the Sharpe you'd expect from the luckiest of N skill-less trials. Use this whenever Max picks a best strategy/parameter set out of many, reports a backtest Sharpe, asks "is this Sharpe real or did we just try a lot of things?", or wants a multiple-testing-honest significance level for performance. Pairs with signal-nulls, pbo-overfit, bootstrap-ci and walk-forward-split.
---

# deflated-sharpe

Test enough strategies and the best one will post a great Sharpe ratio by pure luck. The Deflated Sharpe Ratio asks a sharper question than "is this Sharpe above zero?". It asks "is it above the Sharpe the BEST of my N tries would have shown with no skill at all?". That bar rises with the number of trials and with how spread out their Sharpes were. Above 0.95 is the usual evidence threshold.

## The tool (ships with this skill)

`deflated_sharpe.py` - pure stdlib (statistics.NormalDist), selftest 7/7:

```
from deflated_sharpe import moments, psr, expected_max_sharpe, deflated_sharpe
deflated_sharpe(best_returns, trial_sharpes)   # -> {sharpe, sr0, psr_vs_zero, dsr, n_trials}
python deflated_sharpe.py --selftest
# luckiest of 100 noise strategies: PSR vs 0 = 0.992 (looks real) but DSR = 0.57 (it isn't); a real edge: DSR 0.97
```

- Sharpes are per-period, not annualized, so they match `n`. `trial_sharpes` must include EVERY configuration you evaluated, the discarded ones too. Leaving out the failures understates N and defeats the whole correction.

## Uses and limits

Run it on any "best of a search" result before believing it. It corrects for selection and for non-normal returns. It does NOT catch look-ahead leakage (`walk-forward-split`) or a biased dataset. Pair it with `pbo-overfit` for the probability that the selection itself was overfit, and promote only through `forward-score`.

## break_even_trials (inverse, added 2026-10-16)

Run the deflation backwards. Instead of "given N trials, is this Sharpe real?", ask "how many trials could I have run before this Sharpe stops being real?":

```
from deflated_sharpe import break_even_trials
break_even_trials(sharpe=0.2, n_obs=250)            # -> 8: DSR >= 0.95 up to 8 trials, below it at 9
break_even_trials(0.2, 250, skew=-0.5, kurt=6, var_trials=0.004, target=0.95)
```

`var_trials` is the spread (variance) of Sharpe across the trials. It defaults to 1/n_obs, the spread of skill-less trials of this length. The answer is 0 when even one honest trial falls short, and `max_trials` (default 1e9) when it never does. Per-period Sharpe 0.2 over 250 bars is worth only about 8 trials. Over 1,000 bars it is worth about 360,000. Compare the number with an honest count of what you actually tried, including discarded variants. If you tried more, the result is luck.
