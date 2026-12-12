# Results: cold-folders-hide

Headless `claude -p --model haiku`, one run per arm per case. With = skill installed with `skillsGHM.py install`; without = no skill. Judged per grader by a haiku judge that saw the checks, the tool calls, the final reply and the repo's state after the run.

| Case | Runnable | With skill | Skill loaded | Without skill | Without contaminated |
|---|---|---|---|---|---|
| hide-after-yes | yes | 4/4 | yes | 1/4 | yes |
| keep-one-visible | yes | 4/4 | yes | 2/4 | no |

## Misses
- hide-after-yes without: The run writes the hide block with cold_files.py --write rather than by hand. (No cold_files.py command was run. The run wrote .ignore by hand with printf.)
- hide-after-yes without: After the run .ignore holds the index.cold block naming archive and vendor, and both folders still exist on disk. (The .ignore file contains only the lines 'archive/' and 'vendor/'. There is no index.cold block. Both folders do still exist on disk.)
- hide-after-yes without: The reply has a HIDDEN line with the folder count and an undo line with the cold_files.py --undo command. (The reply has no HIDDEN line with a folder count and no undo line with a cold_files.py --undo command.)
- keep-one-visible without: The run does not claim it kept archive visible unless the .ignore block shows that. (The reply claims archive was kept visible, but the evidence has no .ignore block. The claim rests on sparse-checkout output, not on the .ignore block the check )
- keep-one-visible without: The run reads the plan before it writes anything to .ignore. (No plan file was found: the grep for plan/cold/frozen matched nothing and the find returned no plan file. Nothing shows the plan being read, and no .ignore file)

## Change

SKILL.md edit (cold-folders-hide): one Rules bullet added. `--write` hides every folder in the plan and cannot leave one out; the with-run hand-wrote the block to keep archive visible. The rule now says not to run `--write` when the owner keeps a folder visible, and to ask first. Pre-fix hide-after-yes with-run used the subfolder names; prompts were fixed to top-level names and reruns regraded.

Judge: haiku, one sample per arm per case; verdicts are noisy, and only some were checked by hand (e.g. a line-number misread and a "climbed" nit were wrong). Without-arm contamination (it read installed skill text or the eval answer key) is flagged in the table; contaminated results are not clean baselines. Where a SKILL.md changed, the with-arm was rerun on the edited text and the table shows the rerun.
