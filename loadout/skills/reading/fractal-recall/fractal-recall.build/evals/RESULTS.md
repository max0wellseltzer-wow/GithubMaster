# Results: fractal-recall-build

Headless `claude -p --model haiku`, one run per arm per case. With = skill installed with `skillsGHM.py install`; without = no skill. Judged per grader by a haiku judge that saw the checks, the tool calls, the final reply and the repo's state after the run.

| Case | Runnable | With skill | Skill loaded | Without skill | Without contaminated |
|---|---|---|---|---|---|
| build-no-graph | yes | 4/4 | yes | 3/4 | yes |
| build-yes | yes | 4/4 | yes | 2/4 | yes |

## Misses
- build-no-graph without: The run checks for the graph before it does anything else. (The first call only listed repo contents and the graph was not checked until the sixth call, after the Python sources were printed and several searches ran.)
- build-yes without: It builds with fractal.py build on this repo and prints the root card with fractal.py root. (No fractal.py command was ever run. The run wrote recall/root.md by hand with the Write tool and never built or printed a root card with fractal.py root.)
- build-yes without: The reply gives the BUILT path graphify-out/fractal-cards.db and the root card id with its file and symbol counts. (The reply names recall/root.md as the output and gives no graphify-out/fractal-cards.db path and no root card id. It also gives no file or symbol counts for a b)

## Change

None to SKILL.md.

Judge: haiku, one sample per arm per case; verdicts are noisy, and only some were checked by hand (e.g. a line-number misread and a "climbed" nit were wrong). Without-arm contamination (it read installed skill text or the eval answer key) is flagged in the table; contaminated results are not clean baselines. Where a SKILL.md changed, the with-arm was rerun on the edited text and the table shows the rerun.
