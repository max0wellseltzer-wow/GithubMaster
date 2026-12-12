---
name: precedence-card
description: Writes the order commitments, then behavior, then method for a set of instructions and checks that no line contradicts it. Use this whenever two loaded files give instructions that could collide.
---

# precedence-card

1. Extract the imperative lines from each file with Grep and sort them into commitments, behavior or method.
2. Print all three tiers in a table, one row per line, with its file and line number.
3. List each pair where a lower tier line forbids a higher tier one, and the gate-beats-steering cases.
4. Send the pairs to Max. Make no edits to the files.

Parents: restriction-matrix (rank readings and lock one) x hl9-rules (print every rule row) x LOADOUT

Status: Method only: not yet tested on this project.
