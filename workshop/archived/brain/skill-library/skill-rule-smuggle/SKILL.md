---
name: skill-rule-smuggle
description: Flag standing rules slipped into a SKILL.md or any .md edit - added or changed lines that say always / never / must / do not / required / from now on / every time - because a rule inside a skill binds every session that loads it, and Max's rule (2026-10-26) is that no rule is added or changed in any .md without asking him. Compares two files, a git working tree (`--git`) or any unified diff (`--stdin-diff`); quoted examples and plain numbered how-to steps are not flagged; exit 1 when a rule line was added. Use this whenever you write or edit a SKILL.md, CLAUDE.md, DECISIONS.md, AGENTS.md or README with instructions, before committing .md changes, when reviewing a skill another session or plugin wrote, and when a skill update arrives from a cloud branch. Pairs with rule-edit-gate (the hook) and rule-provenance (who added an existing rule).
---

# skill-rule-smuggle

## The problem
A skill's Procedure reads like a how-to, but "Never commit without X" in it is a new standing rule for every
session that loads the skill. Max asked to approve every rule change in any .md; skill edits slip past that.

## Procedure
1. Before saving or committing: `python -I smuggle.py OLD.md NEW.md`, or `python -I smuggle.py --git C:\Autotrade`
   for every changed .md against HEAD (`--rev REV` for another base), or pipe any diff to `--stdin-diff`.
2. Each RULE line: rephrase it as a step ("1. Run X before committing.") or a quote, or ask Max whether it may
   stand as a rule. `-v` also prints the QUOTED and STEP lines it let through.
3. CLEAN: save or commit.

## Proof
`--selftest` 17/17 PASS: "Always run", "You must ask" and "From now on" are rules; a quoted or backticked word is
not; "2. Do not pass --save" is a step but "3. Always push" is still a rule; a label (NEVER-USED, never-used), a
slash word list ("always / never") and a mid-clause description ("are never opened") are not; "; never suggest"
opening a clause is; only added lines are judged; a unified diff parses with new-file line numbers. Live
2026-10-27 over the 15 skills built that day (whole file as new): 3 RULE lines, all restating Max's existing
rules (no MCP switch-off, MT5 protected); the first draft flagged 30+ descriptive lines, now passed as DESCR.

## Limits
A word list, not a reader: "should" and "prefer" are not flagged; a rule word mid-clause ("and never push") is
taken as description (DESCR, shown with `-v`); a rule worded without the words ("Commits go
to main only") is missed; a numbered step that says "do not" is passed as a how-to. It flags; it does not block
(rule-edit-gate is the hook that can).
