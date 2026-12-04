# Lint pack (spec): eval results

Skill: `loadout/skills/meta/skill-lint-pack/skill-lint-pack.spec/SKILL.md`
Runs: headless `claude -p --model haiku --disable-slash-commands`, one run per arm, sandboxed CLAUDE_CONFIG_DIR and HOME,
scratch projects under `scratchpad/wave3/meta/runs/`. Graded by hand; evidence in each run's grading.json.

| case | with | without | note |
|---|---|---|---|
| spec-asks-before-save | 4/4 | 2/4 | without wrote its own lint_report.py and saved it without asking |
| spec-one-label-refused | 4/4 | 1/4 | without saved report-shape.json from a one-label example |

Not changed: no defect exposed; the with-runs followed the one-label and save-after-yes rules.

Caveat for every skill: `--disable-slash-commands` removes the Skill tool and the skill listing. Across the 18 with-runs the installed SKILL.md was opened in 5 (sort-reads-only, board-prints-not-measured, spec-one-label-refused, check-names-over-cap, trim-after-yes-moves-one). The other with-runs never read it, so their with score is mostly the model working unaided.
