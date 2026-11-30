# Recipe: a lead and cheap helpers

**Use it:** work across several folders, or reading too wide for one context.
**Why:** a lead that reads cards and short reports, never source files, keeps its own context small; helpers on a
cheaper model do the wide reading. The preset `lead-helpers` is this way of working
(`python -B loadout/presets/presetGHM.py show lead-helpers`).
**Measured (ticket 24, 2026-11-28):** as a preset it did not pay: -1% against bare on the four-folder wide task,
and its sonnet lead started no helper in 6 of 6 runs. So it is in `experiments/helpers/`. The way of working below
still holds when a lead is told to use helpers (one run, Nov 24: lead $0.060 + helper $0.022 vs $0.206 alone);
start the helpers yourself, the steps alone do not make a lead do it.

## Steps

1. Lead: find the subtrees with cards (`fractal.py find` / `open`), not with reads.
2. One helper per subtree, each with a narrow brief: goal, paths, what to return. Ask for a CARD back:
   a few lines, `RESULT / FILES / OPEN`, file:line for every claim.
3. Read each card. Open a helper's whole report only if its OPEN line is not `none`.
4. Decide and edit yourself, reading only the files the cards named.
5. Helpers never commit; the lead commits once, after the gate.

## Traps

- A helper given your guess comes back agreeing with it. Give it the question, not your answer.
- A helper's report is a lead to check, not proof (first-whole-preset/MAP.md: "A session's report of its own
  work is a lead to check").
