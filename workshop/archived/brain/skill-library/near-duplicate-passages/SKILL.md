---
name: near-duplicate-passages
description: Find passages repeated nearly word for word across notes, which are candidates for one home and a pointer. Use when memory files have grown or a fact must change in many places; reports only.
---

# near-duplicate-passages

`python -I -B scripts/dups.py FOLDER [WORDS=12]`. Backups under `_me` and `_archive` are skipped because they repeat on purpose.

Parents: brain/sleep's 'said twice' x memory-tiers-map

Status: Tool: its selftest passes; its usefulness here is not yet measured.
