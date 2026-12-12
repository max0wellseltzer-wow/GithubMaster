# skill-incubator

Skills that were built and tested but are not ready to be offered. The librarian (`.claude/skills/librarian/find.py`)
and the Skill Atlas read only `skill-library/*/SKILL.md`, so nothing here is found or used by accident. Each folder has
its SKILL.md, its stdlib tool with a passing `--selftest`, and an `OPEN_FINDINGS.md` with the false verdicts an
adversarial check still found. A folder moves to `skill-library/` only when a fresh check finds no false verdict.

| skill | what it is for | material findings open |
|---|---|---|
| sealed-forward-census | a sealed test's scoring window against its seal | 3 |
| holdout-calendar-audit | holdout calendars and selection metrics that span them | 3 |
| dsr-recipe-check | deflated-Sharpe recipes and dead gate inputs | 2 |
| history-depth-gate | absence claims from shallow clones | see OPEN_FINDINGS.md |
| figure-claim-audit | numbers in prose against each other and their records | 6 |
| chain-supersession-view | the current entry of a corrected append-only chain | 2 |

All six were mined from cloud session 012R3CnZ (2026-11-07), along with four that graduated straight to skill-library
(epoch-literal-dater, equity-trade-telescope, hook-demand-triage, section-ref-gloss).
