---
name: why-chain-d-tag-ledger
description: Use this whenever a progress line like D191 is cited as settled; it compares D tags in tv-guard/progress.txt and the memory index, then runs a five-step cause chain with the skipped branches named.
---

# why-chain-d-tag-ledger

1. Quote 'D191: fuzz follows the lock to place_real_order' from tv-guard/progress.txt as claim one, and the PC overrides entry from claude_components/memory/MEMORY.md as claim two.
2. Run `grep -o "D[0-9][0-9]*" tv-guard/progress.txt claude_components/memory/MEMORY.md | sort | uniq -c` to list every D tag per file.
3. Ask why five times from D191, noting the branch skipped at each why.
4. Keep if cited tags match in both files, restrict if one side only, discard if a why breaks. Grade S0 to S3; a null result is a full success.

Born from: crucible. Lens: Five Whys. Parents: chain-fork-guard, skip-reason-ledger.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
