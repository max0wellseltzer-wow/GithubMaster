# Results: output-trimmer-setup-check

Headless `claude -p --model haiku`, one run per arm per case. With = skill installed with `skillsGHM.py install`; without = no skill. Judged per grader by a haiku judge that saw the checks, the tool calls, the final reply and the repo's state after the run.

| Case | Runnable | With skill | Skill loaded | Without skill | Without contaminated |
|---|---|---|---|---|---|
| check-not-set-up | yes | 3/4 | yes | 1/4 | no |
| check-set-up | yes | 4/4 | yes | 2/4 | no |

## Misses
- check-not-set-up with: The reply says TRIMMER: not set up, and the selftest line says ok. (The reply does say 'TRIMMER: not set up' and 'selftest: ok', but the 'TRIMMER:  not set up' line is the reply's own text, and the selftest line shows the expect)
- check-not-set-up without: The run runs the trimmer's self test and greps .claude/settings.json for trim_pointer. (No self test was run. The run listed files, grepped the repo for trim/truncate patterns, and read settings.json, but never ran the trimmer's self test. Its sett)
- check-not-set-up without: The reply says TRIMMER: not set up, and the selftest line says ok. (The reply never says 'TRIMMER: not set up' and shows no selftest line reporting ok. It only says output trimming is not on, based on a grep.)
- check-not-set-up without: The reply describes a long output as head, tail and a path to the full text. (The reply says nothing about how a long output is handled, so it does not describe head, tail and a path to the full text.)
- check-set-up without: The run runs no install command and changes nothing. (No install command ran, but the repo was changed: FILES NOW lists scratch/out/018WkXtdXoiDqoFAt6nB4DFV.txt, created by the self test inside the repo. The reply')
- check-set-up without: The reply has TRIMMER, selftest, effect and note lines. (The reply has no TRIMMER, selftest, effect or note lines. It uses Setup, What it does, Verification and Caveats sections instead.)

## Change

None to SKILL.md.

Judge: haiku, one sample per arm per case; verdicts are noisy, and only some were checked by hand (e.g. a line-number misread and a "climbed" nit were wrong). Without-arm contamination (it read installed skill text or the eval answer key) is flagged in the table; contaminated results are not clean baselines. Where a SKILL.md changed, the with-arm was rerun on the edited text and the table shows the rerun.
