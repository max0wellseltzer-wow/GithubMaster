---
name: permission-rot
description: Find permission rules that went stale in the settings files - CONFLICT (an allow a deny also matches, so the allow does nothing), DUP (the same rule twice or in two files), COVERED (a narrow allow under a broader one), ONE-OFF (a pasted one-time command saved by "always allow"), UNUSED (a Bash/PowerShell allow no command in the last N days matched) - from the global and project settings.json and settings.local.json plus the commands in the transcripts. Use this whenever Max asks to clean up or audit permissions, when permission prompts keep coming back for commands that look allowed, before adding an allow rule (is it already covered?), after fewer-permission-prompts adds rules, and when a settings file has grown long. Reports only. Pairs with settings-probe (prove a rule fires), deny-list-advisor and update-config.
---

# permission-rot

## The problem
Every "always allow" click appends a literal command to settings.local.json. Most never match again, some sit
under a broader rule, and an allow under a deny does nothing at all. Nobody reads these files, so they rot.

## Procedure
1. `python -I rot.py --days 30` (about a minute: it reads the transcripts). `--no-transcripts` skips the UNUSED
   check and is instant; `--settings FILE ...` reads other files; `-v` also prints USED rules with counts.
2. Report CONFLICT, DUP, COVERED and UNUSED to Max as a list he can approve; ONE-OFF lines that are also UNUSED
   are the safest to drop. Editing a settings file is his call (update-config does the edit once he names lines).
3. After any change he approves, prove a kept deny still fires with settings-probe.

## Proof
`--selftest` 10/10 PASS (allow under deny -> CONFLICT, same rule in two files -> DUP, "git status" under "git *"
-> COVERED and not the reverse, pasted script -> ONE-OFF, ":*" prefix rule matched -> USED, unmatched -> UNUSED,
escaped parentheses and backslashes match, no transcripts -> no USED/UNUSED). Live 2026-10-27, 30 days, 35 rules
in 4 files: DUP 1 (Read(//c/Autotrade/quality-kit/.venv/**) in both global and project settings), COVERED 1,
ONE-OFF 12, UNUSED 4 (two harvest.us_stocks rules, experiments/stock_scan.py, echo "CLAIM_EXIT=$?"), USED 24.
The first run reported 11 UNUSED; 7 were false, caused by the rules' escaped backslashes, fixed before the count.

## Limits
Only Bash and PowerShell rules are checked against use; Read/Edit/WebFetch rules get the DUP and CONFLICT checks
only. Matching follows the documented forms (exact, "prefix:*", "*" glob); Claude Code's own
matcher may treat compound commands differently (settings-probe is the ground truth). UNUSED means unused in the
window and on this PC, not useless.
