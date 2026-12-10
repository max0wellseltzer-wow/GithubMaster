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
