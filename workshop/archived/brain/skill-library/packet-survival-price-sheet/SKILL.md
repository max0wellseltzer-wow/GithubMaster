---
name: packet-survival-price-sheet
description: Prices 7-day survival of the code each forked cloud packet asked someone to land, across projects. Use this whenever a packet entry says to change code and you need to know whether that change outlived a week.
---

# packet-survival-price-sheet

1. Run `grep -oE '"(seq|time_utc)": ?("[^"]*"|[0-9]+)' plans/from_cloud_branches/intelligent-gates_packets_chain_fork_2026-10-10.jsonl.txt` to list each entry's seq and time.
2. Read each body text and write what it asks someone to do, and by when. Skip entries that ask for nothing.
3. For each file named, run git log with --since set to the entry time and count commits in the next 7 days that rewrote it.
4. Report survived over landed per project. Make no edits.

Born from: empty-job. Lens: Mimamsa. Parents: landing-inbox, land-a-change.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
