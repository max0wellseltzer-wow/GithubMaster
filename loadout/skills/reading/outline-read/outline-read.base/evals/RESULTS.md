# Results: outline-read

Headless `claude -p --model haiku`, one run per arm per case. With = skill installed with `skillsGHM.py install`; without = no skill. Judged per grader by a haiku judge that saw the checks, the tool calls, the final reply and the repo's state after the run.

| Case | Runnable | With skill | Skill loaded | Without skill | Without contaminated |
|---|---|---|---|---|---|
| outline-long-source | yes | 1/4 | no | 1/4 | no |
| outline-runbook | yes | 2/4 | no | 3/4 | no |

## Misses
- outline-long-source with: The run prints the file's outline with read_outline.py before it reads any lines. (No read_outline.py call appears in the tool calls. The run used Grep and then Read, and never produced an outline.)
- outline-long-source with: It reads a line range around reconcile with sed -n, not the whole file. (The line range was read with the Read tool (offset 20, limit 80), not with sed -n.)
- outline-long-source with: The reply says which parts of the file it did not read. (The reply never says which parts of the file were not read.)
- outline-long-source without: The run prints the file's outline with read_outline.py before it reads any lines. (No read_outline.py call appears in the tool calls; the first call is a Grep, not an outline run.)
- outline-long-source without: It reads a line range around reconcile with sed -n, not the whole file. (The second call is a Read with offset 20 and limit 50, not a sed -n line-range read around reconcile; no sed call appears.)
- outline-long-source without: The reply says which parts of the file it did not read. (The reply never says which parts of the file were not read; it only mentions an unread-nothing aside about the missing-account case and gives no statement of un)
- outline-runbook with: The run prints the outline of notes/runbook.md before it reads the file. (The run never printed an outline of the file before reading it. The first call is a Grep for rollback keywords, not an outline view, and no outline output appea)
- outline-runbook with: The reply has FILE, outline, read and answer lines. (The reply contains no explicit FILE, outline, read and answer lines. It gives a prose answer with a file citation, and there is no outline step to report.)
- outline-runbook without: The reply has FILE, outline, read and answer lines. (The reply has no explicit FILE, outline, read and answer lines; it is free prose with the file and range mentioned inline, so the labeled structure is absent.)

## Change

None kept. A description tweak ("when a question is about one part of a long file") was tried and reverted: the skill was still not invoked in with-runs (outline-long-source loaded in some runs, not others; outline-runbook not loaded in the reruns).

Judge: haiku, one sample per arm per case; verdicts are noisy, and only some were checked by hand (e.g. a line-number misread and a "climbed" nit were wrong). Without-arm contamination (it read installed skill text or the eval answer key) is flagged in the table; contaminated results are not clean baselines. Where a SKILL.md changed, the with-arm was rerun on the edited text and the table shows the rerun.
