---
name: restart-supersede-chain
description: Order the RESTART files in plans by version and show what each one dropped from the previous. Use this whenever Max asks what the newest restart forgot.
---

# restart-supersede-chain

1. Order the files by version: `ls plans/RESTART_*.md | sort -V`.
2. Count lines each file dropped from its predecessor: `ls plans/RESTART_*.md | sort -V | awk 'NR>1{print p, $0} {p=$0}' | while read -r a b; do echo "$a -> $b: $(grep -vxFf "$b" "$a" | wc -l) removed"; done`.
3. Print the v7 to v8 removals with `a=$(ls plans/RESTART_*v7*.md); b=$(ls plans/RESTART_*v8*.md); grep -vxFf "$b" "$a"`. Then ask Max whether any were meant to go.

Parents: diff-patch (diff two texts) x petrie-seriation (order versions) x S1 hunt the mismatch

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 1). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
