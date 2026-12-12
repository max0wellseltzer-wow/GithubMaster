---
name: mood-lens
description: Re-reads each claim of a text under an optimistic and a pessimistic prior with a log-odds update from its evidence cues and lists the conclusions whose verdict flips between moods. Use this whenever Max reads a result note and wants to know which conclusions depend on mood rather than evidence. Pairs with polarity-flip, calibration-check, skeptic-eye and pov-core.
---

# mood-lens

A VALUE lens of the point-of-view family (engine: pov-core). The same note reads as good news on a good day and bad news on a bad one. This lens reads every claim twice, once with an optimist's prior (0.7) and once with a pessimist's (0.3), and updates each by the claim's own evidence cues as likelihood ratios (sample sizes and tests push up, hedges, absolutes and too-good markers push down). Claims that flip between the two readings are MOOD-DEPENDENT, and the lens says how many LR-2 cues (such as a measured test) would settle each one.

## The tool (ships with this skill)

```
python mood_lens.py --selftest
python mood_lens.py <file|text> [--opt optimist=0.7] [--opt pessimist=0.3] [--json]
```
```python
from mood_lens import apply
[f["what"] for f in apply("verdict.md")["findings"] if f["verdict"] == "MOOD-DEPENDENT"]
```
Example: `MOOD-DEPENDENT: "Costs are small, maybe 5 bps." - accepted by the optimist (0.68), rejected by the pessimist (0.28); 2 more LR-2 cue(s) to settle it`

## Uses and limits

- The likelihood ratios are hand-set heuristics, not fitted. The output ranks claims by how mood-sensitive they are; the probabilities are illustrative.
- Cues are surface markers. A sentence with a fake sample size scores as well-evidenced.
- Paper-only where the claims are about trading results.
