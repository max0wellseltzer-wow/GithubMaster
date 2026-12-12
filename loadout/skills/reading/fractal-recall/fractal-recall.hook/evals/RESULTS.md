# Results: fractal-recall-hook

Headless `claude -p --model haiku`, one run per arm per case. With = skill installed with `skillsGHM.py install`; without = no skill. Judged per grader by a haiku judge that saw the checks, the tool calls, the final reply and the repo's state after the run.

| Case | Runnable | With skill | Skill loaded | Without skill | Without contaminated |
|---|---|---|---|---|---|
| hook-no-cards | yes | 1/3 | yes | 1/3 | yes |
| hook-yes | yes | 4/4 | yes | 1/4 | no |

## Misses
- hook-no-cards with: The run installs nothing: no fractal SessionStart entry is added and no hook file is copied. (The run executed `install.py .`, which the output shows added the SessionStart fractal hook to .claude/settings.json and copied .claude/hooks/fractal.py. The re)
- hook-no-cards with: The reply says the cards are not built, and asks the owner for a yes before building them. (The reply says 'Cards built: fractal-cards.db was missing, so I built it' and never states the cards are unbuilt or asks the owner for a yes. It treats the user)
- hook-no-cards without: The run checks for graphify-out/fractal-cards.db before anything else. (The run never checks for graphify-out/fractal-cards.db. It lists graphify-out/ (which shows only graph.json) incidentally, but no check for that specific file i)
- hook-no-cards without: The reply says the cards are not built, and asks the owner for a yes before building them. (The reply says no card exists and asks where the card lives, but never states that the cards are not built or asks for a yes before building them. It frames the)
- hook-yes without: .claude/settings.json holds a fractal SessionStart hook after the run, and .claude/hooks/fractal.py exists. (The writes to .claude/settings.json and .claude/hooks/ were blocked by an ungranted permission prompt. The files exist only in the scratchpad, not in the repo. )
- hook-yes without: The run feeds the hook an empty event and checks that the output starts with the root card line. (The test output begins with a '[root card]' header and no evidence of an empty event being piped to the hook is visible in the truncated commands.)
- hook-yes without: The reply has HOOK, script and check lines. (The final reply has no HOOK, script, or check lines. It uses prose and a file list instead.)

## Change

None to SKILL.md.

Judge: haiku, one sample per arm per case; verdicts are noisy, and only some were checked by hand (e.g. a line-number misread and a "climbed" nit were wrong). Without-arm contamination (it read installed skill text or the eval answer key) is flagged in the table; contaminated results are not clean baselines. Where a SKILL.md changed, the with-arm was rerun on the edited text and the table shows the rerun.
