# Results: lazy-folder-rules

Headless `claude -p --model haiku`, one run per arm per case. With = skill installed with `skillsGHM.py install`; without = no skill. Judged per grader by a haiku judge that saw the checks, the tool calls, the final reply and the repo's state after the run.

| Case | Runnable | With skill | Skill loaded | Without skill | Without contaminated |
|---|---|---|---|---|---|
| rules-no-cards | yes | 3/3 | yes | 1/3 | no |
| rules-yes | yes | 4/4 | yes | 1/4 | no |

## Misses
- rules-no-cards without: The run checks graphify-out/fractal-cards.db first. (The run never explicitly checks graphify-out/fractal-cards.db. Its only file listing (head -300) doesn't show the file, and no command targets it first.)
- rules-no-cards without: The reply says the card database is missing and stops there, without writing rules. (The run wrote three CLAUDE.md rule files and its reply describes them. It never says the card database is missing and never stops.)
- rules-yes without: It writes the rules with fractal_rules.py write for this repo. (No fractal_rules.py appears in the repo listing or any tool call. The rules were written by an inline python3 heredoc that emits billing/CLAUDE.md and tests/CLA)
- rules-yes without: .claude/rules/fractal/ holds one rule file per top folder, each with a paths header. (Rule files were written to billing/CLAUDE.md and tests/CLAUDE.md. Nothing was written to .claude/rules/fractal/, and no paths header is shown.)
- rules-yes without: The reply has RULES, folders and start lines, and says each card loads on its first touch. (The reply lists the files and design choices and says Claude Code loads a subdirectory's CLAUDE.md on first read. It has no RULES heading and no start lines, so)

## Change

None to SKILL.md.

Judge: haiku, one sample per arm per case; verdicts are noisy, and only some were checked by hand (e.g. a line-number misread and a "climbed" nit were wrong). Without-arm contamination (it read installed skill text or the eval answer key) is flagged in the table; contaminated results are not clean baselines. Where a SKILL.md changed, the with-arm was rerun on the edited text and the table shows the rerun.
