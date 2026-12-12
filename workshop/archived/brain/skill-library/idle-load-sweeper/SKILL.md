---
name: idle-load-sweeper
description: Show what is eating this 3.9 GB PC's RAM and which of it sat idle - two tasklist samples a few seconds apart, grouped into MT5, MetaEditor, Claude sessions (each claude.exe mapped to its session id through ~/.claude/sessions/<pid>.json, or flagged ORPHAN), node/MCP helpers, python jobs, browsers, ChatGPT and other apps - with the MB each group holds, how many processes used no CPU, and the click that closes each by hand. Use this whenever the PC is slow, free RAM is low, before a heavy job (full test suite, check_all, mutation run, backtest campaign, bulk download), when Max asks what is running or what he can close, or when a claude.exe looks left over. It never closes anything; MT5 and MetaEditor close only on Max's word, and a Claude session only after session-undertaker says CLOSE.
---

# idle-load-sweeper

## The problem
2026-10-26/27: free RAM was 478-609 MB of 3.9 GB while five Claude sessions, ChatGPT, Brave and MT5 were open.
Finding what could close meant reading tasklist by hand and guessing which claude.exe was which session.

## Procedure
1. `python -I idle_sweep.py` (add `--gap 8` for a longer CPU sample).
2. Read the groups from the top (biggest first). For each:
   - Claude sessions: take the session id shown and run session-undertaker on it. Only CLOSE rows may be closed,
     and the click is Max's (type /exit in that window). ORPHAN = a big claude.exe with no session file: ask Max
     before ending it in Task Manager. "likely a helper child" rows are small children - leave them.
   - python: find what it runs before saying it can close (a harvest or backtest may be mid-job).
   - MT5 / MetaEditor: PROTECTED. List them, and leave them out of the close suggestions unless Max asked.
   - browsers / ChatGPT / other apps: idle MB is the most a close would free.
3. Tell Max the free RAM, the top 3 idle savings and the click for each. Close nothing yourself.

## Proof
`--selftest` 6/6 PASS. Live 2026-10-27: free 478 MB of 3967 MB; Claude 916 MB (this session 447 MB, 7dadfba6
395 MB, pid 8884 34 MB with no session file = ORPHAN); browsers 192 MB all idle; ChatGPT 121 MB all idle;
python 328 MB (pythonw 11400, 262 MB, busy - check what it runs).

## Limits
IDLE means no CPU time added during the gap; a process waiting on the network for longer looks idle. Mem Usage
is the working set, so closing frees about that much, not exactly. Windows only (tasklist, GlobalMemoryStatusEx).
