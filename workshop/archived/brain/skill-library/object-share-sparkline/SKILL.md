---
name: object-share-sparkline
description: Plots the share of object-level turns across a session as a small ASCII chart. Use this whenever a ledger's single ratio hides when the slide began.
---

# object-share-sparkline

1. From the tag log, compute OBJECT share in each block of ten turns.
2. Pass the series to ascii-sketch and print the sparkline with min, max and last.
3. Mark the first block that sits under the one-to-four line.
4. Add the block size and count under the chart.

Parents: quota-prompt (deliver counts exactly) x ascii-sketch (sparkline with min max last) x DRIFT

Status: Method only: not yet tested on this project.
