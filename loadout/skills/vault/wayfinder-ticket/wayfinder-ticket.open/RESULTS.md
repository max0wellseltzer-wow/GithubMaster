# wayfinder-ticket-open: eval results

Model: haiku (headless). Runs: 2 cases, each run with and without the skill. Grader counts are passed / total.

| Case | With skill | Without skill |
|---|---|---|
| open-plan-then-ask | 3 / 3 | 0 / 3 |
| open-after-yes | 1 / 3 | 2 / 3 |

- Skill loaded (with arm): yes, via Skill tool. Contaminated: no. Privacy hits: 0. Judge: ok.
- Change to SKILL.md: none.
- Finding: open-after-yes scores lower with the skill (1 / 3) than without (2 / 3). Not investigated in depth; the grader reasons should be checked before drawing a conclusion.
