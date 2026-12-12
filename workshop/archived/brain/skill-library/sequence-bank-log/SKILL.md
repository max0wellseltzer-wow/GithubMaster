---
name: sequence-bank-log
description: Keep a log of every integer sequence a project computes with its definition, offset and query result. Use this whenever the same project keeps producing sequences.
---

# sequence-bank-log

1. Create a file sequences.txt under the project with one line per sequence and its definition.
2. Add the first 20 terms, the offset and the script that made them.
3. For each, run `python ../protocol-kit/scripts/pk.py oeis N1 N2 N3 ...` and note the result.
4. Report counts of identified, unidentified and unsearched sequences.

Parents: count-min-sketch (counting repeated items) x hyperloglog (counting distinct items) x S6 bank sequences

Status: Method using protocol-kit's commands; not yet tested on this project.
