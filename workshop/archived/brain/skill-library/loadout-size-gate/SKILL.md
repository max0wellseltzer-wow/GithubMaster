---
name: loadout-size-gate
description: Checks a planned set of law files against the size law before a session loads them. Use this whenever Max or a session proposes adding a file to the always-loaded context.
---

# loadout-size-gate

1. List the files the mission needs and run `python ../protocol-kit/scripts/pk.py loadout FILE...` on them.
2. Read the law-file count and the byte total. Note the ratio to the 6 KB flat point and the 50 KB doubling point.
3. For each file past the 6 KB point, write one line naming the mission step that needs it.
4. Drop the file with no such line and rerun the command. Report both totals.

Parents: context-audit (what is loaded and its cost) x clutter-price (price a file before keeping it) x LOADOUT

Status: Method using protocol-kit's commands; not yet tested on this project.
