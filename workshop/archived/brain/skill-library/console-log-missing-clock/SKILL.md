---
name: console-log-missing-clock
description: Use this whenever you need to know what nightly_console.log never records, such as run dates, by sorting each line by how its claim is known.
---

# console-log-missing-clock

1. Run `awk '/APPENDED/{p++} /20[0-9][0-9]-[0-9][0-9]-[0-9][0-9]/{d++} /exit [0-9]+/{e++} END{print p+0" counter lines, "d+0" dated lines, "e+0" exit lines"}' data/nightly/nightly_console.log`.
2. Label counter lines as testimony from the script and exit lines as perception of a process end. Which night it was is only inference.
3. If dated lines are near zero, report that no run can be placed on a calendar. Draft a header line for Max to adopt.

Born from: negative-space. Lens: Nyaya pramanas. Parents: nightly-log-quote-ledger, blind-spot-sweep.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 3). Its commands ran, status PASS. Not yet shown to help on a real task.
