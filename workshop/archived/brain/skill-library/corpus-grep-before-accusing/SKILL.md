---
name: corpus-grep-before-accusing
description: Search Max's corpus for the allegedly missing item before saying it was missed. Use this whenever a report says the corpus lacks a result, step or definition.
---

# corpus-grep-before-accusing

1. Write the item's name and three alternate spellings.
2. Run Grep over C:\SLOPOG\filesformerging\Mathphysicsprotocallsinprogress with each spelling, read-only.
3. List each hit with file and line.
4. Only if all searches are empty, write NOT-FOUND-IN-CORPUS with the searches used.

Parents: cross-repo-reuse (list reaches across folders with grep evidence) x attention-residue (find repeated mentions that never reach done) x P2 grep the corpus

Status: Method only: not yet tested on this project.
