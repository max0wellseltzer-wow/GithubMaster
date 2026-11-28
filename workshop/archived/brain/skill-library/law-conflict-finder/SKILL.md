---
name: law-conflict-finder
description: Finds instructions in two loaded files that answer the same question differently and states which wins by precedence. Use this whenever a session behaves oddly under several instruction files.
---

# law-conflict-finder

1. Grep both files for the same topic words, such as commit, delete, ask and read.
2. Label each hit RULING, PREFERENCE or QUESTION and keep only RULING pairs.
3. For each pair, apply commitments over behavior over method, and name the winner.
4. List pairs with equal tier for Max to settle.

Parents: question-not-ruling (label each clause by kind) x guard-respect (find the allowed reading) x LOADOUT

Status: Method only: not yet tested on this project.
