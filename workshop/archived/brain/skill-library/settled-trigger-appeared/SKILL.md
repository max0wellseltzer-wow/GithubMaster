---
name: settled-trigger-appeared
description: Checks whether the event named in a "reopen when" cell of brain/_sleep/settled.tsv has happened in git since the row's date. Use this whenever you open settled.tsv or are about to say a settled question is still closed.
---

# settled-trigger-appeared

1. Run `cut -f1,2,4 brain/_sleep/settled.tsv` to read each row's id, date and reopen-when cell: row 2 reopens when design-rules is revived, row 1 when the dials line stops being a per-prompt template setting.
2. Run `git log --since=2026-10-27 --diff-filter=A --name-only --format= | grep -i design-rules` and `git log --since=2026-10-27 -i --grep=dials --oneline`.
3. Say per row whether the trigger appears: no hits means still closed. A hit is a prompt to ask Max, not a reopening.

Born from: lens-verbalized. Lens: pilot. Parents: bar-label-open-versus-close-check, record-row-append.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
