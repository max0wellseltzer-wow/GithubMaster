---
name: usage-report-sessions
description: Shows what a repo's last sessions spent, one row each, plus the scoreboard. Use when asked 'how are our sessions doing', what recent sessions cost, or for a usage check before a heavy week.
---

# Usage report (sessions)

Reads Claude Code's own transcripts for the repo and its worktrees, and prints one row per recent session. It
runs on command only, writes nothing, and judges nothing: thresholds are the owner's.

## Steps

1. Run it on the repo, for the last 15 sessions (the default):
   ```bash
   python3 -B {{GHM}}/loadout/usageGHM.py <repo> --last 15
   ```
   Use `--last 40` for a longer look.
2. Read the table. Its columns: when, session, calls, input, cache write, cache read, output, cold resumes,
   rewritten tokens, write share, helpers, goals, stub, sent back, hook output, tool results, skills.
3. Read the scoreboard under the table: the share of sessions with one goal, shutdown stubs, cold resumes, the
   cache write share, and the tokens put into context by hooks and tool results.
4. Pick the largest number in the row set and say what it is. Do not change any setting from this report.

## Report

```
SESSIONS: <n> shown for <repo>
biggest:  <session> <calls> calls, <cache read> read, <hook output> hook output
scoreboard: <one line per measure the owner asked about>
read:     <one sentence on what the numbers say, no thresholds added>
```

## Rules

- Numbers are from the transcripts, not estimates. A figure the tool does not print is "not measured".
- Never set a threshold for the owner. Report and let the owner judge.

## When

Show what a repo's last sessions spent, one row per session with its calls, tokens, cache share, helpers and hook output, plus the scoreboard of lead measures. Use when asked how the repo's sessions are doing, what recent sessions cost, or for a usage check before a heavy week.
