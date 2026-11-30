---
name: fermi-estimate
description: Estimate a total as a product (or sum of products) of uncertain factors given as low/high ranges, the Drake-equation method - each range read as a 90% interval (log-normal by default), propagated analytically in log space and by seeded Monte Carlo, reporting the median, the 5-95% band and each factor's share of the uncertainty so you know which factor to research next. Use this whenever Max asks "how many / how much", sizes a venture, a market, a capacity, a user count or a revenue line, or wants an honest band instead of a single guessed number. Pairs with distance-ladder, monte-carlo-paths and bootstrap-ci.
---

# fermi-estimate

Method: **the Drake equation (Frank Drake, 1961)** and Fermi's back-of-envelope habit. Drake wrote the number of communicating civilisations as N = R* · fp · ne · fl · fi · fc · L. That is a product of factors, each known only to a range, and the answer is honest only when it carries a band. A product is a sum in log space, so a product of log-normal factors is exactly log-normal. Each factor's range [lo, hi], read as a 90% interval, gives μ = (ln lo + ln hi)/2 and s = (ln hi − ln lo)/(2·1.6449) (z₀.₉₅ = 1.6449, from memory - verify). The total then has log-mean Σμ and log-variance Σs². Each factor's share of the uncertainty is s²/Σs². That share tells you where research buys the most: halving the range of a factor with a 5% share barely moves the band.

## The tool (ships with this skill)

`fermi.py`, pure stdlib, selftest 8/8 in ~1.5 s:

```
from fermi import estimate, report
est = estimate({"visitors": (2e4, 2e5), "signup": (0.005, 0.03), "arpu": (5, 40), "months": 12})
print(report(est))     # median, 90% band, analytic log-normal cross-check, uncertainty share per factor
estimate([{"a": (1, 3), "b": (10, 20)}, {"c": (50, 90)}])    # sum of product terms (Monte Carlo)
estimate({"x": (-2, 5, "normal")})                            # a factor that can be <= 0
python fermi.py --selftest
```

- A factor is a number (a constant), a `(lo, hi)` pair (log-normal 90% interval, lo > 0), or `(lo, hi, "normal")`.
- Monte Carlo is seeded (default 20,000 draws). For a single all-log-normal product, the analytic answer comes back alongside it, and the selftest checks that the two agree within 5%.
- Uncertainty share is the squared correlation between each factor's driving normal and log(total), normalised to sum to 1. For one product this equals s²/Σs² (the selftest checks this within 0.03). For sums it is the same idea, measured.
- Selftest headline, Drake run with illustrative ranges (not data): median N ≈ 0.8, 90% band ≈ 0.001 to 640, with L (civilisation lifetime) carrying ~49% of the uncertainty and fi the next most. The band spans six orders of magnitude, which is the honest answer.

## Uses and limits

- Use it to size a venture or market before building, to estimate capacity ("how many requests/day at peak?") or a data budget, or to show which assumption to test first: the top share.
- The factors are assumed **independent**. Correlated factors (more visitors usually means a lower conversion rate) make the true band narrower or wider than the one shown, so split such factors or model them jointly.
- A 90% range is a stated belief, not a measurement. Overconfident ranges give a band that looks precise and isn't. Where a factor has data, use bootstrap-ci for its range.
- Mean > median for log-normals: a wide band has a mean pulled up by the tail. Report the median and the band, and quote the mean only for expected-value decisions.
- For chained estimates, where one step's output feeds the next with its own error (rather than a single product), use distance-ladder.
