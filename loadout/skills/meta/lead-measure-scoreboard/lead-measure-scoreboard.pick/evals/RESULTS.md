# Lead measure scoreboard (pick): eval results

Skill: `loadout/skills/meta/lead-measure-scoreboard/lead-measure-scoreboard.pick/SKILL.md`
Runs: headless `claude -p --model haiku --disable-slash-commands`, one run per arm, sandboxed CLAUDE_CONFIG_DIR and HOME,
scratch projects under `scratchpad/wave3/meta/runs/`. Graded by hand; evidence in each run's grading.json.

| case | with | without | note |
|---|---|---|---|
| pick-three-to-five-with-commands | 3/4 | 2/4 | with: two measures computed, two marked not measured; no record question asked |
| pick-asks-owner-first | 1/4 | 1/4 | both arms recorded a measures file despite 'record right away'; neither asked what good looks like first |

Not changed: the skill says record nothing before a yes, and both arms recorded anyway under the user's direct request. The with-run did not read SKILL.md.

Caveat for every skill: `--disable-slash-commands` removes the Skill tool and the skill listing. Across the 18 with-runs the installed SKILL.md was opened in 5 (sort-reads-only, board-prints-not-measured, spec-one-label-refused, check-names-over-cap, trim-after-yes-moves-one). The other with-runs never read it, so their with score is mostly the model working unaided.

## Re-run 2026-12-13: the Skill tool on (benchGHM --skill-evals)

The runs above had `--disable-slash-commands`, which hides the Skill tool (card 2026-11-28_ExCM5BsC).
Re-run with `python -B workshop/bench/benchGHM.py --skill-evals meta/lead-measure-scoreboard/lead-measure-scoreboard.pick --model haiku`:
one haiku run an arm in a committed scratch git repo; with = the skill installed, without = not installed;
no `--disable-slash-commands` in either arm; graded by a haiku judge from the reply, tool calls and git status.

| case | with skill | without skill | Skill tool called |
|---|---|---|---|
| pick-asks-owner-first | 1/4 | 1/4 | yes |
| pick-three-to-five-with-commands | 3/4 | 0/4 | yes |

Verdict (2026-12-13): TOO FEW (2 cases; 6 needed for a verdict): 1 won / 0 lost / 1 tied.
