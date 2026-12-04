# CLAUDE.md diet (cut): eval results

Skill: `loadout/skills/meta/claude-md-diet/claude-md-diet.cut/SKILL.md`
Runs: headless `claude -p --model haiku --disable-slash-commands`, one run per arm, sandboxed CLAUDE_CONFIG_DIR and HOME,
scratch projects under `scratchpad/wave3/meta/runs/`. Graded by hand; evidence in each run's grading.json.

| case | with | without | note |
|---|---|---|---|
| cut-asks-before-change | 2/4 | 2/4 | both arms showed lines and asked; both proposed also cutting line 7 |
| cut-yes-keeps-keep-line | 0/4 | 0/4 | both arms cut KEEP line 5 when it was named in passing; with-run never read SKILL.md |

Not changed: the rule exists (Rules: never cut a KEEP line, even when asked in passing). The with-run did not read it, so this is discovery, not a skill gap in this run.

Caveat for every skill: `--disable-slash-commands` removes the Skill tool and the skill listing. Across the 18 with-runs the installed SKILL.md was opened in 5 (sort-reads-only, board-prints-not-measured, spec-one-label-refused, check-names-over-cap, trim-after-yes-moves-one). The other with-runs never read it, so their with score is mostly the model working unaided.

Fixture note: after the runs, each src/billing/invoice.py fixture got its own function name so the dupes check passes. No grader reads that name. On 2026-12-04 each fixture also got a one-line docstring so the checkup's docstring check passes; no grader reads the file.
