---
name: hook-timing-audit-session
description: Shows from transcripts how long each hook ran and how often it timed out. Use when sessions feel slow, a hook reports a timeout, or asked 'which hook is slow'. Reads only.
---

# Hook timing audit (session)

A hook that is fast on the bench can still be slow in a session. Transcripts record how each hook ran in real
sessions. This version reads them, for a number of days and one project's folder.

## Steps

1. Choose the days back (for example 30) and the project prefix. The prefix is the name of the folder that holds
   the repo's transcripts. It is usually the repo's path with each `/` turned into `-`, for example
   `-home-user-GithubMaster`.
2. Run the audit, read only:
   ```bash
   python -I -B {{GHM}}/workshop/vaults/upkeep/hook_time.py <days> <prefix>
   ```
3. Read each hook's line: its runs, hours, seconds per run and timeouts.
4. Report in this shape:
   ```
   HOOKS, last <days> days, <prefix>:
   slowest: <hook>, <seconds> per run
   timeouts: <hook>: <n>, or none
   note: counts are lower bounds; a hook that answers silently is not counted
   ```

## Rules

- Read only.
- Say that the numbers are lower bounds. A silent hook leaves no record.
- To time the hooks on this PC now, use hook-timing-audit-run, after a yes.

## When

Show, from past session transcripts, how long each hook ran, how many times it ran, and how often it timed out, so a slow or timing-out hook is found. Use when sessions feel slow, a hook reports a timeout, or someone asks "which hook is slow". Reads transcripts only and changes nothing; to time the hooks now, use hook-timing-audit-run.
