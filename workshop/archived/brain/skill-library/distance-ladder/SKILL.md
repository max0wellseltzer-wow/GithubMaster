---
name: distance-ladder
description: Propagate uncertainty through a chain of estimates where each step's output feeds the next and adds its own error, the cosmic-distance-ladder method - linearised (delta-method) error propagation with numeric derivatives plus a seeded Monte Carlo cross-check, reporting the final value and band, each source's share of the error budget, a NONLINEAR flag when the two disagree, and AMPLIFIED rungs whose local gain blows small errors up. Use this whenever Max chains estimates (prices to returns to volatility to position size, a cost model, a forecast feeding a sizing rule, a calibration feeding a threshold) and asks how uncertain the end number is, which step contributes most, or where an error gets magnified. Pairs with fermi-estimate, vol-targeting, position-sizer and kelly-sizing.
---

# distance-ladder

Method: **the cosmic distance ladder.** Far distances can't be measured directly, so astronomers chain rungs. Parallax calibrates Cepheid variables, Cepheids (Leavitt's period-luminosity law, 1912) calibrate type Ia supernovae, and supernovae calibrate the Hubble flow. Each rung inherits every error below it and adds its own. The Hubble constant's error budget is therefore a sum over the whole ladder, and a rung with a steep response magnifies the errors under it. Propagation is the first-order delta method: var(F) = Σₖ (∂F/∂eₖ)² sdₖ² over every input and every rung's own error (from memory - verify). The derivatives are numeric, and a seeded Monte Carlo pushes sampled errors through the real chain as the check.

## The tool (ships with this skill)

`ladder.py`, pure stdlib, selftest 7/7 in ~1.5 s:

```
from ladder import propagate, report
inputs = {"daily_vol": (0.02, 0.0018), "equity": (100000.0, 0.0)}
rungs = [("ann_vol", lambda e: e["daily_vol"] * 252 ** 0.5, 0.10, True),   # own 10% model error (relative)
         ("weight",  lambda e: 0.10 / e["ann_vol"]),
         ("dollars", lambda e: e["weight"] * e["equity"])]
print(report(propagate(inputs, rungs)))
python ladder.py --selftest
```

- An input is `name: (value, sd)`. A rung is `(name, fn(env), own_sd=0, relative=False)`, and fn reads inputs and earlier rungs by name.
- Output: the value, linear sd, MC sd, MC 5-95% band, the share of variance per source (inputs and each rung's own error), and the amplification per rung, which is the rung's local gain (max |d ln out / d ln in| over the values it reads). A gain above 2 flags the rung AMPLIFIED. `nonlinear` is set when MC sd and linear sd differ by more than 20%, and then the MC band is the one to quote.
- Selftest: a sum rung gives sd exactly 0.5 for errors of 0.3 and 0.4. A product rung adds relative errors in quadrature. In the vol-target ladder, dollars come to 31,497 ± 4,265 (linear) / 4,463 (MC), the ann_vol model error carries 55% of the variance, and nothing is amplified. A rung next to a pole (x − 0.9 at x = 1, gain 10) is the only one flagged. exp() of a wide input is flagged nonlinear. Bad input (an unknown name, a negative sd, no rungs) raises.

## Uses and limits

- Use it to decide where to spend effort. The rung with the biggest share is the one to measure better. An AMPLIFIED rung is a design smell: a ratio near a pole, a difference of near-equal numbers, a threshold.
- Errors are assumed **independent and normal**. Shared inputs are handled, because the chain recomputes from them. Correlated *separate* errors are not, so name the shared cause as one input.
- The linear method is only valid locally. When `nonlinear` fires, or an input sd is large relative to its distance from a pole, trust the Monte Carlo, and MC draws that crash (a division by zero) are counted, not hidden.
- It propagates the uncertainty you declare. An unstated model error (a missing own_sd) makes the band too narrow, and the top-rung number looks more precise than it is.
- For a single product of ranged factors with no chain, fermi-estimate is simpler.
