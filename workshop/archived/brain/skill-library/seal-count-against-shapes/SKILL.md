---
name: seal-count-against-shapes
description: Use this whenever a layout seal is added and you need to know if tv-shapes noticed; it follows the max_ae pull to one count pair.
---

# seal-count-against-shapes

1. Read shared/layout_seals.chain.jsonl and name the pull: each seal adds a line while shapes stay fixed, so more proof costs more upkeep.
2. Run `grep -c '"set":"max_ae"' shared/layout_seals.chain.jsonl; grep -rl 'max_ae' tv-shapes/shapes tv-shapes/tests.json 2>/dev/null | wc -l` to print seal lines, then tv-shapes files citing the set.
3. Stop after that pair. Report both numbers and whether a seal can be added without touching tv-shapes.

Born from: bounded-fascination. Lens: TRIZ. Parents: pull-count-secret-patterns, branch-followup-scan.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
