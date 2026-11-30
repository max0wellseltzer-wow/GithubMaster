---
name: pine-repaint-barstate-grep
description: Finds Pine logic that uses barstate or realtime-only branches, so the live value differs from the historical value. Use this whenever a ported indicator disagrees live and on history.
---

# pine-repaint-barstate-grep

1. Run `grep -rnEi "barstate|varip|realtime" tv-screener/indicators | head -40` from the repo root. It prints every repaint-prone line with file and line number.
2. For each hit, list what changes when the last bar is incomplete.
3. Run the indicator with the last bar dropped and with it present, then diff the last output.
4. List indicators whose last value changes.

Parents: indicator-parity (certificate) x feed-revision-rate (revisions by bar age) x STEERING-S1-hunt-the-mismatch

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 1). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
