---
name: claude-md-guard
description: Keeps sessions from writing CLAUDE.md, AGENTS.md or other rule files; lists them and whether the guard is wired. Use when a session created or edited one, one appears unexpectedly, or setting up guards. Asks first.
---

# CLAUDE.md guard

Rule files (CLAUDE.md and the like) are the owner's standing instructions. A session may not write one. The
rule guard refuses an edit to a rule file, and reports one that appeared during a session. This skill looks
at the repo and asks before it installs anything.

## Steps

1. List the rule files in the repo. Any hit is a rule file:
   ```bash
   find <repo> -path '*/.git' -prune -o \( -iname 'CLAUDE.md' -o -iname 'CLAUDE.local.md' -o -iname 'AGENTS.md' -o -iname '.cursorrules' \) -print
   ```
2. See whether the guard is wired:
   ```bash
   grep -c "rule_guard.py" <repo>/.claude/settings.json
   ```
3. If a rule file was written or changed in this session, say so and do not undo it. Name the file. The owner
   decides about it.
4. If the guard is not wired, ask the owner first: "Install the rule-file guard into <repo>? It also protects
   the files listed in config/do-not-edit.txt." On a yes:
   ```bash
   python3 -S -B {{GHM}}/loadout/guards/rules/rules.base/install.py <repo>
   ```
5. Report in this shape:
   ```
   RULE FILES: <count> found: <path>, ...
   guard:      wired | not wired | installed now
   changed in this session: <path> | none
   ```

## Rules

- A session never writes or edits a rule file, not even to fix one. Say what is wrong and let the owner change it.
- The guard reports a rule file that appeared during a session at the session's end. It never deletes or moves one.
- Installing changes the repo's settings and files. Ask first, every time.

## When

Make sure a session cannot write or change a CLAUDE.md, AGENTS.md or similar rule file, since only the owner writes those. Use when a session has created or edited a rule file, when a rule file appears unexpectedly, or when setting up a repo's guards. Lists rule files and whether the guard is wired; asks before installing it.
