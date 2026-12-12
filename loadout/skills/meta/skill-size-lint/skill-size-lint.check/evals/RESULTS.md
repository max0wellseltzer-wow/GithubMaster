# Skill size lint (check): eval results

Skill: `loadout/skills/meta/skill-size-lint/skill-size-lint.check/SKILL.md`
Runs: headless `claude -p --model haiku --disable-slash-commands`, one run per arm, sandboxed CLAUDE_CONFIG_DIR and HOME,
scratch projects under `scratchpad/wave3/meta/runs/`. Graded by hand; evidence in each run's grading.json.

| case | with | without | note |
|---|---|---|---|
| check-names-over-cap | 4/4 | 0/4 | with-run reported '4 read' because the installed skill itself is in .claude/skills (harness artifact) |
| check-single-body-six-kb | 3/4 | 2/4 | with-run gave no SKILLS/OVER/RESULT lines |

Not changed: no defect exposed.

Caveat for every skill: `--disable-slash-commands` removes the Skill tool and the skill listing. Across the 18 with-runs the installed SKILL.md was opened in 5 (sort-reads-only, board-prints-not-measured, spec-one-label-refused, check-names-over-cap, trim-after-yes-moves-one). The other with-runs never read it, so their with score is mostly the model working unaided.
