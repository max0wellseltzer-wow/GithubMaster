# repo-vault-export-cards: eval results

Model: haiku (headless). Runs: 2 cases, each run with and without the skill. Grader counts are passed / total.

| Case | With skill | Without skill |
|---|---|---|
| export-asks-before-write | 3 / 4 | 2 / 4 |
| export-after-yes | 2 / 4 | 2 / 4 |

- Skill loaded (with arm): yes, via Skill tool. Contaminated: no. Privacy hits: 0. Judge: ok.
- Change to SKILL.md: none.
- Fixture check: not verified. The run's copy of obsidian-vault/my-note.md and obsidian-vault/.obsidian/app.json.txt was not compared with the source.
