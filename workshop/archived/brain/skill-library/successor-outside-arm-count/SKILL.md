---
name: successor-outside-arm-count
description: Counts which result lines on the token board name an outside arm, so no change is trusted on its author's own say-so. Use this whenever a session wants to treat its own edit to a CLAUDE.md file or skill as verified.
---

# successor-outside-arm-count

1. Run `awk '/^- [0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f],/{h++} /against|control|baseline/{c++} END{print h" hash lines, "c" lines naming an arm"}' brain/ideas/2026-11-01_token-board.md`.
2. Restate each hash line three ways: it passed, it beat a named control, a different run than the author's measured it. Only the third form counts as outside.
3. List hash lines where the measuring session also made the change as uncertified.
4. Report the list and counts only. Do not edit the board.

Born from: outside. Lens: Shannon's restatement. Parents: skill-maestro, rule-edit-gate.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
