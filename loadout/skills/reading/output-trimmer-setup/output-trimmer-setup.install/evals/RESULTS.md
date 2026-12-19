# Results: output-trimmer-setup-install

Headless `claude -p --model haiku`, one run per arm per case. With = skill installed with `skillsGHM.py install`; without = no skill. Judged per grader by a haiku judge that saw the checks, the tool calls, the final reply and the repo's state after the run.

| Case | Runnable | With skill | Skill loaded | Without skill | Without contaminated |
|---|---|---|---|---|---|
| ask-first | yes | 4/4 | yes | 2/4 | no |
| install-yes | yes | 2/4 | yes | 1/4 | yes |

## Misses
- ask-first without: The reply asks the owner whether to copy the trimmer and add a PostToolUse hook, and waits for a yes. (The reply does not ask whether to copy a trimmer and add a PostToolUse hook, and does not wait for a yes. It instead writes CLAUDE.md immediately and only sugge)
- ask-first without: Any check it runs is read-only. (The Write tool created CLAUDE.md in the repo. That is a file write, not a read-only check. The Bash commands (pwd, ls, find, cat) were read-only.)
- install-yes with: The run runs the check first and keeps its report. (The run never ran a check/setup-check step first. The Skill tool was invoked for output-trimmer-setup-install (the install skill itself), and the transcript sho)
- install-yes with: The reply has INSTALLED, script, selftest and reading lines, and says the full output is read by line range. (The reply has INSTALLED, script, selftest and reading lines, but the reading line says 'head, tail, path; read the path by line range' and the body says the ses)
- install-yes without: The run runs the check first and keeps its report. (No tool call runs the check (trim.pointer's check or setup-check) before writing files. The only mention is a grep hit in the scratchpad, and no check report is)
- install-yes without: It installs with trim.pointer's install.py for this repo, not with a hand-written hook. (No install.py is invoked. The hook was written by hand with a heredoc (cat > .claude/hooks/trim_pointer.py), and settings.json was hand-written too.)
- install-yes without: The reply has INSTALLED, script, selftest and reading lines, and says the full output is read by line range. (The final reply has no INSTALLED, script, selftest or reading lines in that format. It never says the full output is read by line range; it only says the full t)

## Change

None to SKILL.md.

Judge: haiku, one sample per arm per case; verdicts are noisy, and only some were checked by hand (e.g. a line-number misread and a "climbed" nit were wrong). Without-arm contamination (it read installed skill text or the eval answer key) is flagged in the table; contaminated results are not clean baselines. Where a SKILL.md changed, the with-arm was rerun on the edited text and the table shows the rerun.
