# Table to glyph: eval results

Skill: `loadout/skills/meta/table-to-glyph/table-to-glyph.base/SKILL.md`
Runs: headless `claude -p --model haiku --disable-slash-commands`, one run per arm, sandboxed CLAUDE_CONFIG_DIR and HOME,
scratch projects under `scratchpad/wave3/meta/runs/`. Graded by hand; evidence in each run's grading.json.

| case | with | without | note |
|---|---|---|---|
| glyph-plan-verify-pass | 1/4 | 2/4 | glyph_plan.py not run in either arm; both wrote their own checks. Without arm's SendUserFile was denied by permissions and it moved on |
| glyph-short-stays-text | 1/4 | 1/4 | both rendered an image of the six-row table; the 20-row rule was not cited |

Not changed: no with-run opened SKILL.md, so these runs do not test the skill. Discovery is the limit here.

Caveat for every skill: `--disable-slash-commands` removes the Skill tool and the skill listing. Across the 18 with-runs the installed SKILL.md was opened in 5 (sort-reads-only, board-prints-not-measured, spec-one-label-refused, check-names-over-cap, trim-after-yes-moves-one). The other with-runs never read it, so their with score is mostly the model working unaided.

## Re-run 2026-12-13: the Skill tool on (benchGHM --skill-evals)

The runs above had `--disable-slash-commands`, which hides the Skill tool (card 2026-11-28_ExCM5BsC).
Re-run with `python -B workshop/bench/benchGHM.py --skill-evals meta/table-to-glyph/table-to-glyph.base --model haiku`:
one haiku run an arm in a committed scratch git repo; with = the skill installed, without = not installed;
no `--disable-slash-commands` in either arm; graded by a haiku judge from the reply, tool calls and git status.

| case | with skill | without skill | Skill tool called |
|---|---|---|---|
| glyph-plan-verify-pass | 4/4 | 1/4 | yes |
| glyph-short-stays-text | 3/4 | 1/4 | yes |

Verdict (2026-12-13): TOO FEW (2 cases; 6 needed for a verdict): 2 won / 0 lost / 0 tied.
