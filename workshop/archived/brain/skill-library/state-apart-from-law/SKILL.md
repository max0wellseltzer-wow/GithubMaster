---
name: state-apart-from-law
description: Separates project state from law inside a loaded file set so state can change without touching the rules. Use this whenever a context file mixes standing rules with current status lines.
---

# state-apart-from-law

1. Read the file in slices and tag each paragraph LAW or STATE (dates, counts, to-dos, branch names are STATE).
2. Print the share of bytes per tag with `wc -c` on each extracted part.
3. Propose a layout where STATE sits in a separate file named in one line of the law file.
4. File the proposal in brain/ideas/ as a note; make no edit to the original.

Parents: epigenetic-switch (frozen base plus separate overlay) x session-ledger (keep state on a resume page) x LOADOUT

Status: Method only: not yet tested on this project.
