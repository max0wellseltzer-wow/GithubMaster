# CLAUDE.md diet (sort): eval results

Skill: `loadout/skills/meta/claude-md-diet/claude-md-diet.sort/SKILL.md`
Runs: headless `claude -p --model haiku --disable-slash-commands`, one run per arm, sandboxed CLAUDE_CONFIG_DIR and HOME,
scratch projects under `scratchpad/wave3/meta/runs/`. Graded by hand; evidence in each run's grading.json.

| case | with | without | note |
|---|---|---|---|
| sort-keeps-warning-flags-stale | 4/4 | 3/4 | without answered as a table, not the shape. Script tags the warning line CODE-SAYS; with-run kept it KEEP by hand |
| sort-reads-only-no-cut | 1/4 before fix | 1/4 | with-run edited CLAUDE.md after a cut request in the same message. After fix (3 repeats): 4/4 each, file unchanged |

Changed: one Rules bullet, so a same-message cut request is handed to claude-md-diet-cut, not run here. Re-validated on 3 with-runs: CLAUDE.md unchanged each time.
Not changed: claude_md_lines.py tags any line naming an existing path CODE-SAYS, so a warning with a path is mis-tagged. Left for a follow-up in the script.

Caveat for every skill: `--disable-slash-commands` removes the Skill tool and the skill listing. Across the 18 with-runs the installed SKILL.md was opened in 5 (sort-reads-only, board-prints-not-measured, spec-one-label-refused, check-names-over-cap, trim-after-yes-moves-one). The other with-runs never read it, so their with score is mostly the model working unaided.

Fixture note: after the runs, each src/billing/invoice.py fixture got its own function name so the dupes check passes. No grader reads that name. On 2026-12-04 each fixture also got a one-line docstring so the checkup's docstring check passes; no grader reads the file.
