---
name: forward-peeking-log
description: Records every look at a running forward test so peeking is counted rather than hidden. Use this whenever someone checks interim forward results.
---

# forward-peeking-log

1. Append a dated line to a looks file each time results are read, with the n and the statistic seen.
2. Evaluate the stopping rule only through the sprt-sequential skill.
3. Run `git log` on the file to confirm lines are append only.
4. Report the number of looks next to any final p-value.

Parents: sprt-sequential (peeking cost) x lock-preflight (print effects before irreversible steps) x HONESTY ledger

Status: Method only: not yet tested on this project.
