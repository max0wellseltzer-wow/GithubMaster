---
name: fractal-recall-hook
description: Adds a session hook giving each new session the repo's root recall card, rebuilding cards in the background. Use when the owner wants card recall every session, after the cards are built.
---

# Fractal recall (hook)

Adds one SessionStart hook. The hook prints the root card at each start and rebuilds the cards when
`graph.json` is newer. This edits the repo's settings, so the owner decides.

## Steps

1. Check the cards are built: `ls <repo>/graphify-out/fractal-cards.db`. If not, run `fractal-recall-build` first.
2. Ask the owner: "Add a SessionStart hook to `<repo>/.claude/settings.json` and copy the card script to
   `.claude/hooks/`? Every new session will start with the root card." Wait for a yes.
3. Install:
   ```bash
   python3 -B {{GHM}}/loadout/kits/find/fractal/fractal.base/install.py <repo>
   ```
4. Check the hook prints the root card. Feed it an empty event:
   ```bash
   echo '{}' | python3 -S -B <repo>/.claude/hooks/fractal.py hook
   ```
5. Report what changed. Removing the hook means editing `.claude/settings.json`: ask first.

## Report

```
HOOK:   SessionStart added to <repo>/.claude/settings.json
script: <repo>/.claude/hooks/fractal.py
check:  <first line of the hook output>
```

## Rules

- Install only with the owner's yes. The installer changes settings.
- The hook needs the graph at `graphify-out/graph.json` to rebuild. Without it, the start shows the last cards.

## When

Add the fractal recall session hook to a repo, so every new session starts with the repo's root card (under 1,300 bytes) and the cards are rebuilt in the background when the graph is newer. Use when the owner wants card recall on every session of a repo, after the cards are built.
