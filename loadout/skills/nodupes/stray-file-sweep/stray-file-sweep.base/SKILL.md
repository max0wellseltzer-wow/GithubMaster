---
name: stray-file-sweep
description: Lists files outside the repo's layout and where each belongs. Use when a session ends, files appear in wrong places, or asked 'what is out of place'. Moves nothing.
---

# Stray file sweep

A file can land outside the repo's layout by any route: a script wrote it, a shell redirect made it, a merge brought it.
The stray check finds each one, and the layout says where it belongs. This sweep runs that check and proposes a home
for each file. It moves nothing.

## Steps

1. Run the installed copy on the repo:
   ```bash
   python3 -S -B <repo>/.claude/hooks/stray_check.py
   ```
   Exit 0: nothing stray. Exit 1: each stray is listed, up to 20.
2. If the copy is not installed, say so and stop.
3. For each stray, propose one home from the repo's layout (the folders `config/`, `src/`, `scratch/` and the others
   its README names). Read the README's layout section first. If no folder fits, the answer is "scratch/ or delete",
   and a new top-level folder is the owner's call.
4. Report in this shape:
   ```
   STRAY FILES: <count> outside the layout
   <path> -> <proposed home> | scratch/ | delete (owner)
   action: move each one after the owner says yes
   ```

## Rules

- Read only. Do not move, rename or delete a file here, even one that is clearly wrong.
- A rule file (CLAUDE.md and the like) is not a stray: the rule guard reports it. Leave it to the owner.
- The session cannot end while strays exist. Say that the owner must file or remove them, and do not hide them.

## When

List the files outside the repo's layout (a new file in the wrong folder, a file dropped at the root) and say where each one belongs. Use at the end of a session, when files appeared in the wrong place, or when someone asks what is out of place. Reads the filesystem only; moves nothing.
