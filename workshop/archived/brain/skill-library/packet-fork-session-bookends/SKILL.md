---
name: packet-fork-session-bookends
description: Checks whether the cloud packet fork shows a session start read and an end progress write, and says plainly where the memory protocol is only an analogy. Use this whenever a forked packet chain is reviewed.
---

# packet-fork-session-bookends

1. Run `grep -oE '"(seq|kind)":("[^"]*"|[0-9]+)' plans/from_cloud_branches/intelligent-gates_packets_chain_fork_2026-10-10.jsonl.txt` to list each entry's seq and kind.
2. Check the first and last kinds. Only a kind that records a read or a progress write counts as a bookend.
3. State that the file holds state packets, not tool calls, so the view-first rule cannot be linted here. Report only what the kinds show.

Born from: mechanism. Lens: Muraqaba. Parents: chain-fork-guard, chain-query.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
