---
name: trust-surface-moments
description: Mark the places in a draft reply where Max would have to trust Claude without a check, and attach evidence to each. Use this whenever a reply contains conclusions Max cannot verify from what is shown.
---

# trust-surface-moments

1. List every sentence in the draft that reports a result, count or cause.
2. Beside each, put the command, file path or output that supports it.
3. Where nothing supports it, cut the sentence or tag it as unverified.
4. Run `pk.py numcheck DRAFT SOURCE...` against tool outputs and fix any number it cannot find.

Parents: confabulation-check (claims lacking evidence) x proposed-numbers (invented numbers) x HONESTY

Status: Method using protocol-kit's commands; not yet tested on this project.
