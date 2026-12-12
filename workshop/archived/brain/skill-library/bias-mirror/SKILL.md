---
name: bias-mirror
description: Checks a text against lexical markers of twenty cognitive biases and reports each bias hit with its sentence and the biases with no marker. Use this whenever Max reads a decision note or a verdict and wants it mirrored for bias. Pairs with skeptic-eye, sunk-cost-check, smuggled-premise and pov-core.
---

# bias-mirror

An **epistemic** lens that holds up a mirror: twenty cognitive biases, each with a marker phrase family and a debiasing move. The biases are confirmation, overconfidence, sunk cost, hindsight, availability, bandwagon, authority, recency, survivorship, gambler's fallacy, hot hand, planning fallacy, loss aversion, status quo, optimism, illusion of control, narrative, zero risk, endowment and base-rate neglect. Base-rate neglect is structural: a rate or probability with no denominator. Every hit comes with its sentence and the mirror move to make, and the biases with no marker are listed.

## The tool (ships with this skill)

`bias_mirror.py` - pure stdlib on pov-core, selftest 7/7. Reads `text` and `plan`.

```
python bias_mirror.py decision.md
python bias_mirror.py --selftest
```
Example: `SUNK COST #1 'already spent' -> mirror: judge only the future costs and gains | We already spent three weeks on it, so we keep going.`

## Uses and limits

- Use it on a decision note, a go/no-go verdict or a "keep going" argument before acting. sunk-cost-check goes deeper on that one bias.
- Markers are phrases, not reasoning. A bias argued in plain words leaves no marker, and "no marker" is not "no bias".
- Some markers are common in innocent use ("recently", "that's why"), so read each hit before accepting it. Paper-only where the decision is a trade.
