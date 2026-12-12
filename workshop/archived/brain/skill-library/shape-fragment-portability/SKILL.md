---
name: shape-fragment-portability
description: Use this whenever a fragment in tv-shapes/shapes is meant to move to another library, to list what it imports so rewrites are known before the move. The genetic-code source is only claimed (model).
---

# shape-fragment-portability

1. Run `grep -rhoE "^(from|import) [A-Za-z_0-9.]+" tv-shapes/shapes | sort | uniq -c | sort -rn | head -20` for import counts.
2. Mark each import as standard library, sibling shape or outside package. Only the last forces a rewrite.
3. Run `ls tv-shapes/tests` and match it to the shapes so each moved fragment travels with its test.
4. Report the list. Change nothing.

Born from: outside. Lens: . Parents: skill-move-parity, peacock-tail.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 0). Its commands ran, status PASS. Not yet shown to help on a real task.
