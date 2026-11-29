---
name: packet-name-match-count
description: Checks whether the packet name and its stated promise match what the text asks. Use this whenever a mindpack packet is reused or renamed.
---

# packet-name-match-count

1. Run `awk '/tvscreener/{t++} /[?]/{q++} END{print "name-hits",t+0,"question-lines",q+0,"lines",NR}' mindpack/packets/fable-tvscreener-001.md`.
2. Compare question-lines to the closing rule of one question at most.
3. Compare the title word Reactivation with what the body instructs, and list each mismatch in one line.

Born from: free-play. Lens: Confucian rectification of names. Parents: promise-ledger, peacock-tail.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
