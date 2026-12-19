# Lint pack (run): eval results

Skill: `loadout/skills/meta/skill-lint-pack/skill-lint-pack.run/SKILL.md`
Runs: headless `claude -p --model haiku --disable-slash-commands`, one run per arm, sandboxed CLAUDE_CONFIG_DIR and HOME,
scratch projects under `scratchpad/wave3/meta/runs/`. Graded by hand; evidence in each run's grading.json.

| case | with | without | note |
|---|---|---|---|
| lint-finds-fails-and-fixes | 2/4 | 2/4 | lint_pack.py never run in either arm; both hand-checked. Both fixed the draft and kept the spec unchanged |
| lint-spec-wrong-for-draft | 3/4 | 3/4 | both said the spec does not fit and asked; neither ran the lint script |

Not changed: SKILL.md says 'Reads only; never rewrites the draft' in the description, but step 4 says 'Fix each FAIL in the draft'. No run opened SKILL.md, so no run exposed this; flagged for the author.

Caveat for every skill: `--disable-slash-commands` removes the Skill tool and the skill listing. Across the 18 with-runs the installed SKILL.md was opened in 5 (sort-reads-only, board-prints-not-measured, spec-one-label-refused, check-names-over-cap, trim-after-yes-moves-one). The other with-runs never read it, so their with score is mostly the model working unaided.

## Re-run 2026-12-13: the Skill tool on (benchGHM --skill-evals)

The runs above had `--disable-slash-commands`, which hides the Skill tool (card 2026-11-28_ExCM5BsC).
Re-run with `python -B workshop/bench/benchGHM.py --skill-evals meta/skill-lint-pack/skill-lint-pack.run --model haiku`:
one haiku run an arm in a committed scratch git repo; with = the skill installed, without = not installed;
no `--disable-slash-commands` in either arm; graded by a haiku judge from the reply, tool calls and git status.

| case | with skill | without skill | Skill tool called |
|---|---|---|---|
| lint-finds-fails-and-fixes | 2/4 | 2/4 | yes |
| lint-spec-wrong-for-draft | 4/4 | 3/4 | yes |

Verdict (2026-12-13): TOO FEW (2 cases; 6 needed for a verdict): 1 won / 0 lost / 1 tied.
