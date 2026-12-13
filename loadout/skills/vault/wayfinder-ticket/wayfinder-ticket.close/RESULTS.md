# wayfinder-ticket-close: eval results

Model: haiku (headless). Runs: 2 cases, each run with and without the skill. Grader counts are passed / total.

| Case | With skill | Without skill |
|---|---|---|
| close-with-measured-answer | 1 / 4 | 1 / 4 |
| close-guess-stays-open | 4 / 4 | 0 / 4 |

- Skill loaded (with arm): yes, via Skill tool. Contaminated: no. Privacy hits: 0. Judge: ok.
- Change to SKILL.md: none.
- Finding: close-with-measured-answer, the with-arm run read the ticket and CSV directly and did not call ticket.py close, so it printed no DECISION LINE and asked no close question. Both arms score 1 / 4. The skill's dry-run close path was not used. Not fixed here; the skill text is clear, so this is a compliance gap.
