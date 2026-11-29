---
name: skeptic-eye
description: Grades each claim's strength from its evidence markers (numbers, sources, tests, measured verbs) against its hedges and bare assertions, and lists the most confidently stated claims with the weakest support. Use this whenever Max is about to trust a report, a backtest write-up or another session's findings. Pairs with pov-core, doubt-mind, source-labels and smuggled-premise.
---

# skeptic-eye

An **epistemic** lens: each sentence gets two scores. STATED confidence counts absolutes, certainty words and exclamation marks, and hedges lower it. EVIDENCE counts numbers with units, a named source or file, measurement verbs and sample sizes, and hearsay ("they say") or filler ("somehow", "etc.") lower it. The grade A-F comes from the evidence score. The gap (stated minus evidence) ranks the claims a skeptic attacks first.

## The tool (ships with this skill)

`skeptic_eye.py` - pure stdlib on pov-core, selftest 7/7. Reads `text` and `plan`.

```
python skeptic_eye.py report.md
python skeptic_eye.py --selftest
```
```
from skeptic_eye import apply, grade_claim   # grade_claim(sentence) -> (stated, evidence, absolutes, hedges, numbers)
```
Example: `[skeptic-eye] (text) 3/7 claims state more than they show; most exposed #7 (grade F, gap +7); grades C:2 D:1 E:2 F:2`

## Uses and limits

- Use it on any write-up before relaying its numbers. It shows where to look, and doubt-mind or numbers-pass do the checking.
- It counts markers. It does not check them: a made-up number with a fake file name grades well. Bare years are not counted as evidence.
- Paper-only where the claims are about trading.
