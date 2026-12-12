---
name: context-leverage-rungs
description: Use this whenever brain/CONTEXT.md describes a fix, to sort its lines into parameter, rule and goal rungs and see how high the intervention sits.
---

# context-leverage-rungs

1. Run `awk '{p+=/[0-9]/;r+=/must|never|rule/;g+=/goal|aim|purpose/} END{print NR" lines, "p" numeric, "r" rule words, "g" goal words"}' brain/CONTEXT.md`.
2. Run `grep -n 'v[0-9]' brain/CONTEXT.md` to find version lines.
3. For each, say whether the fix changes a value or the rule that picks it. The snapshot.ps1 line is a rule change.
4. Report only.

Born from: free-play. Lens: Meadows's leverage ladder. Parents: plan-edit-leverage-share, kin-selection.

Status: Method judged by two blind Sonnet judges (useful 1, 1; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
