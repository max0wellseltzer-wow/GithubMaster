---
type: decisions
date: 2026-12-16T02:56:26Z
generated: { by: Max, at: 2026-12-16T02:56:26Z }
verified:
sources:
  - session_012R3CndTmSV566b4XnkkxRJ, 2026-12-16
stale_after: 
---
# Start text: cut only what is worth less than its bytes; GHM's own start limit is 6,000 B

Max, 2026-12-16 (plan task 7): do not cut anything at start that is more useful than the bytes it costs; raise the byte limit instead. GithubMaster's own SessionStart limit is 6,000 B from now on (was a 4,000 B target). Every saving that keeps or raises quality is wanted, even 2%, and each cut is proven by a paired bench run (benchGHM --exam --arm A --arm B, then --paired) before it counts. Before any paid run: say its cost and wait for Max's yes. Never loosen a grader to win a run (no jerry-rigged tests): fix the workspace instead.
