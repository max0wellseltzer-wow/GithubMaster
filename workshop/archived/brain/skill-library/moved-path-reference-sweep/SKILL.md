---
name: moved-path-reference-sweep
description: Find references to old locations listed in the move map that still sit in notes and scripts. Use this whenever Max asks if the move left dangling pointers.
---

# moved-path-reference-sweep

1. Take the source paths left of each arrow: `sed -n 's/^[-* ]*//; s/ *->.*//p' brain/_the-move/move-map.md | sort -u`.
2. Grep the three trees for them, skipping the move files, and group by file: `grep -rnF -f <(sed -n 's/^[-* ]*//; s/ *->.*//p' brain/_the-move/move-map.md) brain plans .claude --exclude-dir=_the-move | sort -t: -k1,1 -k2,2n`.
3. Prefix hits under brain/_archive with the word expected, because they are history. Treat the rest as dangling pointers.

Parents: retire-a-rule (list every reference to a thing) x write-only-log (find paths in code) x P2 grep before accusing

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 0). Not yet run or tested on this project.

Tested: its commands were run after repair, status EMPTY. Job not re-judged since.
