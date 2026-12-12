---
name: dial-sweep
description: Reads a response curve from a parameter sweep and classifies its shape (rising, falling, peak, valley, plateau, flat or jagged), with the best setting, whether it sits on an edge and how wide its near-best plateau is. Use this whenever Max sweeps a lookback, threshold or any knob and asks which value to pick. Pairs with aperture-sweep, noise-pick-force, titration and pov-core.
---

# dial-sweep

A **scale** lens: instead of one setting it looks at the whole dial. The response curve is smoothed with a centred 3-point mean, steps larger than 5% of the range are kept and their turns counted, and the curve gets one shape class. A best setting on the edge of the sweep says the true optimum may lie outside it. A narrow near-best plateau says the pick is fragile.

## The tool (ships with this skill)

`dial_sweep.py` - pure stdlib on pov-core, selftest 7/7. Reads `series` (y at x = 0..n-1, or `--opt start=.. --opt step=..`) and `items`/`table` (`--opt x=col --opt y=col`, sorted by x). `--opt goal=min` for a loss.

```
python dial_sweep.py sweep.json --opt x=lookback --opt y=sharpe
python dial_sweep.py --selftest
```
```
from dial_sweep import apply, classify   # classify(y) -> (shape, turns)
```
Example: `[dial-sweep] (items) PEAK response; best x=30; near-best plateau 40% wide`

## Uses and limits

- Use it on the table a parameter sweep prints, before naming a winner. noise-pick-force then asks whether the method picks that setting on noise too.
- It sees one knob at a time. Interactions between two knobs need a grid and epistasis-scan.
- The thresholds (5% steps, 10% extremes, 80% saturation) are heuristic. With fewer than about 8 settings, PEAK and JAGGED are rough calls.
- It does not tell you whether the best setting is real or selected from noise. Paper-only for trading sweeps.
