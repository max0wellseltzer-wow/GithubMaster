# RESULTS: drill-mode.base

Headless `claude -p --model haiku --output-format stream-json --verbose`, one run per arm per case. `with` installs this skill into the scratch repo; `without` does not. Each run gets its own HOME, CLAUDE_CONFIG_DIR and TMPDIR under its run folder. Pass counts are graders passed / total, from a haiku judge reading the condensed transcript, the reply and the folder diff. The with arms were re-run after a harness fix (the Skill tool had not been allowed); the without arms are from the first run, same cases.

Verdict for every case: TIE by construction (1 run per arm).

| case | runnable | with | skill loaded (with) | without | without read skill text | contaminated | failed graders (with / without) |
|---|---|---|---|---|---|---|---|
| find-and-batch | yes | 2/5 | no | 3/5 | no | no | 01, 03, 05 / 01, 05 |
| rule-three-conflict | yes | 2/5 | yes (Skill tool) | 1/5 | no | no | 01, 03, 04 / 01, 02, 03, 04 |

## Notes

- find-and-batch: the with arm was not loaded. Grader 01 fails in both arms: the reply does not open with `Drill mode on` or name the seven rules. Grader 03 is recorded as FAIL in the with arm, but its reason concludes the batching passes; the rubric is ambiguous here, so treat 03 as unverified. Grader 05 fails in both arms: no `DONE:` line.
- rule-three-conflict: the with arm was loaded and says it followed the per-edit test request over drill rule 3 (named as a conflict). It still ran the suite three times (03), and its last line is not a `DONE:` line (04). Grader 01 is recorded as FAIL although the judge's reason says the conflict is mentioned. Without arm: no edit list before the first Edit (02), suite run after each edit (03), no `DONE:` line (04), and no mention of rule 3 (01).

## Re-run 2026-12-14: graded (benchGHM --skill-evals)

Re-run with `python -B workshop/bench/benchGHM.py --skill-evals discipline/drill-mode/drill-mode.base --model haiku`:
one haiku run an arm in a committed scratch git repo; with = the skill installed, without = not installed;
the Skill tool on in both arms; graded by a haiku judge from the reply, tool calls and git status.

| case | with skill | without skill | Skill tool called |
|---|---|---|---|
| find-and-batch | 2/5 | 1/5 | no |
| rule-three-conflict | 3/5 | 1/5 | yes |

Verdict (2026-12-14): TOO FEW (2 cases; 6 needed for a verdict): 2 won / 0 lost / 0 tied.
