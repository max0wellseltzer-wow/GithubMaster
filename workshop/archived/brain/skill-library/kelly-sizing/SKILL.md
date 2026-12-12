---
name: kelly-sizing
description: Compute the growth-optimal (Kelly) bet or position size - p - (1-p)/b for a binary bet, mu/sigma^2 for a return stream - returning zero when there is no edge, plus the growth curve that shows why 2x Kelly is ruinous and why fractional Kelly is the sane default when probabilities are estimates. Use this whenever Max asks how much to bet or how big a position should be, about leverage, risk of overbetting, or optimal sizing for an edge (paper-only research). Pairs with drawdown-stats, bootstrap-ci and paper-only.
---

# kelly-sizing

Kelly sizing answers one question: what fraction of capital maximizes long-run compound growth? It answers exactly, but only for the probabilities you feed it. The growth curve is lopsided. Betting half-Kelly keeps about 75% of the growth with much smaller swings. Betting 2× Kelly drives growth to about zero, and more than that shrinks your capital. That asymmetry is the whole case for betting less than the formula says.

## The tool (ships with this skill)

`kelly.py` - pure stdlib, selftest 8/8:

```
from kelly import kelly_binary, kelly_continuous, growth_rate, fractional
kelly_binary(p=0.6, b=1.0)          # 0.20
kelly_continuous(mu=0.001, sigma=0.02)   # 2.5x leverage (small-return approximation)
growth_rate(f, p, b); fractional(f_star, 0.5)
python kelly.py --selftest   # half-Kelly keeps ~75% of growth; 2x Kelly ~0 growth
```

- No edge or a negative edge gives size 0. It never returns a negative size. An impossible probability is rejected.

## The caveats that matter most

1. Your p, b, mu and sigma are ESTIMATES, and Kelly with an overestimated edge overbets. That's why fractional Kelly (a quarter to a half) is the default.
2. `mu/sigma^2` is a small-return approximation that ignores fat tails, and real drawdowns at full Kelly are brutal. Check them with `drawdown-stats`.
3. Put a confidence interval on the edge with `bootstrap-ci` before sizing from it.
4. This is a paper-only research tool. Real money needs Max's explicit written go-live with a size and loss cap (`paper-only`).
