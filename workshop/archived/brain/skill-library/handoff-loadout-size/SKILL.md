---
name: handoff-loadout-size
description: Measures the context a handoff asks the next session to load and compares it to the size law. Use this whenever a handoff names many files to read.
---

# handoff-loadout-size

1. Extract the file list from the handoff.
2. Run pk.py loadout on those files.
3. Report law-file count and total bytes against 6 KB and 50 KB.
4. Suggest which file to drop and which to read by slice.

Parents: handoff-pack (what it cannot see) x skills-index (generated catalog) x LOADOUT never over 3 law files

Status: Method using protocol-kit's commands; not yet tested on this project.
