---
name: non-code-work-coverage
description: Use this whenever the handoff six rooms note is said to cover all work. It counts mentions of brain/my-business and everyday non-code work, since a count of 0 means that room is missing.
---

# non-code-work-coverage

1. Run `grep -c 'my-business' brain/ideas/2026-11-05_handoff-six-rooms.md` from the repository root.
2. Run `grep -ciE 'everyday|non-code|errand|invoice' brain/ideas/2026-11-05_handoff-six-rooms.md`.
3. Two counts of 0 mean the 99-line note plans nothing for non-code work, so handoffs built from it will omit that work.

Born from: empty-job. Parents: settled-mention-since, handoff-link-census.

Status: Read and kept by a living Claude (useful 2, fascinating 2): finds the room the handoff design has no word for: my-business and everyday work. Commands checked, status PASS. Not yet shown to help on a real task.
