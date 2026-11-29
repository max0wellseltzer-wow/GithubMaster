---
name: ask-repeat-tally
description: Tallies lines in STATE_PACKET.md where an ask was repeated or a claim corrected, as a floor for goal 71. Use this whenever Max's repeats or corrections need a count.
---

# ask-repeat-tally

1. Run `grep -n -i -E 'again|repeat|re-ask|correct|retract|wrong' STATE_PACKET.md | cut -c1-160` to list candidates.
2. Sort each hit into repeated ask, corrected claim, or unrelated, and tally against the 139 lines.
3. Before counting, state what the packet can see. It logs merges, not the conversation, so the count is a floor.
4. Report the tally with the three hit types and write nothing to the packet.

Born from: empty-job. Lens: Muraqaba. Parents: session-inspiration-packet, packet-recital-claims.

Status: Method judged by two blind Sonnet judges (useful 1, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
