---
name: lean-experiment-feedback
description: Use this whenever you need to see which lean experiments in the brain note have no recorded result, and who would change behavior if that result reached them.
---

# lean-experiment-feedback

1. Run `grep -c "^- " brain/ideas/2026-10-31_lean-experiments.md` to count the listed experiment lines.
2. Run `grep -n -i "result\|outcome\|happened" brain/ideas/2026-10-31_lean-experiments.md | cut -c1-160` to find lines that record a result.
3. Name the person who would act on each missing result, then check the single-trial claim with `grep -n -i "one trial" brain/ideas/2026-10-31_lean-experiments.md`. Edit nothing.

Born from: fascination. Lens: Meadows on information flows. Parents: access-check, lean-guide-cold-return-price.

Status: Method judged by two blind Sonnet judges (useful 2, 1; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
