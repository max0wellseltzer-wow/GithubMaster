---
name: progress-year-later-glossary
description: Reads tv-core/progress.txt as a stranger would a year on and lists the terms, ids and long lines that only make sense today. Use this whenever the log is about to be relied on after a long gap.
---

# progress-year-later-glossary

1. Run Select-String -Path tv-core/progress.txt -Pattern '\b[A-Z][A-Z_]{3,}\b' -AllMatches and tally each token across the 122 lines.
2. List tokens found on exactly one line, with line numbers, since a later reader cannot cross-check them.
3. Run Select-String for 'D\d+' ids and report any id cited once and never explained on its own line.
4. Flag lines over 1500 characters where the outcome sits only in the last sentence.
5. Report only and edit nothing.

Born from: free-play. Lens: Marcus Aurelius, view from above. Parents: plan-card-fold, over-the-shoulder.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Not yet run on real work.
