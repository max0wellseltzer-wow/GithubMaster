---
name: ledger-skill-has-a-folder
description: Checks whether each skill name in LINEAGE.jsonl exists as a folder in skill-library, because the ledger records birth but never what became of the skill. Use this whenever you rely on the ledger to say a skill exists.
---

# ledger-skill-has-a-folder

1. Extract the `skill` values of the 846 rows of C:/Autotrade/skill-library/lineage-ledger/LINEAGE.jsonl to one file, and list the folders: `ls C:/Autotrade/skill-library > <scratch>/disk.txt`.
2. Compare with `comm -23 <(sort ledger.txt) <(sort disk.txt) | wc -l`, and the reverse.
3. Report names in the ledger with no folder, and folders with no row.
4. The ledger has no status column. A row with no folder is a skill that was born and is gone or never built.

Born from: negative-space. Lens: pilot. Parents: skill-maestro, skill-foundry.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Not yet run on real work.
