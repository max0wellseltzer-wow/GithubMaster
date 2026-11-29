---
name: packet-sleep-gap
description: Reports how long fable-tvscreener-001 has slept and what changed since, a gap the packet never records. Use this whenever a reactivation packet is about to be handed to a waking session.
---

# packet-sleep-gap

1. The packet says what you are and what you hold open, but not when it was last true, so a waking reader cannot feel how long it slept.
2. Run `git log -1 --format=%ad --date=short -- mindpack/packets/fable-tvscreener-001.md; git log -1 --format=%ad --date=short; grep -c -E "20[0-9]{2}-[0-9]{2}-[0-9]{2}" mindpack/packets/fable-tvscreener-001.md`.
3. Compare the two dates and the date count. Zero dates inside means the gap is invisible to the reader.
4. Draft one line for Max, such as asleep since DATE, N days. Never edit the packet.

Born from: negative-space. Lens: Synectics. Parents: long-job, since-last-sleep-diff.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 3). Its commands ran, status PASS. Not yet shown to help on a real task.

Run on real work 2026-11-05 (cloud): packet changed 2026-11-04, one date inside (2026-10-05); a line, no card (HARVEST_2026-11-05.md).
