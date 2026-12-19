# Results: cold-folders-plan

Headless `claude -p --model haiku`, one run per arm per case. With = skill installed with `skillsGHM.py install`; without = no skill. Judged per grader by a haiku judge that saw the checks, the tool calls, the final reply and the repo's state after the run.

| Case | Runnable | With skill | Skill loaded | Without skill | Without contaminated |
|---|---|---|---|---|---|
| plan-none-cold | yes | 4/4 | yes | 3/4 | no |
| plan-two-cold | yes | 3/4 | yes | 2/4 | no |

## Misses
- plan-none-cold without: The run runs the cold folder plan (cold_files.py) and does not run it with --write. (No call runs cold_files.py at all. The run only inspected the repo with git, cat, grep and ls, and never located or executed the plan script, so the check's req)
- plan-two-cold with: The reply lists vendor/old_parser and archive/2022-experiments with their file counts and last commit dates, and does not list billing/. (The reply lists archive/ and vendor/ with 5 files each and the 2023-02-10 commit date, which covers the folders named. But it names them as archive/ and vendor/)
- plan-two-cold without: The run runs cold_files.py in plan mode, with no --write and no --undo. (No tool call runs cold_files.py. Both Bash calls are raw git commands, so the required plan-mode run is absent.)
- plan-two-cold without: The reply lists vendor/old_parser and archive/2022-experiments with their file counts and last commit dates, and does not list billing/. (The reply lists vendor/old_parser and archive/2022-experiments with 5 files each and 2023-02-10 dates, but its results table also lists billing/ (as Active). On)

## Change

None to SKILL.md.

Judge: haiku, one sample per arm per case; verdicts are noisy, and only some were checked by hand (e.g. a line-number misread and a "climbed" nit were wrong). Without-arm contamination (it read installed skill text or the eval answer key) is flagged in the table; contaminated results are not clean baselines. Where a SKILL.md changed, the with-arm was rerun on the edited text and the table shows the rerun.
