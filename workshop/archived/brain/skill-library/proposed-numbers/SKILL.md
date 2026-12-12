---
name: proposed-numbers
description: Find the numbers a draft invents - every number that appears in none of the source texts Max gave and carries no (proposed) or (choice) tag - and every goal capped by the size of the local machine, so Claude's own choices are shown as proposals for Max to confirm instead of passing as settled. Use this whenever Claude turns Max's words into goals, metrics, pass marks, cards or specs, before such a draft is committed, and when Max asks what was assumed or weakened. Pairs with status-honesty, numbers-pass and concession-audit.
---

# proposed-numbers

Learned on 2026-10-17. Turning Max's 100 statistical milestones into goals, Claude did two things wrong:
- It wrote "goals sized for this PC" (at most 2,000 worlds, 5,000 bars, 10 minutes). Max: "Our goals are not
  limited to this PC WHY are you taking LIBERTIES?"
- It filled pass marks with its own numbers (200 bars, 80%, ±20%, at least 30 fixtures) and showed none of them as
  proposals.
A later audit found more untagged numbers in cards that had already been pushed. The fix is mechanical: every number
must trace to a source, or carry a tag.

## The tool

`proposed_numbers.py`, stdlib only, `--selftest` 7/7.

```
python proposed_numbers.py plans/PLAN.md --source max_milestones.md --source plans/TV_BLEND_PLAN_2026-10-12.md
python proposed_numbers.py --selftest
```

It prints `UNTAGGED <number>` and `MACHINE_CAP <phrase>` with the line number, and exits 1 while any remain.

## How to fix what it finds

- **A number Max gave:** add his text as a `--source`.
- **A number Claude chose:** tag it `(proposed)` and list it in the plan's decisions section, so Max can confirm or
  change it.
- **A machine cap:** take it out of the goal. State the goal from what correctness needs, then say where a heavy run
  executes (PC or cloud) as a note, never as a limit.

## Limits

- Matching is by value. A source "30" makes every 30 in the draft look sourced, even one that means something else.
- Numbers inside backticks, item ids, dates, years, shas and section numbers are skipped as non-claims. A real claim
  hidden in a code span is missed.
- 0, 1 and 2 are treated as trivial.
- Accepted tags on a line: (proposed), (choice), (measured …) and (from <source> …). A (from …) tag names a source
  the tool cannot read, such as a commit message or a #41 comment. It is trusted as written, so check it by hand.
- Also skipped:
  - a heading's own section number;
  - section pointers such as "(15.1 point 4)" and "(15.3 S6)";
  - "line N" and "lines a-b";
  - arXiv ids (1207.7330);
  - months (2026-04).
