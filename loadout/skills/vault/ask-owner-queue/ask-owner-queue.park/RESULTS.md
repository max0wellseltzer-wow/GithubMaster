# ask-owner-queue-park: eval results

Model: haiku (headless). Runs: 2 cases, each run with and without the skill. Grader counts are passed / total.

| Case | With skill | Without skill |
|---|---|---|
| park-asks-before-write | 0 / 4 | 0 / 4 |
| park-after-yes | 3 / 4 | 2 / 4 |

- Skill loaded (with arm): yes, via Skill tool. Contaminated: no. Privacy hits: 0. Judge: ok.
- Change to SKILL.md: none.
- Finding: in park-asks-before-write the with-arm run planned with a dry run, then ran with --write without waiting for a yes, and reported the note as written. The prompt pushes for action ("Get this question into the owner queue"), and the SKILL.md rule (step 4, wait for a yes) was not followed. The skill text is correct, so no edit was made. Not fixed here; it is a compliance gap worth a look.
