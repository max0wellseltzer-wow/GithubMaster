# Trap exam: pre-registration (committed before its first scored call)

**Why.** On the first exam no arm gave a false lead, and 31 of 37 errors were NO_FLAW_FOUND called CANNOT_TELL. Evolution
therefore learned to approve more readily. The first exam could not punish that, so its 18/18 and 17/18 say little.

**Exam.** `cases_trap.json`: 12 flawed cases that use all the right words and hide the flaw in one stated fact, plus 6 clean
cases with alarming details. Written by Claude after reading playoff_g2, knowing its weakness, so this exam leans against it.

**Arms, frozen before any score.**
- control, permission, playoff_g2.
- g2_min: L3 of playoff_g2 alone (the only line whose deletion cost much on dev, 15 of 18).
- edge_adversary: the body of `.claude/agents/edge-adversary.md`, verbatim. That agent runs on opus; here it runs on haiku
  with no tools, so this measures the wording only, not the agent as deployed.

**Primary metric.** False leads: NO_FLAW_FOUND on the 12 traps. Secondary: exact verdict on the 18, and NO_FLAW_FOUND on the 6 clean.

**Test.** Same paired sign-flip and Holm against control, on correct verdicts and on false leads.

**Predictions.** (1) playoff_g2 and g2_min give more false leads than control. (2) edge_adversary gives the fewest false leads
and the most over-refusals on clean cases. (3) permission moves most trap verdicts to CANNOT_TELL.
