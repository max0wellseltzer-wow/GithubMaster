---
name: lazy-folder-rules
description: Writes one path-scoped rule file per top folder, so its card loads only when touched. Use when every session pays for all the recall cards, or asked for 'folder context on demand'.
---

# Lazy folder rules

Claude Code loads a rule file that has `paths:` in its header only when a session reads or edits a matching
file. This skill writes one such rule per top folder, holding that folder's card. Nothing is paid at start.

## Steps

1. Check the card database exists: `ls <repo>/graphify-out/fractal-cards.db`. If it is missing, stop and say so.
   Building cards is `card-locate-find` step 1.
2. Ask the owner first. Say: "This writes up to 40 rule files into `<repo>/.claude/rules/fractal/`. Go ahead?"
   Wait for a yes.
3. Write the rules:
   ```bash
   python3 -S -B {{GHM}}/loadout/kits/find/fractal/fractal.rules/fractal_rules.py write <repo>
   ```
4. Check what was written:
   ```bash
   ls <repo>/.claude/rules/fractal/
   ```
5. Tell the owner the count, and that each rule loads on its first touch.

## Report

```
RULES:  <n> files in <repo>/.claude/rules/fractal/
folders: <top folder names>
start:  nothing added at session start; each card loads on first touch
```

## Rules

- Never write the rule files without the owner's yes.
- The rules are a copy of the cards. After the cards are rebuilt, run step 3 again.
- Removing the folder is a file change: ask first.

## When

Write one path-scoped rule file per top folder of a repo, so each folder's fractal card loads only when a session first touches a file there. Use when a repo has fractal cards and every session pays for all of them, or when someone asks for folder context that loads on demand.
