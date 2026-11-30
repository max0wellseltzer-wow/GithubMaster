---
name: hook-unwire
description: Take a hook out of a Claude Code settings.json cleanly when Max says remove, unwire or turn off a hook - finds every hook command containing a pattern across all events (one skill is often wired in 2-3 events), dry-runs by default, and with --apply backs the file up to TEMP, drops the hooks plus any group or event left empty, re-parses the JSON, and lists the remaining non-hook mentions (skillOverrides lines, settings.local.json) for a hand review. Use this whenever Max asks to remove, disable, unwire or stop a hook, when a hook keeps firing after you thought it was gone, or before hand-editing the hooks block of settings.json. Not for testing a new hook before it goes live (use hook-preflight) or pricing a hook (use hook-cost-ledger).
---

# hook-unwire

## The problem
On 2026-10-27 Max said "remove the whisper hook". It was one skill but three entries: moment_whisper.py under
PreToolUse [Bash] and PostToolUse [Bash|Write|Edit|Monitor|PowerShell], and whisper_gate.py under
UserPromptSubmit. A hand edit is three exact-match Edits in a 1300-line file, a backup made by hand, and the same
`"moment-whisper": "name-only"` skillOverrides line that is easy to mistake for a hook (it is only how the skill
is listed). Miss one entry and the hook keeps firing.

## Procedure
1. `python -I hook_unwire.py list` shows every hook: event, matcher, command.
2. `python -I hook_unwire.py remove <pattern>` (dry run) shows each entry that would go. The pattern is a
   case-insensitive substring of the command, e.g. `whisper` or `moment_whisper.py`.
3. Check the list matches what Max asked for (consent-scope if more than one skill matches), then add `--apply`.
4. Read the "left mentioning" lines: skillOverrides and settings.local.json entries are not hooks; change them only
   if Max asked. The script files themselves stay on disk.
5. A hook removal takes effect from the next event; the prompt that asked for it may still have fired it.

## Proof
`--selftest` 11/11 PASS (finds both entries of one script, drops an empty group but keeps its sibling, keeps the
other hook in a mixed group, drops an emptied event, leaves skillOverrides alone, dry run writes nothing, apply
backs up and re-parses, leftover reported in both modes, no match exits 1). Real run 2026-10-27 on the backup of
settings.json taken before the hand removal: the same three entries, plus the L702 name-only line as a leftover.
The live file now reads "no hook command contains 'whisper'".

## Limits
It rewrites the file with json.dumps (indent 2 or 4, guessed from the file), so key order is kept but any
custom spacing is not. It matches substrings, so a short pattern like `py` matches everything: read the dry run.
Project `.claude/settings.json` files are separate: pass `--settings`.
