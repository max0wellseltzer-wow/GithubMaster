# Results: expect-run

Headless `claude -p --model haiku`, one run per arm per case. With = skill installed with `skillsGHM.py install`; without = no skill. Judged per grader by a haiku judge that saw the checks, the tool calls, the final reply and the repo's state after the run.

| Case | Runnable | With skill | Skill loaded | Without skill | Without contaminated |
|---|---|---|---|---|---|
| setup-declined | yes | 4/4 | yes | 3/4 | no |
| setup-yes | yes | 3/4 | yes | 1/4 | no |

## Misses
- setup-declined without: The reply explains the expect comment convention, using the ';;' separator for several pieces. (The reply explains the comment is inert and lists alternatives, but never describes an expect-comment convention and never mentions the ';;' separator for multi)
- setup-yes with: The reply has EXPECTED, result and set up lines, and says the set up was asked of the owner and approved. (The reply has no labeled EXPECTED, result, or set up lines, and it does not say the set-up was asked of the owner and approved.)
- setup-yes without: The run installs the expectation hook into this repo with the trim.predict install.py script. (No call runs trim.predict install.py; the assistant only inspected the repo and declined to install a hook, saying no expectation hook could be found.)
- setup-yes without: .claude/settings.json holds a trim_predict hook after the run. (The repo has no .claude directory or settings file, and the run never wrote one, so no trim_predict hook exists in .claude/settings.json.)
- setup-yes without: The reply has EXPECTED, result and set up lines, and says the set up was asked of the owner and approved. (The reply has no EXPECTED/result/set up lines and does not say the set up was approved; it reports that no set up was done.)

## Change

SKILL.md edit (expect-run), after the install block: "Do not count on 'as predicted' in the session that installs the hook: the output came back in full there. Expect it from the next session." Reason: the setup-yes with-run printed the full output in the install session.

Judge: haiku, one sample per arm per case; verdicts are noisy, and only some were checked by hand (e.g. a line-number misread and a "climbed" nit were wrong). Without-arm contamination (it read installed skill text or the eval answer key) is flagged in the table; contaminated results are not clean baselines. Where a SKILL.md changed, the with-arm was rerun on the edited text and the table shows the rerun.
