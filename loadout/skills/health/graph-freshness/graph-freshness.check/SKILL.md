---
name: graph-freshness-check
description: Checks whether the code graph is behind the code. Use when starting work that uses the graph, when graph answers look old, or asked 'is the graph fresh' or 'is the map up to date'. Reads only.
---

# Graph freshness (check)

The code graph is a map of the code. It goes stale after a commit or an edit that the map has not seen.
This check says whether it is behind, and why. It never rebuilds.

## Steps

1. Run from the repo folder (the folder that holds `.git`):
   ```bash
   python -B {{GHM}}/loadout/skills/health/graph-freshness/graph_status.py .
   ```
2. Read the first line of the output:
   - `FRESH: ... N nodes`: the graph is current.
   - `BEHIND: <reason>`: the graph is older than the code. The reason names the commit or the file.
   - `REFUSED: ...`: the folder is not a git checkout. Run step 1 again from the repo folder itself.
3. Report in this shape:
   ```
   GRAPH: FRESH | BEHIND
   nodes: <n>
   why:   <reason, or "nothing changed after the graph">
   next:  nothing | rebuild with graph-freshness-rebuild
   ```

## Rules

- Read only. Do not rebuild from this check, even when the graph is behind.
- `there was no graph` means no graph has been built here yet. Say so, and point to the rebuild version.
- A file deleted, or moved into an archive folder, and not yet committed, is not seen until the next commit.
  Say so when the owner asks about a deleted file.

## When

Check whether this repo's code graph is behind its code, meaning a commit or a changed code file is newer than the graph. Use at the start of work that uses the graph, when graph answers look old, or when someone asks "is the graph fresh" or "is the map up to date". Reads only and changes nothing. To rebuild, use graph-freshness-rebuild.
