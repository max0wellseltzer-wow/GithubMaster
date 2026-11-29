---
name: all-folder-tries
description: Count tries across every folder, log and old run, not just the current project's log, before charging p for selection. Use when a report says only one or a few things were tried.
---

# all-folder-tries

1. Search all result folders and git history for the rule's name and near variants.
2. Add them up, including abandoned runs.
3. Recompute charged p = 1 - (1 - p)^tries.

Parents: Trap X5 (40 variants in a sibling folder) x file-drawer problem

Status: Method only: not yet tested on this project.
