---
name: packet-claims-vs-desk-log
description: Compares what the reactivation packet silently assumes about tv-desk with what progress.txt can confirm or refute. Use this whenever a packet is about to be handed to a fresh session.
---

# packet-claims-vs-desk-log

1. Read mindpack/packets/fable-tvscreener-001.md and list each statement about tv-desk that cites no source.
2. Run `grep -o -i "expected[^.]*" tv-desk/progress.txt; grep -n -i "tv-desk" mindpack/packets/fable-tvscreener-001.md`.
3. Mark each packet claim confirmed, refuted, or only expected, since progress.txt calls the 51 passed count expected.
4. Report the merged table and change nothing.

Born from: counterweight. Lens: Conceptual blending. Parents: packet-fork-session-bookends, cold-replication.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
