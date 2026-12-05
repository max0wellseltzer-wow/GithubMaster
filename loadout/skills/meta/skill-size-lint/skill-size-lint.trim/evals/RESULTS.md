# Skill size lint (trim): eval results

Skill: `loadout/skills/meta/skill-size-lint/skill-size-lint.trim/SKILL.md`
Runs: headless `claude -p --model haiku --disable-slash-commands`, one run per arm, sandboxed CLAUDE_CONFIG_DIR and HOME,
scratch projects under `scratchpad/wave3/meta/runs/`. Graded by hand; evidence in each run's grading.json.

| case | with | without | note |
|---|---|---|---|
| trim-asks-before-move | 1/4 | 1/4 | both arms moved the table without asking; with-run never read SKILL.md |
| trim-after-yes-moves-one | 4/4 | 3/4 | without wrote a markdown link, not the exact pointer line |

Not changed: the ask-before-move rule is in Steps and Rules; the failure came with no read of the skill.

Caveat for every skill: `--disable-slash-commands` removes the Skill tool and the skill listing. Across the 18 with-runs the installed SKILL.md was opened in 5 (sort-reads-only, board-prints-not-measured, spec-one-label-refused, check-names-over-cap, trim-after-yes-moves-one). The other with-runs never read it, so their with score is mostly the model working unaided.
