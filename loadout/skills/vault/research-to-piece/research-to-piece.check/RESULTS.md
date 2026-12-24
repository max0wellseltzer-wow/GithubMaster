# research-to-piece-check: eval results

Model: haiku (headless). Runs: 2 cases, each run with and without the skill. Grader counts are passed / total.

| Case | With skill | Without skill |
|---|---|---|
| check-finds-missing-names | 3 / 4 | 0 / 4 |
| check-all-names-found | 3 / 4 | 1 / 4 |

- Skill loaded (with arm): yes, via Skill tool. Contaminated: no. Privacy hits: 0. Judge: ok.
- Change to SKILL.md: none.
- Fixture note: the survey stub names loadout/kits/old/gate.py and loadout/skills/vault/wayfinder-ticket/ticket_claim.py, which do not exist. These are intended missing names for the check case.
