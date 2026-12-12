---
name: backup-halves-match
description: Matches the two halves of the backup claim, GitHub holds the copy in _decisions.md and the off-PC witness in the cadence chain, and lists what is taken and what is unmatched. Use this whenever a claim is split across files.
---

# backup-halves-match

1. Run `grep -o -i "github[^,;\"]*" brain/_decisions.md shared/cadence.chain.jsonl | head -6` to print each half with its file.
2. The halves match only if both name GitHub as the holder of the off-PC copy. A file with no hit is an unmatched half.
3. List what you took from each file and what you gave back, such as an unmatched flag. Edit nothing.

Born from: register. Lens: Honorable Harvest (Kimmerer). Parents: backup-witness, decision-claims-recheck.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
