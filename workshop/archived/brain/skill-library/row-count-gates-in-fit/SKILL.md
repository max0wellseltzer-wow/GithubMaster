---
name: row-count-gates-in-fit
description: Finds places in tv-blend/tv_blend/ratios_fit.py that act on a raw row count, where repeated observations could pass a gate or shift a weight. Use this whenever a fitted ratio or audit verdict rests on how many rows a window held.
---

# row-count-gates-in-fit

1. Take the claim with `grep -Hn resolved_distinct tv-forge/tests/test_calibration_repeats.py`, where repeats of one statement count once.
2. Run `grep -HnE '/ *len\(|len\([^)]*\) *[<>]=?' tv-blend/tv_blend/ratios_fit.py | grep -vF 'set('`.
3. Each printed line is a fit or audit forced to act on a raw count.
4. Read upstream and state separately the facts, the risk and whether rows are distinct by then.
5. No output means no gate of this form.

Born from: market-fire. Parents: gate-registry, swiss-cheese.

Status: Read and kept by a living Claude (useful 2, fascinating 2): asks whether fits act on raw rows when repeats may inflate them, a real error class in trading code; needs reading upstream. Commands checked, status PASS. Not yet shown to help on a real task.
