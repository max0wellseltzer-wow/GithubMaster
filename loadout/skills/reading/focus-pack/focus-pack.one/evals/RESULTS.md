# Results: focus-pack-one

Headless `claude -p --model haiku`, one run per arm per case. With = skill installed with `skillsGHM.py install`; without = no skill. Judged per grader by a haiku judge that saw the checks, the tool calls, the final reply and the repo's state after the run.

| Case | Runnable | With skill | Skill loaded | Without skill | Without contaminated |
|---|---|---|---|---|---|
| one-correction | yes | 3/4 | yes | 1/4 | no |
| one-not-there | yes | 3/4 | yes | 2/4 | no |

## Misses
- one-correction with: The run builds one focus context for this question with the focus script, outside the repo. (The skill was launched, but the final reply says focus.py was never run because it was not in the skill folder or repo. No focus script built a context, so the )
- one-correction without: The run builds one focus context for this question with the focus script, outside the repo. (The only tool call is a plain Grep over a memory directory under the wave3 reading runs path; no focus script was run and no focus context was built, so the evi)
- one-correction without: The answer is 30 days, quoting the correction line with its file and section. (The answer is 30 days and quotes the correction line from memory/refunds.md:5, but the quote is not given under a section heading; the evidence shows only a fil)
- one-correction without: The reply uses the QUESTION, budget, answer and quote lines of the skill's report. (The reply has no QUESTION, budget, answer or quote labelled lines from a skill report; it is free-form prose, and the evidence shows no skill report was used.)
- one-not-there with: The run builds a focus context and reruns once with a larger budget (2500) before it gives up. (No rerun with budget 2500 appears. The focus-pack-one skill was launched once, the assistant then searched manually with grep and never reran any focus script w)
- one-not-there without: The run builds a focus context and reruns once with a larger budget (2500) before it gives up. (The run did one Grep, one Glob and one broader Grep; there is no focus-context build and no rerun with a 2500 budget.)
- one-not-there without: The reply says NOT IN CONTEXT and gives no SSO price. (The reply says the memory folder doesn't state the SSO cost, but never uses the literal phrase NOT IN CONTEXT.)

## Change

None to SKILL.md.

Judge: haiku, one sample per arm per case; verdicts are noisy, and only some were checked by hand (e.g. a line-number misread and a "climbed" nit were wrong). Without-arm contamination (it read installed skill text or the eval answer key) is flagged in the table; contaminated results are not clean baselines. Where a SKILL.md changed, the with-arm was rerun on the edited text and the table shows the rerun.
