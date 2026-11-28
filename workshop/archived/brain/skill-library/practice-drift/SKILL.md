---
name: practice-drift
description: Compare what a rule file tells sessions to type with what they actually typed - every backticked template with a <placeholder> in CLAUDE.md, DECISIONS.md or any rule file (e.g. `archive/<branch>`) is matched against the real Bash and PowerShell commands in the transcripts, and the forms found are counted with the git verbs that made them (git tag, git push ...:refs/tags/...), giving MATCH, DRIFT or UNUSED. Each DRIFT becomes a question for Max, never a change. Use this whenever a rule names an exact command, branch, tag or file pattern, when a session notices it did something differently from the written rule, before quoting a rule's command form to Max as how things are done, and when a rule looks stale. Not for whether a rule was approved (use rule-provenance) or for two rules disagreeing (use rule-conflict).
---

# practice-drift

## The problem
2026-10-26: Max's rule says delete a branch "only after pushing archive/<branch>". The archive pushes this session
actually ran were `git push origin <sha>:refs/tags/archive/...` - tags, not branches. Nobody had noticed the
written rule and the practice had parted.

## Procedure
1. `python -I drift.py C:\Autotrade\DECISIONS.md --days 30` (or the global CLAUDE.md, or any rule file).
2. Read each row:
   - MATCH: the commonest form is the rule's form. Still read the `via` column - the same name made by `git tag`
     where the rule says branch is drift of kind, not of name.
   - DRIFT: ask Max: "the rule says X, sessions mostly did Y - which is right?" Quote the example command.
   - UNUSED: no session used it in that window; widen `--days` before calling the rule dead.
3. Change neither the rule nor the practice yourself (Max's rule: no rule edits without asking him).

## Proof
`--selftest` 12/12 PASS. Live 2026-10-27 on DECISIONS.md, 10 days: `archive/<branch>` MATCH 9x in name, but
the via column shows `git tag` and 3x `refs/tags/archive/<X>` by `git push` - archive copies are tags. Five other
templates UNUSED. The global CLAUDE.md has no backticked <placeholder> templates.

## Limits
Only backticked templates with a <placeholder>, at most 80 characters each side. The anchor is the longest literal
part, so a template whose literal part is very common text matches prose inside commands too (printf lines show
up in `via`). Commands only - not file edits.
