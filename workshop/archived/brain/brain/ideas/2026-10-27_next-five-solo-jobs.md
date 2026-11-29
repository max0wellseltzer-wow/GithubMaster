# Next five solo jobs (Max, 2026-10-27: "keep the 5 things in mind for when we have more memory")

Work that Claude can do without Max. Do them one at a time, because this PC can run only one heavy job at once.

1. **Re-check issues #3-#26.** For each one, find the commit or file that shows it is done, or the line that shows
   it is still open (use plan-vs-git). Give Max the list of issues that can close. Don't close any yourself.
2. **Fix the 12 gaps from fire drill 1** (brain REVIEW-2026-10-27-1706.md and commit 1067d12).
3. **N2: CI on GitHub Actions.** Run each project's checks on Linux on every push.
4. **N8: determinism audit.** Run each project twice on the same input and check that the output bytes match.
5. **Data-pool backlog** (the issue "Data pool ideas backlog: 66 ideas, 50 not finished"). Start with the
   single-source adds.

Found on 10-27: T6 ("stop the PC from sleeping") already holds on this PC. The sleep and hibernate timers are 0
(never) on the High performance plan, and the event log shows no sleep in the last 7 days. The issue only needs
closing.
