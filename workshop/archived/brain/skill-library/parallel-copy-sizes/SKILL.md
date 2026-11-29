---
name: parallel-copy-sizes
description: Compares the backup pairs listed in brain/_sleep/sources.txt by byte count. Use this whenever a backed-up file is edited.
---

# parallel-copy-sizes

1. Banned: the path-exists linter for sources.txt and tv-screener/tests.json. This skill reads only the backup pairs.
2. List pairs with `grep '^backup' brain/_sleep/sources.txt`.
3. Compare sizes with `wc -c brain/_me/global-CLAUDE.md ~/.claude/CLAUDE.md`. Unequal sizes mean the copies differ.
4. Run `grep -c 'sources.txt' tv-screener/tests.json`. Zero means no test fixes the wording.

Born from: cagewright. Lens: Sutta oral transmission. Parents: sleep-sources-staleness-rate, backup-witness.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
