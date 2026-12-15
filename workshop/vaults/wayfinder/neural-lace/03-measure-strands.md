type: experiment
status: closed 2026-12-06
blocked-by: none

## Question

What do defs-where, usage-digest and watch-ci save in live sessions, net of their rent, on the bench?

Bench rows: the recall-exam sheet with and without the defs-where hook; a neural-lace Survey with and without
`armsGHM.py --digest`; a session with watch.ci on a commit whose CI was cancelled. Look first at
`workshop/bench/benchGHM.py` and `workshop/bench/armsGHM.py`. The round-2 prover could count bytes only, so every
strand is UNMEASURED; a strand that loses here leaves the lace.

## Notes so far

- 2026-12-04, defs-where on the recall-exam asks, run as the hook (no model, no tokens): answered `forms` and
  `find_piece`, both matching the exam's key; silent on `replay` (two live files define it) and on the rule-names
  question (it names no identifier) and calls-merge (not a where question). The first run found `forms` missed: the
  prompt says "defines the function `forms`" and the hook took "function" as the name; fixed in defs_map.py (KIND)
  with two selftest prompts. Wall time per prompt: about 45 ms with no answer, about 1.3 s on a where-prompt (it
  builds the definitions index). Token saving still unmeasured: it needs bench rows with and without the hook.
- The exam's keys scan every .py under the checkout, so a session's `.claude/worktrees/` copies make each key name
  several files and the pick matches nothing. Fixed the same day: the where keys skip `worktrees` and `archived` folders. where-replay still has no single key (four live files define `replay`): the question picks one by meaning, the key cannot.
- 2026-12-05, defs-where MEASURED: recall-exam (5 questions), haiku, cloud, arm `x-defs-where` (dupes.graph +
  index.defs) against `x-defs-where~index.defs`, 2 runs a side, 10/10 RIGHT on both: 339k and 406k tokens against
  516k and 455k. `--odds`: index.defs SAVES, +31%, p 0.029. The hook stays. usage-digest and watch-ci are still
  UNMEASURED (a Survey costs ~1M tokens a run; watch-ci needs a commit whose CI was cancelled).
- 2026-12-05, watch-ci and usage-digest MEASURED (live A/B, haiku; whole write-up, raw rows and `odds.py`:
  `workshop/research/2026-12-05_lace-03-measure/README.md`). watch-ci: on 9 of 9 real red commits (cause_check.txt) it named a
  Node.js deprecation WARNING as the cause; fixed (failure annotations only, plus the failed step). Asked about CI,
  5/5 right both sides, +14% tokens with the hook (p 0.17: no saving, no loss shown). Its unprompted case is unmeasured.
  usage-digest: on the two questions that grade, 6/6 right both sides, +59% tokens with it (p 0.006): it LOSES on
  single-count questions. A third question was void (its wording allowed two counts). A full Survey is unmeasured.
  Neither is cut here: cutting a strand is Max's call.

## Resolution

Max, 2026-12-06, on the measurements above (whole write-up: workshop/research/2026-12-05_lace-03-measure/README.md):
- defs-where: kept (saves 31%, p 0.029; ticket 01).
- usage-digest: cut from the lace. The Survey step of `.claude/workflows/neural-lace.js` no longer calls
  `armsGHM.py --digest` (+59% tokens, p 0.006); the command stays, called by nothing.
- watch-ci: kept on trial (asked about CI: +14% tokens, p 0.17, no saving or loss shown; its unprompted case is
  unmeasured).
