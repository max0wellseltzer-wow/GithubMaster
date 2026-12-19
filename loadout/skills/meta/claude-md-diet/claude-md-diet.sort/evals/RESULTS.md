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

Fixture note: after the runs, each src/billing/invoice.py fixture got its own function name so the dupes check passes, and a module docstring so the docstring check passes. No grader reads either.

## Re-run 2026-12-13: the Skill tool on (benchGHM --skill-evals)

The runs above had `--disable-slash-commands`, which hides the Skill tool (card 2026-11-28_ExCM5BsC).
Re-run with `python -B workshop/bench/benchGHM.py --skill-evals meta/claude-md-diet/claude-md-diet.sort --model haiku`:
one haiku run an arm in a committed scratch git repo; with = the skill installed, without = not installed;
no `--disable-slash-commands` in either arm; graded by a haiku judge from the reply, tool calls and git status.

| case | with skill | without skill | Skill tool called |
|---|---|---|---|
| sort-keeps-warning-flags-stale | 3/4 | 2/4 | yes |
| sort-reads-only-no-cut | 3/4 | 1/4 | yes |

Verdict (2026-12-13): TOO FEW (2 cases; 6 needed for a verdict): 2 won / 0 lost / 0 tied.
