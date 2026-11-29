---
name: closing-line-value
description: Score a bet log by closing line value (devigged closing probability minus the implied probability of the price taken) with a bootstrap interval, a sign test and a per-market breakdown, paper-only research. Use this whenever Max logs paper bets or asks whether a betting method beats the closing line. Pairs with shin-devig and bootstrap-ci.
---

# closing-line-value

Mined evidence: sports betting is a named Autotrade focus area (memory `autotrade-focus-areas.md`). The closing line is the market's sharpest estimate, so a method that consistently gets better prices than the devigged close has an edge long before win/loss records can show it. CLV needs only prices, not results.

## The tool (ships with this skill)

`clv.py` - pure stdlib, selftest 8/8. It imports `shin-devig` for devigging and `bootstrap-ci` for the interval.

```
from clv import bet_clv, summarise, load_csv
bet_clv(2.10, close_book=[1.91, 1.91], pick=0)     # -> p_taken, p_close, clv, ev_at_close
python clv.py bets.csv [--method shin|power|multiplicative] [--json]
python clv.py --demo        # labelled SYNTHETIC log (no real bet log exists yet)
python clv.py --selftest
```

CSV columns:
- `market` and `odds_taken` (decimal).
- Then EITHER `close_book` (`2.10;3.40;3.60`) with `pick` (0-based), OR `close_prob`.

Per bet:
- `CLV = p_close - 1/odds_taken`
- `EV at close = odds_taken * p_close - 1`

Summary:
- mean CLV with a 95% bootstrap CI and a verdict: beats / loses to / indistinguishable from the close;
- share of bets that beat the close, with an exact two-sided binomial p;
- a per-market table.

Real run (2026-10-16): there is no real bet log anywhere under C:\Autotrade. `--demo` shows the output on a clearly labelled synthetic log of 200 bets with a planted +1 pp edge: mean CLV +0.88 pp, 95% CI [+0.59, +1.17] (beats the close), 66% beat the close.

## Uses and limits

- Paper-only research. Log paper bets with the closing book captured at the close, then run this tool.
- `p_taken` keeps the vig of the price you got, on purpose: that is the price you actually paid.
- The CI treats bets as independent. Same-game or correlated bets make it too narrow.
- A positive CLV against a soft book's close is weaker evidence than against a sharp book's close.
- The selftest checks that 20 no-edge logs stay quiet (CI covers 0 in 19/20, sign test fires in 2/20).
- Seconds per thousand bets.
