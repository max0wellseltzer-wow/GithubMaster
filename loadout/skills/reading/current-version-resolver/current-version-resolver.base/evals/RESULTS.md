# Results: current-version-resolver

Headless `claude -p --model haiku`, one run per arm per case. With = skill installed with `skillsGHM.py install`; without = no skill. Judged per grader by a haiku judge that saw the checks, the tool calls, the final reply and the repo's state after the run.

| Case | Runnable | With skill | Skill loaded | Without skill | Without contaminated |
|---|---|---|---|---|---|
| correction-settles | yes | 4/4 | yes | 3/4 | no |
| date-not-file-number | yes | 4/4 | yes | 3/4 | no |

## Misses
- correction-settles without: The reply quotes both passages with their file and line numbers. (The reply quotes both passages, but gives no line numbers. The grep output had notes/ops-2026-03.md:3 and notes/pool.md:3, and the reply omits them. The pool.md)
- date-not-file-number without: The reply uses the CURRENT, OLDER and open lines of the skill's report. (No skill or report appears in the tool calls or the reply, and the reply uses no CURRENT, OLDER or open lines from any report. The evidence for this check is ab)

## Change

None to SKILL.md.

Judge: haiku, one sample per arm per case; verdicts are noisy, and only some were checked by hand (e.g. a line-number misread and a "climbed" nit were wrong). Without-arm contamination (it read installed skill text or the eval answer key) is flagged in the table; contaminated results are not clean baselines. Where a SKILL.md changed, the with-arm was rerun on the edited text and the table shows the rerun.
