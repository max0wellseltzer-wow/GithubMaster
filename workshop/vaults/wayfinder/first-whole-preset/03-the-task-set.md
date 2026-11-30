type: grilling
status: closed
blocked-by: none

## Question

Which real tasks stand for a long, context-heavy project, so every setting is measured on the same ones:
how many, from which repos, how long each runs, and what "finished right" means for each.

## Resolution

2026-11-22. Max: not autotrade.2, which is not being worked on; the choice was left to this session. The set,
each finished right only when code says so, with Max judging a sample:
1. Recall: answer five where-is and what-calls questions across GithubMaster. Right = matches a fixed answer key.
2. Build: add one small piece to a throwaway copy of GithubMaster with its installer and selftest. Right = the bench passes.
3. Long: one feature with tests in a pinned open-source repo, run until the context compacts at least once. Right = its tests pass.
4. Resume: finish task 3 from a handoff after /clear. Right = its tests pass; counts what re-orienting costs.

2026-11-22, task 3 built: not an open-source repo but throwaway copies of C:/Autotrade.3, which has a real test
suite and its own laws (`long-task/long-exam.toml`). The session adds Wilder RSI, a streak count and a momentum
condition group; nine hidden tests go in after it ends, then the whole suite must pass. A reference solution passes
and the repo as committed fails.

2026-11-23, task 4 built: `long-task/resume-exam.toml` (commit 98fc25e) breaks the long task with a fresh session
halfway; session 2 is told only that work was left. By 2026-11-28 workshop/bench/usage.txt holds 34 rows of this
sheet, two per run (phase 1 and 2): bare 6 runs right, lean-long 5 right, lean-long without packet.state 5 right,
solo-recall 1 wrong (measured: rows counted 2026-11-28). A second resume sheet, `read-task/wide-resume-exam.toml`
(commit c681c27), has 30 more rows, all 15 runs wrong (bare, lean-long and three syn-* arms, 3 runs each). Task 2
(build) has no sheet yet (read: no build-exam file under the vault, 2026-11-28).
