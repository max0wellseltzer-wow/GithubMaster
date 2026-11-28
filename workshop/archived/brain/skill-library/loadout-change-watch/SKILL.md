---
name: loadout-change-watch
description: Compares today's loaded law files with a saved hash list and reports which ones changed since the last accepted loadout. Use this whenever behavior shifted and the loaded files might have too.
---

# loadout-change-watch

1. Compute `sha256sum` for each law file in the loadout and compare with the saved list in brain/ideas/.
2. For each changed file, run `git log --oneline -5 -- FILE` and `git diff --stat`.
3. Report changed, unchanged and new files, all three counts.
4. Save the new list only when Max accepts the change.

Parents: practice-drift (rule file versus what sessions did) x skill-sync-audit (compare by content hash) x LOADOUT

Status: Method only: not yet tested on this project.
