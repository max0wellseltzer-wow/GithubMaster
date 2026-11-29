---
name: historian-eye
description: Dates every claim in a text from its years, ISO dates, month names and relative dates, then flags undated claims and claims older than a staleness horizon from today. Use this whenever Max pastes a memo, memory file or state packet and asks what is still current. Pairs with pov-core, lindy, source-labels and memory-prune.
---

# historian-eye

A **time** lens: every sentence is treated as a dated document. The lens finds its anchor (ISO date, `10-09` month-day, `Oct 11`, a year, `3 weeks ago`, `next week`) and ages it against today. A claim older than the horizon is STALE. A claim with no anchor is UNDATED, which means it reads as timeless but is not.

## The tool (ships with this skill)

`historian_eye.py` - pure stdlib on pov-core, selftest 8/8. Reads `text` and `plan`.

```
python historian_eye.py MEMORY.md --opt today=2026-10-16 --opt horizon=30
python historian_eye.py --selftest
```
```
from historian_eye import apply   # apply(subject, kind=None, today=None, horizon=90) -> view dict
```
Example: `[historian-eye] (text) 7 claims: 6 undated, 0 stale (> 90 d), 0 current, 1 forward-dated; oldest past anchor - d old` (the probe's only date is "next week")

## Uses and limits

- Use it on memory files, state packets, RESTART notes and old reports before acting on them.
- The dates come from regexes. A month-day such as `10-09` is read in the reference year. A bare year is dated to mid-year. A number range such as `3-4` can be misread as a month-day.
- Each sentence gets its most specific anchor only. A sentence that cites an old date to make a new point is aged by the old date.
- It does not know when the file itself was written. Pass `today` as the file's date to read it as of then.
