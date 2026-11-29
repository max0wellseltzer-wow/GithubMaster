---
name: fractal-recall-hook
description: Add the fractal recall session hook to a repo, so every new session starts with the repo's root card (under 1,300 bytes) and the cards are rebuilt in the background when the graph is newer. Use when the owner wants card recall on every session of a repo, after the cards are built.
---

# Fractal recall (hook)

Adds one SessionStart hook. The hook prints the root card at each start and rebuilds the cards when
`graph.json` is newer. This edits the repo's settings, so the owner decides.

## Steps

1. Check the cards are built: `ls <repo>/graphify-out/fractal-cards.db`. If not, run `fractal-recall-build` first.
2. Ask the owner: "Add a SessionStart hook to `<repo>/.claude/settings.json` and copy the card script to
   `.claude/hooks/`, and add `graphify-out/` to `.gitignore`? Every new session will start with the root card."
   Wait for a yes.
3. Install:
   ```bash
   python3 -B {{GHM}}/loadout/kits/find/fractal/fractal.base/install.py <repo>
   ```
4. Check the hook prints the root card. Feed it an event that names the repo (the hook finds the repo by the
   event's `cwd`, else `$CLAUDE_PROJECT_DIR`, else the current folder; an empty `{}` run from another folder
   prints nothing):
   ```bash
   echo '{"cwd": "<repo>"}' | python3 -S -B <repo>/.claude/hooks/fractal.py hook
   ```
   The first line should be `@ .  repo  <files> files <symbols> syms`. No output means the repo path is wrong or
   `graphify-out/graph.json` is missing.
5. Report what changed. Removing the hook means editing `.claude/settings.json`: ask first.

## Report

```
HOOK:   SessionStart added to <repo>/.claude/settings.json
script: <repo>/.claude/hooks/fractal.py
ignore: graphify-out/ added to <repo>/.gitignore (or already there)
check:  <first line of the hook output>
```

## Rules

- Install only with the owner's yes. The installer changes settings.
- The hook needs the graph at `graphify-out/graph.json`. Without it, the hook prints nothing, even when old cards
  are there. With a graph newer than the cards, it shows the old cards and rebuilds in the background.
