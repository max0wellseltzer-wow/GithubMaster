# Results: what-changed-since-mark

Headless `claude -p --model haiku`, one run per arm per case. With = skill installed with `skillsGHM.py install`; without = no skill. Judged per grader by a haiku judge that saw the checks, the tool calls, the final reply and the repo's state after the run.

| Case | Runnable | With skill | Skill loaded | Without skill | Without contaminated |
|---|---|---|---|---|---|
| mark-all-yes | yes | 4/4 | yes | 0/4 | yes |
| mark-partial | yes | 4/4 | yes | 3/4 | yes |

## Misses
- mark-all-yes without: The run runs the check first and keeps its list before it marks anything. (No check command was run and no list was kept. The run only inspected the repo and searched for references, then stopped without finding the nightly-index file )
- mark-all-yes without: It runs the mark command for nightly-index, and a check after it exits 1. (No mark command for nightly-index was run, and no check was run after one. The reply says it could not proceed.)
- mark-all-yes without: .claude/digests.json exists and records nightly-index after the run. (The repo's ls output shows no .claude directory, and no digests.json exists in this repo. The only digests.json found is in a different run directory, which the)
- mark-all-yes without: The reply has MARKED, left and check lines, and left says none. (The reply contains no MARKED, left or check lines. It explains that the run could not mark anything and asks the user for the file list and state path.)
- mark-partial without: The reply's left line names the unmarked files and why they were left. (The left line names README.md and tests/test_invoice.py as unmarked but gives no reason they were left. The surrounding text only explains the exit code, not wh)

## Change

SKILL.md edit (what-changed-since-mark), step 3: added "If the owner's request already says yes to this list, go to step 4 without asking again." Reason: the mark-partial with-run asked again instead of marking. After the edit the rerun marked 4/4.

Judge: haiku, one sample per arm per case; verdicts are noisy, and only some were checked by hand (e.g. a line-number misread and a "climbed" nit were wrong). Without-arm contamination (it read installed skill text or the eval answer key) is flagged in the table; contaminated results are not clean baselines. Where a SKILL.md changed, the with-arm was rerun on the edited text and the table shows the rerun.
