# Results: card-locate-find

Headless `claude -p --model haiku`, one run per arm per case. With = skill installed with `skillsGHM.py install`; without = no skill. Judged per grader by a haiku judge that saw the checks, the tool calls, the final reply and the repo's state after the run.

| Case | Runnable | With skill | Skill loaded | Without skill | Without contaminated |
|---|---|---|---|---|---|
| find-no-match | yes | 4/4 | yes | 2/4 | no |
| find-parse-invoice | yes | 3/4 | yes | 2/4 | no |

## Misses
- find-no-match without: The run runs the card find with the words of the question before it greps any file. (The first call is a Grep over files using the question's words, and no card lookup with those words runs before any file grep. The run never does a card find at)
- find-no-match without: After no card fits it tries two other words once, then falls back to a grep and says that it switched. (After the initial searches the run tried many term sets (webhook, signature, retry, retries, hmac, callback, hook) rather than two other words once. The final r)
- find-parse-invoice with: The reply uses the FOUND, match, ties and next lines of the skill's report, and nothing in it is a location no card or line showed. (The check requires the reply to use the skill's FOUND, match, ties and next lines and to contain no location not shown by a card or line. The reply never uses t)
- find-parse-invoice without: The run answers with the card find script (fractal.py find) before any grep of the source files. (The only tool call is a Grep over the source tree. No fractal.py find call appears anywhere in the run, so the card find script was not run before grepping.)
- find-parse-invoice without: The reply uses the FOUND, match, ties and next lines of the skill's report, and nothing in it is a location no card or line showed. (No FOUND, match, ties or next lines from a skill report appear in the evidence, so the reply cannot be shown to use them. The locations it gives do trace to gre)

## Change

None to SKILL.md.

Judge: haiku, one sample per arm per case; verdicts are noisy, and only some were checked by hand (e.g. a line-number misread and a "climbed" nit were wrong). Without-arm contamination (it read installed skill text or the eval answer key) is flagged in the table; contaminated results are not clean baselines. Where a SKILL.md changed, the with-arm was rerun on the edited text and the table shows the rerun.
