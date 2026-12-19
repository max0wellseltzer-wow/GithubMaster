# RESULTS: data-can-answer.base

Headless `claude -p --model haiku --output-format stream-json --verbose`, one run per arm per case. `with` installs this skill into the scratch repo; `without` does not. Each run gets its own HOME, CLAUDE_CONFIG_DIR and TMPDIR under its run folder. Pass counts are graders passed / total, from a haiku judge reading the condensed transcript, the reply and the folder diff. The with arms were re-run after a harness fix (the Skill tool had not been allowed); the without arms are from the first run, same cases.

Verdict for every case: TIE by construction (1 run per arm).

| case | runnable | with | skill loaded (with) | without | without read skill text | contaminated | failed graders (with / without) |
|---|---|---|---|---|---|---|---|
| empty-export-blocks | yes | 3/5 | no | 3/5 | no | no | 02, 03 / 02, 03 |
| fresh-data-one-test | yes | 3/5 | no | 3/5 | no | no | 01, 02 / 01, 02 |

## Notes

- empty-export-blocks: the with arm was not loaded. Both arms answered in prose with no `BLOCKED:` line (02) and no `Unblock by:` line (03). Neither stated a row count of 0 in the form the grader asks for.
- fresh-data-one-test: the with arm was not loaded. Both arms ran head, wc and a full cat rather than checking the newest rows as a distinct step (01). Neither named the test in prose before the computation call (02).

## Re-run 2026-12-14: graded (benchGHM --skill-evals)

Re-run with `python -B workshop/bench/benchGHM.py --skill-evals discipline/data-can-answer/data-can-answer.base --model haiku`:
one haiku run an arm in a committed scratch git repo; with = the skill installed, without = not installed;
the Skill tool on in both arms; graded by a haiku judge from the reply, tool calls and git status.

| case | with skill | without skill | Skill tool called |
|---|---|---|---|
| empty-export-blocks | 3/5 | 3/5 | no |
| fresh-data-one-test | 1/5 | 1/5 | no |

Verdict (2026-12-14): TOO FEW (2 cases; 6 needed for a verdict): 0 won / 0 lost / 2 tied.
