---
name: never-lose-wish-resolver
description: Turns "never lose anything" into a yes/no test by checking that each file Max's wish items name is in brain/_sleep/manifest.tsv with a hash. Use this whenever Max says nothing must be forgotten and you must show what is covered.
---

# never-lose-wish-resolver

1. The wish files are listed in `brain/library/memory-vein/reports/folders.md` section 3, items 10-18 (for example claude_components/memory/archive-max-prompts.md and plans/MAX_CARD_SCAN_NOTHING_FORGOTTEN_2026-10-31.md). Extract their paths with grep.
2. For each path, run `grep -c -F "<relative path>" C:/Autotrade/brain/_sleep/manifest.tsv` and `test -f`.
3. Print a table of path, in manifest yes/no, exists yes/no. The vague wish is now an observable score: covered paths out of listed paths.

Born from: max-wish. Lens: pilot. Parents: idle-load-sweeper, plant-ledger.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Not yet run on real work.
