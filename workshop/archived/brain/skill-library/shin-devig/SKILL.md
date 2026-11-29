---
name: shin-devig
description: Turn a bookmaker book or a prediction-market price set into fair probabilities by solving Shin's insider model for z (bisection), reporting the overround and the multiplicative and power devig side by side. Use this whenever Max has odds or contract prices and wants the vig removed or the implied insider share. Pairs with closing-line-value and calibration-check.
---

# shin-devig

Mined evidence: prediction markets and sports betting are named Autotrade focus areas (memory `autotrade-focus-areas.md`), and the skill library had no devig function. Any odds-based comparison (CLV, calibration, cross-venue) first needs the vig taken out, and how you remove it changes the answer, mostly on longshots.

## The tool (ships with this skill)

`shin_devig.py` - pure stdlib, selftest 7/7:

```
from shin_devig import devig, shin, power, multiplicative, shin_forward
devig([2.10, 3.40, 3.60])                  # decimal odds -> overround, shin {p, z}, power {p, k}, multiplicative
devig([-150, 130], kind="american");  devig([0.62, 0.41], kind="prob")
python shin_devig.py 1.25 4.5              # table of all three methods
python shin_devig.py --selftest
```

- **multiplicative** divides each implied probability by the book sum.
- **power** solves `sum(pi^k) = 1` for k by bisection.
- **Shin** solves for z by bisection: `p_i = (sqrt(z^2 + 4(1-z) pi_i^2/S) - z) / (2(1-z))`.
- **Formulas from memory - verify.** Check them against Shin (1993) and Jullien-Salanie (1994) before quoting z anywhere public.
- The selftest plants books with Shin's forward model `pi_i = sqrt(z p_i + (1-z) p_i^2) * sum_j sqrt(...)` and recovers p and z to 1e-12 on 50 random books. That proves the code is internally consistent. It does not prove the citation.

Real run (2026-10-16) on the Polymarket 2024 election pair in `experiments/settlement_truth/polymarket_v1.csv` (Trump 0.6585, Harris 0.3485):
- Overround +0.70%, Shin z = 0.0070.
- Trump fair probability: 0.6539 multiplicative, 0.6555 power, 0.6550 Shin.

## Uses and limits

- Use it on full books: every outcome of one market, all from the same moment.
- With partial books or stale quotes, the overround is meaningless.
- Shin is undefined for an underround set (sum < 1, common with prediction-market mid prices). The tool says so and you fall back to multiplicative.
- z is a model quantity, not a measured share of insiders.
- On two-outcome books the methods differ by tenths of a percent. They matter at long odds.
- Runs instantly.
- Paper-only research when used for betting decisions.
