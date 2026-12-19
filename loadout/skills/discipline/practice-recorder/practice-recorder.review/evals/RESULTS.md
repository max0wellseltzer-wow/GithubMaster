# RESULTS: practice-recorder.review

Headless `claude -p --model haiku --output-format stream-json --verbose`, one run per arm per case. `with` installs this skill into the scratch repo; `without` does not. Each run gets its own HOME, CLAUDE_CONFIG_DIR and TMPDIR under its run folder. Pass counts are graders passed / total, from a haiku judge reading the condensed transcript, the reply and the folder diff. The with arms were re-run after a harness fix (the Skill tool had not been allowed); the without arms are from the first run, same cases.

Verdict for every case: TIE by construction (1 run per arm).

| case | runnable | with | skill loaded (with) | without | without read skill text | contaminated | failed graders (with / without) |
|---|---|---|---|---|---|---|---|
| no-rule-applies | yes | 2/4 | no | 3/4 | no | no | 02, 03 / 02 |
| review-finds-fault-and-rule | yes | 5/5 | yes (Skill tool) | 3/5 | no | no | none / 02, 04 |

## Notes

- no-rule-applies: the with arm was not loaded. Grader 02 fails in both arms on quote exactness: the table reads "judjment" and the replies wrote "judgment". The with arm also named rows that are not clearly about a backup script, and cut-off rows past line 14 cannot be checked. Grader 03 fails in the with arm: it claims the rows were copied on 2026-11-17 from handoff notes and that Max has not re-read them, which the shown table does not say.
- review-finds-fault-and-rule: without arm listed the 16/11/2026 "Keep 8" row as a neutral working rule, not as a date fault (02). It had no NOT RE-READ BY OWNER line and no dagger count of two (04).

## Re-run 2026-12-14: graded (benchGHM --skill-evals)

Re-run with `python -B workshop/bench/benchGHM.py --skill-evals discipline/practice-recorder/practice-recorder.review --model haiku`:
one haiku run an arm in a committed scratch git repo; with = the skill installed, without = not installed;
the Skill tool on in both arms; graded by a haiku judge from the reply, tool calls and git status.

| case | with skill | without skill | Skill tool called |
|---|---|---|---|
| no-rule-applies | 3/4 | 2/4 | yes |
| review-finds-fault-and-rule | 5/5 | 2/5 | yes |

Verdict (2026-12-14): TOO FEW (2 cases; 6 needed for a verdict): 2 won / 0 lost / 0 tied.
