---
name: five-bin-note-map
description: Sorts every claim in one brain idea note into five bins with all counts shown. Use this whenever Max wants to know what a note in brain/ideas really established before it is reused.
---

# five-bin-note-map

1. Pick one note from brain/ideas/INDEX.md and list each claim using only the note's own definitions.
2. Write the claims to a CLAIMS.json file and run python ../protocol-kit/scripts/pk.py bins on it.
3. Report VERIFIED-NOVEL, VERIFIED-KNOWN, FAILED, UNVERIFIABLE-AS-STATED and OPEN-WITH-DECIDER counts, zeros included.
4. Print the missing-pieces list the command gives and file it beside the note, not inside it.

Parents: memory-prune (read-only review list with reasons) x claim-status-labels (access label per row) x TRIAGE five-bin map

Status: Method using protocol-kit's commands; not yet tested on this project.
