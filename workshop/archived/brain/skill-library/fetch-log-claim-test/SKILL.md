---
name: fetch-log-claim-test
description: Use this whenever fetch.log is cited as proof of a finished corpus; it tests the finish line with failure counts after clearing the byte-order mark.
---

# fetch-log-claim-test

1. Claim, quoted from brain/library/fetch.log: "FINISHED 2026-10-30 01:20". Paired line from tv-forge/progress.txt: "Session 0 (2026-10-09". The claim is that the log closes cleanly and forge never depended on it.
2. Run `head -n 1 brain/library/fetch.log | sed 's/^\xef\xbb\xbf//'; grep -c -i -E 'error|fail' brain/library/fetch.log; grep -ci fetch tv-forge/progress.txt`.
3. Zero of both keeps it. Few errors restrict it. Many discard it. Grade S0 to S3 and count a null result as full success.

Born from: crucible. Lens: Rumi's polishing. Parents: harvest-log-coverage-gap, brittle-test-audit.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
