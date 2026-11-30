---
name: map-truth
description: Check that every file path named in a map, README or CLAUDE.md really exists. Use after reorganizing a folder or cutting a memory file; reports only.
---

# map-truth

`python -I -B scripts/map_truth.py FILE [BASE_DIR]` lists backticked paths that don't exist, resolved beside FILE and from BASE_DIR.

Parents: PLANS DRIFT line x brain/CLAUDE.md x sleep's orphan check

Status: Tool: its selftest passes; its usefulness here is not yet measured.
