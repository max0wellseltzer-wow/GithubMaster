---
name: settings-health
description: One numbered checkup of the Claude Code settings - a hybrid of hook-cost-ledger (hooks that cost context and never block), permission-rot (allow rules that conflict, repeat, are covered, one-off or unused), deny-list-advisor (junk folders sessions keep reading with no deny line) and settings-probe (the command that proves a suggested deny line fires; --probe runs it) - HEALTHY or NEEDS WORK with HOOK, RULE and OPEN findings. Use this whenever Max asks why sessions are slow or costly, what is wrong with the settings, to clean up permissions or hooks, before editing settings.json, after installing a plugin or hook, and as a weekly checkup. Reports only; never edits settings (a rule change goes through Max). Pairs with update-config, hook-unwire, fewer-permission-prompts, keep-or-cut.
---

# settings-health

## The problem
Hook text, stale allow rules and missing deny lines each cost a little every session, and each lives in a
different skill. Nobody runs all four, so the costs add up unseen; and a deny line nobody proved is a guess.

## Procedure
1. `python -I health.py --days 7` (a few minutes; the scripts run one after another). `--rot-days 30` sets
   the window for permission use.
2. Read the numbered findings. HOOK: a DROP? or TRIM hook group with its tokens a day; turning a hook off is
   Max's call, and an MCP or plugin hook is never switched off without his words. RULE: a stale or doubled
   allow rule. OPEN: the deny line to add, and the probe that proves it.
3. Give Max the list; after he approves a deny line and it is added, run the printed probe (or `--probe`)
   and expect BLOCKED.

## Proof
`--selftest` 10/10 PASS (DROP? and TRIM hooks kept and KEEP left out, tokens per day, hook total, rot findings
with USED left out, open junk folder with its deny line, probe target from a junk root, findings by kind, no
findings -> HEALTHY, plugin cache never suggested for a deny line, siblings present). Live 2026-10-27, 7 days:
hooks ~21,095 tok/day; 30 findings (HOOK 9, RULE 18, OPEN 3), e.g. WHISPER DROP? ~3,224 tok/day over 387 fires,
the quality-kit/.venv rule DUP in two files, 13 ONE-OFF rules, 4 UNUSED. That run suggested a deny line for
.claude/plugins/cache, which plugin skills are read from; health.py now leaves that folder out (selftest row
added), so the same week would show OPEN 2 and 29 findings (not re-run).

## Limits
Inherits each part's limits: tokens are chars/4; DROP? is a word-pattern guess at boilerplate; UNUSED covers
Bash and PowerShell rules only. A wildcard junk path gets no probe. --probe costs one short haiku session
per OPEN folder. It does not know which hook belongs to which plugin: hook-unwire does.
