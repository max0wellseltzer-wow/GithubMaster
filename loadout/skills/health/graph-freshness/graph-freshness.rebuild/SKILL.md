---
name: graph-freshness-rebuild
description: Rebuilds the code graph, keeping the old one if over half the nodes vanish. Use when the graph is behind, after many commits, or on 'rebuild the graph' or 'refresh the map'. Asks first.
---

# Graph freshness (rebuild)

A rebuild reads the whole repo again and writes the graph folder. The script refuses to keep a rebuild that
lost more than half the old nodes: it puts the old graph back and says so.

## Steps

1. Check first, read only:
   ```bash
   python -B {{GHM}}/loadout/skills/health/graph-freshness/graph_status.py .
   ```
2. If the first line says `FRESH`, stop. Nothing to rebuild. Report that.
3. If it says `BEHIND`, ask the owner, in these words:
   "The graph is behind (<reason>). Rebuild now? It rewrites the graph folder in this repo and can take up to
   25 minutes. Yes or no?"
   Wait for the answer.
4. Only after a yes, rebuild:
   ```bash
   python -B {{GHM}}/loadout/skills/health/graph-freshness/graph_status.py . --rebuild
   ```
5. Read the result line:
   - `REBUILT: N nodes (was M)`: done.
   - `KEPT OLD GRAPH (M nodes): <reason>`: the rebuild lost too many nodes, so the old graph stays. Show the reason.
   - `REFUSED: a rebuild is already running`: wait for it to end, then check again.
6. Run the check once more and report:
   ```
   REBUILD: REBUILT | KEPT OLD GRAPH | REFUSED | NOT NEEDED
   nodes:   <before> -> <after>
   why:     <reason, or the refusal>
   ```

## Rules

- Never rebuild without a yes in this conversation.
- A rebuild writes only the graph folder of the repo, and nothing is committed.
- A rebuild that fails is not retried by this skill. Report it and stop.

## When

Rebuild this repo's code graph when it is behind its code, keeping the old graph if the rebuild loses more than half its nodes. Use when the check says the graph is behind, after many commits, or when someone says "rebuild the graph" or "refresh the map". Writes the graph files, so it asks first and runs only after a yes.
