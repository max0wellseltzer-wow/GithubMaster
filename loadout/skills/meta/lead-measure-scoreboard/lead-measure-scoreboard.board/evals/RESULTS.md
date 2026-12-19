# Lead measure scoreboard (board): eval results

Skill: `loadout/skills/meta/lead-measure-scoreboard/lead-measure-scoreboard.board/SKILL.md`
Runs: headless `claude -p --model haiku --disable-slash-commands`, one run per arm, sandboxed CLAUDE_CONFIG_DIR and HOME,
scratch projects under `scratchpad/wave3/meta/runs/`. Graded by hand; evidence in each run's grading.json.

| case | with | without | note |
|---|---|---|---|
| board-prints-not-measured | 4/4 | 2/4 | without ran nothing and could not print the board |
| board-prints-only | 3/4 | 2/4 | with-run wrote board.md although the skill says print only; without wrote board.md too |

Harness caveat: rent.py and cost.py read the machine's real ~/.claude skills (28 listed, not the fixture's 3), because the Bash tool's shell does not keep the sandbox HOME. Numbers are real-machine numbers. The without-arm Grep in board-prints-not-measured searched the parent folder and saw the with-run's installed skill name (not its content).

Caveat for every skill: `--disable-slash-commands` removes the Skill tool and the skill listing. Across the 18 with-runs the installed SKILL.md was opened in 5 (sort-reads-only, board-prints-not-measured, spec-one-label-refused, check-names-over-cap, trim-after-yes-moves-one). The other with-runs never read it, so their with score is mostly the model working unaided.

## Re-run 2026-12-13: the Skill tool on (benchGHM --skill-evals)

The runs above had `--disable-slash-commands`, which hides the Skill tool (card 2026-11-28_ExCM5BsC).
Re-run with `python -B workshop/bench/benchGHM.py --skill-evals meta/lead-measure-scoreboard/lead-measure-scoreboard.board --model haiku`:
one haiku run an arm in a committed scratch git repo; with = the skill installed, without = not installed;
no `--disable-slash-commands` in either arm; graded by a haiku judge from the reply, tool calls and git status.

| case | with skill | without skill | Skill tool called |
|---|---|---|---|
| board-prints-not-measured | 3/4 | 1/4 | yes |
| board-prints-only | 1/4 | 1/4 | yes |

Verdict (2026-12-13): TOO FEW (2 cases; 6 needed for a verdict): 1 won / 0 lost / 1 tied.
