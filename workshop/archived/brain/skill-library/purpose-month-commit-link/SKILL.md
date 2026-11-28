---
name: purpose-month-commit-link
description: Fill a purpose-log month's commits field as a candidate list from git, without writing it in. Use this whenever the question is whether a month's work changed a decision.
---

# purpose-month-commit-link

1. Read the month with `grep -o '"month": "[^"]*"' plans/PURPOSE_LOG.jsonl`, here 2026-10.
2. Run `git log --since=2026-10-01 --until=2026-11-01 --oneline -- DECISIONS.md plans` to list candidate shas.
3. Run `git log --since=2026-10-01 --until=2026-11-01 -p --format= -- DECISIONS.md | grep -c '^+| D[0-9]'` to count D rows added.
4. Report the shas and the count as a candidate for Max's answer, without writing the commits field.

Born from: round-one. Lens: pilot. Parents: list-position-bias, git-deleted-note-recovery-list.

Status: Method judged by two blind Sonnet judges (useful 1, 2; fascinating 0, 1). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
