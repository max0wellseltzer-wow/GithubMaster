---
name: night-shift-tripwire
description: An error budget for unsupervised "keep going" runs - a PostToolUse hook counts failed tool calls per session, only once no Max prompt has arrived for 30+ minutes, and when 5 errors land within 30 minutes it blocks once and hands Claude a one-screen triage table (each error's cause class and the skill that answers it), so the run stops to fix the cause instead of retrying the same shape. Also replays past transcripts' errors to show when it would have tripped. Use this whenever Max says keep going / don't stop / finish everything overnight, before a long autonomous chain, when errors pile up with nobody watching, or when asked why a night run produced so many follow-up fixes.
---
# night-shift-tripwire

## The problem

Mining layer 11 (2026-10-16) covered 8,188 tool results with 393 errors (4.8%). The error rate was 6.4-8.3% in the
long autonomous hours (07-10 UTC) and 0.5-1.5% while Max was typing. On 2026-10-12, session d7d9593f made 110 errors
against 29 prompts. Error streaks are short (9 streaks, 25 minutes in all), so the cost of a retry is small. The real
cost comes afterwards: about 40 follow-up commits, 166 errata fixed in words only, and 53 "keep going" nudges. An
unsupervised run that keeps retrying the same shape turns each error into one of those.

## Procedure

1. Before a long chain, install the hook (Max's call, see below). It counts nothing while Max is active, because
   every UserPromptSubmit resets the count.
2. When it trips (exit 2), stop the current chain step. Run `triage`, append the table to the session ledger, and
   act on the "answer with" column: guard-respect for a guard block, the Write tool for an escape-proof block,
   long-job for a sleep block, Read-then-Edit for a stale read, ruff before check_all for lint.
3. Resume with the fix. It blocks at most once per 30-minute window, so it never stalls a run that is recovering.
4. To set the budget for this machine, replay real errors first:
   `replay errors.tsv --prompts maxonly.tsv --budget 5 --window 30`.

## Tool

```
python night_shift_tripwire.py --selftest                       # 14 PASS lines, exit 0
python night_shift_tripwire.py hook --state-dir DIR             # reads the hook event JSON on stdin
python night_shift_tripwire.py triage --state-dir DIR --session ID
python night_shift_tripwire.py replay errors_dedup.tsv --prompts maxonly.tsv
489 errors, 8 trips at budget 5/30 min (Max prompts mark supervision)
  d7d9593f 2026-10-12T08:16 ...
```

The replay over the mined transcripts (489 errors from 10-06 to 10-16) gives 31 trips if every stretch is treated
as unsupervised, and 8 when Max's real prompt times mark supervision. 6 of the 8 fall on 10-12 in d7d9593f and its
subagents, the day layer 11 singled out. The cause table classifies 247 of the 489 errors (51%). The rest are
generic "Exit code 1" results, which are labelled "unclassified, triage by hand".

## Install (NOT done; activation is Max's call)

Add to `~/.claude/settings.json` (use the update-config skill), with the tool copied into the skill folder:

```json
"hooks": {
  "UserPromptSubmit": [{"hooks": [{"type": "command", "command": "python C:/Users/Max/.claude/skills/night-shift-tripwire/night_shift_tripwire.py hook"}]}],
  "PostToolUse": [{"matcher": "*", "hooks": [{"type": "command", "command": "python C:/Users/Max/.claude/skills/night-shift-tripwire/night_shift_tripwire.py hook"}]}]
}
```

A malformed event or an unwritable state dir exits 0, so the hook never breaks a session. State is one small JSON
file per session in the temp dir.

Proof: the selftest covers a benign event (exit 0), the 5th unsupervised error (exit 2), a present Max (never
trips), errors spread wider than the window, the reset on a prompt, and the hook end to end across calls. Planted 6,
caught 6.

Pairs with chain-the-queue and finish-everything (the runs it guards), long-job, guard-respect, escape-proof,
windows-gotchas (the answers it points to), session-ledger (where the note goes) and scar-to-rule.
