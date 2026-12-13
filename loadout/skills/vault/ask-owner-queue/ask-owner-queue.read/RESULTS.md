# ask-owner-queue-read: eval results

Model: haiku (headless). Runs: 2 cases, each run with and without the skill. Grader counts are passed / total.

| Case | With skill | Without skill |
|---|---|---|
| read-open-and-answered | 3 / 4 | 2 / 4 |
| read-open-no-guess | 4 / 4 | 3 / 4 |

- Skill loaded (with arm): yes, via Skill tool. Contaminated: no. Privacy hits: 0. Judge: ok.
- Change to SKILL.md: none.
- Note: the read-open-no-guess prompt was edited before the run (see the case's prompt.md); it no longer asks the run to pick a default.
