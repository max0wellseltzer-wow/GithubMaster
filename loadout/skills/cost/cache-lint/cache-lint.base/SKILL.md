---
name: cache-lint
description: Checks session-start hooks print the same text every start, so the prompt cache is reused. Use when a session start costs too much, on cache misses, or before changing a session-start hook.
---

# Cache lint

A session-start hook that prints something different on each start (a time, a count, an id) makes the start a
cache miss every time. This runs every session-start command of the repo the way Claude Code would, twice, and
compares what each prints.

## Steps

1. Run it on the repo. The defaults are two runs after one settling run, 1.1 seconds apart:
   ```bash
   python3 -B {{GHM}}/loadout/kits/limit/cache/cache.lint/cache_lint.py <repo>
   ```
   The hooks run as new sessions, so they may write their own files. Say so if the owner asks what runs.
2. Read the exit code. 0 means every start printed the same. 1 means something changed; the tool names the hook
   and the part that differs.
3. For each changing hook, the fix is to move the changing part out of the start (to the end of the output, or
   to a file the session reads when needed). Make that change only with the owner's yes.
4. Run the lint again after any fix.

## Report

```
LINT:    <repo>, <n> start hooks, <n> runs compared
result:  stable (exit 0) | changes (exit 1)
changes: <hook>: <the part that differs>
fix:     <the change proposed, or none>
```

## Rules

- A hook that changes its output on purpose (a notice shown once) is still a cache miss for the start after it.
  Report it; do not hide it.
- Do not edit a hook without the owner's yes.

## When

Check that what a repo's session-start hooks print is the same from one start to the next, so the prompt cache can be reused. Use when a session start costs more than it should, when cache misses show up, or before adding or changing a session-start hook.
