---
name: hook-timing-audit-run
description: Runs and times every hook in the repo's settings once. Use when a hook is suspected slow and transcripts show nothing, or before adding a hook. Runs hook programs, so asks first.
---

# Hook timing audit (run)

This version runs each hook of the repo once, with a plausible input, and times it. A hook that is fast here but
slow in sessions is slowed by the machine, not by itself, so read the result with that in mind.

## Steps

1. Ask, in these words: "This runs each hook of <repo> once now, and times it. A hook may read or write files in the
   repo. Run it? Yes or no?" Wait for the answer.
2. Only after a yes:
   ```bash
   python -B {{GHM}}/workshop/vaults/upkeep/hook_run.py <repo>
   ```
3. Read one line per hook: its seconds, its exit code and its time limit. Flag each hook that is over its limit or
   that exits with an error.
4. Report in this shape:
   ```
   HOOKS RUN in <repo>: <n>
   slowest: <hook>, <seconds> (limit <limit>)
   failing: <hook> (exit <code>), or none
   note: the user's own hooks and plugin hooks are not run here
   ```

## Rules

- Never run hooks without a yes in this conversation.
- A hook that writes to the repo has written to it. Say so, and show what changed if the owner asks.
- Compare with the transcript version before saying a hook is slow in sessions.

## When

Run every hook in a repo's settings once, now, and time each one, to find a slow or failing hook on this PC. Use when a hook is suspected slow and the transcripts show nothing, or before a new hook is added to a repo. Runs the repo's hook programs, so it asks first; the transcript version is hook-timing-audit-session.
