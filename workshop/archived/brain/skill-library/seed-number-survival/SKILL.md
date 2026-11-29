---
name: seed-number-survival
description: Lists the numbers, thresholds and negations that a distillation lost. Use this whenever a short version of a text is about to replace the original.
---

# seed-number-survival

1. Extract numbers and negation words from the full text and the seed with Grep.
2. Run `pk.py numcheck SEED FULL` for numbers in the seed absent from the source.
3. List source numbers absent from the seed.
4. Report both lists; a lost threshold means the seed does not carry that gate.

Parents: squash (what survives a budget) x meaning-drift (negation and number flips) x HONESTY

Status: Method using protocol-kit's commands; not yet tested on this project.
