---
name: compose-law-files
description: Merges two law files into one candidate and lists where their invariants clash. Use this whenever Max asks to combine two prompt or rules files into one.
---

# compose-law-files

1. Read both files in slices and list each one's invariants as short sentences.
2. Choose segments from each and write the child file in the scratch folder.
3. Compare invariant lists and print every clash, such as one part allowing what the other bans.
4. Run pk.py loadout on the child and file the clash list beside it.

Parents: cross-breed (pick a reproduction operator) x chimera (find where fused parents break) x LOADOUT

Status: Method using protocol-kit's commands; not yet tested on this project.
