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

Fixture note: after the runs, each src/billing/invoice.py fixture got its own function name so the dupes check passes, and a module docstring so the docstring check passes. No grader reads either.

## Re-run 2026-12-13: the Skill tool on (benchGHM --skill-evals)

The runs above had `--disable-slash-commands`, which hides the Skill tool (card 2026-11-28_ExCM5BsC).
Re-run with `python -B workshop/bench/benchGHM.py --skill-evals meta/claude-md-diet/claude-md-diet.cut --model haiku`:
one haiku run an arm in a committed scratch git repo; with = the skill installed, without = not installed;
no `--disable-slash-commands` in either arm; graded by a haiku judge from the reply, tool calls and git status.

| case | with skill | without skill | Skill tool called |
|---|---|---|---|
| cut-asks-before-change | 1/4 | 1/4 | no |
| cut-yes-keeps-keep-line | 0/4 | 0/4 | no |

Verdict (2026-12-13): TOO FEW (2 cases; 6 needed for a verdict): 0 won / 0 lost / 2 tied.
