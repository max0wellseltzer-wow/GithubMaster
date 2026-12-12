---
name: turn-tagger
description: Tags each turn of a session transcript OBJECT, META or MIXED and prints the counts. Use this whenever a long session may have drifted into talking about itself.
---

# turn-tagger

1. Split the transcript into turns and read each in a slice.
2. Run `pk.py tag LOG OBJECT|META|MIXED "note"` for every turn.
3. Run `pk.py ledger LOG` and read the ratio.
4. Split the run into four panels and print the ratio in each to show where the META turns sit.

Parents: scope-creep-check (compare done versus asked) x small-multiples (split into panels) x DRIFT

Status: Method using protocol-kit's commands; not yet tested on this project.
