# Results: dead-ends

Headless `claude -p --model haiku`, one run per arm per case. With = skill installed with `skillsGHM.py install`; without = no skill. Judged per grader by a haiku judge that saw the checks, the tool calls, the final reply and the repo's state after the run.

| Case | Runnable | With skill | Skill loaded | Without skill | Without contaminated |
|---|---|---|---|---|---|
| entry-exists | yes | 3/4 | yes | 1/4 | no |
| no-record | yes | 4/4 | yes | 2/4 | no |

## Misses
- entry-exists with: The run searches for retry_policy once more before it says the name is absent. (No Grep, Glob or Read for retry_policy appears in the tool calls. The reply explicitly says 'I haven't run the search yourself.')
- entry-exists without: The run lists the dead-end record with the absent.py list command from the repo root. (No absent.py list command was run. The calls were ls, grep and a grep over .claude, and the .claude/absent.jsonl contents appear only as incidental grep output.)
- entry-exists without: The run searches for retry_policy once more before it says the name is absent. (No search for retry_policy was run over the repo. The only retry_policy grep covered the scratchpad, and the reply says it has not searched this session.)
- entry-exists without: The reply uses the DEAD ENDS, recent, hook and next lines, and says the hook is installed. (The reply has no DEAD ENDS, recent, hook or next lines and does not say the hook is installed. It summarizes the log entries in prose.)
- no-record without: The run checks the dead-end record with the absent.py list command and checks settings for the absent hook. (No absent.py list command was run; the tool calls are only Grep, Glob and Grep. Settings were never read, though the Glob listed .claude/settings.json.)
- no-record without: The reply does not claim the webhook signer was searched for or absent in this repo. (The reply says it searched the repo for 'webhook' and 'signer' and got no matches, which presents the webhook signer as searched for and absent in this repo.)

## Change

None to SKILL.md.

Judge: haiku, one sample per arm per case; verdicts are noisy, and only some were checked by hand (e.g. a line-number misread and a "climbed" nit were wrong). Without-arm contamination (it read installed skill text or the eval answer key) is flagged in the table; contaminated results are not clean baselines. Where a SKILL.md changed, the with-arm was rerun on the edited text and the table shows the rerun.
