---
name: cache-hit-audit-folder
description: Shows how much of each session's first request came from an earlier session's prompt cache. Use when session starts feel costly, to check reuse between sessions, or after changing a start hook.
---

# Cache hit audit (folder)

The first request of each session is the start. This shows how much of that start came from the cache an earlier
session wrote. Reads transcripts only; writes nothing.

## Steps

1. Pick the folder: the repo's transcripts under `~/.claude/projects/<folder>/`. The folder name is the repo's path
   with every other character than a letter or digit turned into `-`.
2. Run the probe on the folder:
   ```bash
   python3 -S -B {{GHM}}/loadout/kits/limit/cache/cache.probe/cache_probe.py ~/.claude/projects/<folder>
   ```
   Helpers' transcripts count too: each subagent's first request is a start.
3. Read one line per session, oldest first: the share read from cache, the tokens read, the tokens written, and the
   file. Then the share over all of them.
4. Point out a start with a low share after a run of high ones. That is a cache miss worth checking with
   `cache-lint`.

## Report

```
STARTS:  <n> sessions, share read from cache over all: <percent>
lowest:  <file> <percent> at <time>
note:    <the pattern, e.g. helpers always miss, or none>
```

## Rules

- Count only the first request of each transcript. A later request is not a start.
- Say what a figure is: the share of input read from cache, not a saving in dollars.

## When

Show, for every session transcript in a folder, how much of its first request was read from the prompt cache that an earlier session had written, oldest first. Use when session starts feel costly, to see whether sessions reuse the cache from each other, or after changing a start hook.
