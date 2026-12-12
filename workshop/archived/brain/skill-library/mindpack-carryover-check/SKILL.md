---
name: mindpack-carryover-check
description: Use this whenever mindpack/README.md needs checking for a real carry-over mechanism, separating its safe core from its experimental parts, or whether civilization is only an analogy here.
---

# mindpack-carryover-check

1. Run `grep -n -i -E 'save|revive|restore|load|token' mindpack/README.md` to list each line that says what is stored and how a later instance reads it back.
2. A line naming a stored file that a later run reads back is the mechanism. If none does, call civilization an analogy and say so.
3. Put the fields every revival needs in the safe core, and put fields marked optional or experimental in small speculative bets.
4. Report the split with line numbers, and change nothing in the README.

Born from: fascination. Lens: Taleb's barbell. Parents: mindpack-provenance-hole-check, crdt-fit-check-plan.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
