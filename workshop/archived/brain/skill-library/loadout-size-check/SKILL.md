---
name: loadout-size-check
description: Check that a mission loads the smallest set of law files and stays within the size law. Use this whenever a session loads several rules files at start.
---

# loadout-size-check

1. List the files loaded.
2. Run `python ../protocol-kit/scripts/pk.py loadout FILE...`.
3. Remove files beyond three law files or past the size flat point.
4. Keep project state apart from law and record the loadout used.

Parents: minimal-genome (smallest set serving the need) x file-digest-cards (short maps of big files) x LOADOUT

Status: Method using protocol-kit's commands; not yet tested on this project.
