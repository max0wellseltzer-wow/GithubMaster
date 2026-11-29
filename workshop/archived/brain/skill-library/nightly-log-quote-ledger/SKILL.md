---
name: nightly-log-quote-ledger
description: Use this whenever a plan leans on the nightly console log, to count what the log gives it and list every dependency missing from MAX_QUOTES.json, the only thing a plan may rest on.
---

# nightly-log-quote-ledger

1. Run `grep -o "'FAILED': [0-9]*" data/nightly/nightly_console.log | awk '{n++; s+=$2} END {print n, s}'` to get batch lines and total failures.
2. Run `tail -n 1 data/nightly/nightly_console.log` and record the anchor-witness exit code and seconds.
3. Open C:\Autotrade\plans\MAX_QUOTES.json and mark each figure above as quoted or not quoted there.
4. Report the biggest unquoted dependency first, then name the smaller task that drew attention away from it.

Born from: wish. Lens: Hamming. Parents: approval-ledger, plant-ledger.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
