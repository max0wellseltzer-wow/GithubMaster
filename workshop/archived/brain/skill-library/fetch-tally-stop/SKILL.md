---
name: fetch-tally-stop
description: Use this whenever a blend errata entry about counting tries meets the fetch log, to follow the pull to one number and stop.
---

# fetch-tally-stop

1. Pull: E15 in tv-blend/errata.md says a try must be counted before scoring; brain/library/fetch.log opens with 21153 planned fetches.
2. Run `grep -c -i '403\|error\|fail' brain/library/fetch.log`.
3. Stop there. Set that count against 21153 and the 1151 log lines, and note which host or status receives the failures.

Born from: bounded-fascination. Lens: Sower (Mark 4). Parents: errata-fascination-overlap, errata-class-falsifier.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
