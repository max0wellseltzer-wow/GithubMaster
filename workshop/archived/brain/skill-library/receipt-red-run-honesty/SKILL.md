---
name: receipt-red-run-honesty
description: Check each card receipt shows a real red run with failures before the green run. Use this whenever Max doubts a receipt's fail-first claim.
---

# receipt-red-run-honesty

1. Run `git ls-files receipts` to see the receipt files.
2. Run `grep -LiE 'fail[a-z]*[: =]+[1-9]' receipts/*.md receipts/*.log | awk '{print "NO-RED",$0} END{print NR,"total NO-RED"}'` to list receipts with no failed count above zero.
3. Open each listed file to confirm it has no red run section, then report the final count.

Parents: card-build-receipt (red then green) x green-after-red (fail then fixed) x HONESTY fail-first

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 1). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
