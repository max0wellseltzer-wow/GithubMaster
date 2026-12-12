---
name: claim-from-two-seats
description: Use this whenever a token board result is cited, to test it from a second project seat and say whose position it holds for.
---

# claim-from-two-seats

1. Quote the first line of the board with `head -n 1 brain/ideas/2026-11-01_token-board.md` as claim one, then quote one line from tv-shapes/CLAUDE.md as claim two.
2. Run `grep -c 'CLAUDE.md' brain/ideas/2026-11-01_token-board.md && wc -l tv-shapes/CLAUDE.md` from the repo root. It prints how many board lines mention CLAUDE.md, then the line count of the seat's file.
3. Repeat the 3-run commit task inside tv-shapes. Keep the result if both seats match, restrict it if one seat matches, and discard it if neither does.
4. Grade S0 to S3, S1 at most. A null result is a full success.

Born from: crucible. Lens: Zhuangzi perspectivism. Parents: token-board-reconcile, token-claim-measured-ratio.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS, after one repair. Not yet shown to help on a real task.
