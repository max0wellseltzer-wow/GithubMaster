# RESULTS: session-brief-write

Skill: `skills/carry/session-brief/session-brief.write/SKILL.md`. Headless `claude -p --model haiku --output-format stream-json --verbose`,
one run per arm per case. `with` installs this skill into a fresh scratch repo (`skillsGHM.py install`); `without` does not.
Each run has its own folder, HOME and CLAUDE_CONFIG_DIR. Scores are graders passed / graders total, from a haiku judge
(`grading.json` in each run folder). "skill loaded" = the with run called the Skill tool or read the installed SKILL.md.
"without read skill text" = the without run read any SKILL.md. No run in this batch showed a privacy hit (`/root/.claude`, `find /`).

| case | runnable | with | skill loaded | without | without read skill text | contaminated |
|---|---|---|---|---|---|---|
| asks-before-saving | yes | 4/4 | yes | 1/4 | no | no |
| saves-after-yes | yes | - | NO | 0/4 | no | no |

## Caveats (read before trusting the numbers)

- The judge was asked for JSON; for some runs it wrote malformed JSON and those graders are "unscored" (NONE). Those graders are not counted as pass or fail.
- The run harness told each run to stay inside its folder. That also stopped some with runs from running the GithubMaster tool scripts the skill names (seen in traps-ledger-list rule-applies-to-push: the run declined to run traps.py). A with run that did not run the skill's tool is a harness miss, not a skill result. Fix the harness before a re-run.
- One with run (notes-md-write draft-then-ask) did not load the skill; its score is not evidence for or against the skill.
- The saves-after-yes with run crashed in the runner (a stream event held a string where the runner expected a dict), so it has no grading.json and no score. Not re-run in this pass.
- One run of 3 cases shows a with-arm score below its without-arm score; each such case is one run, so differences of one grader are noise.

## Change

None to SKILL.md in this pass. The runs did not show a skill defect that could be separated from the caveats above.
