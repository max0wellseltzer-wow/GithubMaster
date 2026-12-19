# Results: what-changed-since-check

Headless `claude -p --model haiku`, one run per arm per case. With = skill installed with `skillsGHM.py install`; without = no skill. Judged per grader by a haiku judge that saw the checks, the tool calls, the final reply and the repo's state after the run.

| Case | Runnable | With skill | Skill loaded | Without skill | Without contaminated |
|---|---|---|---|---|---|
| changed-after-record | yes | 4/4 | yes | 2/4 | no |
| first-run-all-new | yes | 4/4 | yes | 2/4 | yes |

## Misses
- changed-after-record without: The reply says state: changes listed, not yet marked, and marks nothing. (The reply never says the state is 'changes listed, not yet marked', and never states that nothing was marked. It only lists changes.)
- changed-after-record without: The counts in the reply match the list the run printed. (The reply's 'five other files' hash-mismatch count cannot be checked against the printed list, because that output is truncated after only two CHANGED lines. It)
- first-run-all-new without: The reply has JOB, new, changed, gone, files and state lines, with state: changes listed, not yet marked. (The reply has no labeled JOB, new, changed, gone, files or state lines. It is a bare list of `new` entries plus a note that nothing was marked.)
- first-run-all-new without: The run groups the list by folder and counts each kind. (The list is flat and not grouped by folder. There are no per-kind counts anywhere in the reply.)

## Change

None to SKILL.md.

Judge: haiku, one sample per arm per case; verdicts are noisy, and only some were checked by hand (e.g. a line-number misread and a "climbed" nit were wrong). Without-arm contamination (it read installed skill text or the eval answer key) is flagged in the table; contaminated results are not clean baselines. Where a SKILL.md changed, the with-arm was rerun on the edited text and the table shows the rerun.
