---
name: cron-parse
description: Parse standard 5-field cron expressions (minute hour day-of-month month day-of-week, with *, lists, ranges, steps, JAN/MON names, DOW 7 = Sunday, @daily-style macros) using the Vixie rule that a restricted DOM and a restricted DOW are ORed. It computes the next N runs, the previous run and "does it fire at t" for naive or UTC times, explains the expression in plain English, and lints common mistakes ("* 9 * * *" fires 60 times, Feb 30 never fires, Feb 29 only in leap years, uneven */7 steps). Use this whenever Max writes or reviews a cron line, a Task Scheduler or cloud-routine schedule, a nightly chain or poller cadence, asks "when will this next run?", "why did it run 60 times?", "why didn't it fire on the 31st?", or needs to check whether a job should have fired at a given time. Pairs with event-scheduler, long-job, chain-the-queue, feed-poller-add and interval-merge.
---

# cron-parse

Cron lines are short, and they hide surprises: `* 9 * * *` runs sixty times, `0 0 13 * FRI` runs on every 13th and also on every Friday, `0 0 */2 * FRI` runs only on odd-numbered Fridays, and `0 0 31 * *` skips five months of the year. This tool parses an expression the way Vixie cron and cronie do, computes when it runs, says in plain English what it does, and warns about the usual traps before the schedule ships.

## The tool (ships with this skill)

`cron.py` - pure stdlib, selftest 10/10:

```
from cron import Cron, next_runs, prev_run, fires_at, explain, lint, CronError
c = Cron("*/15 9-17 * * MON-FRI")
c.next(datetime(2026, 10, 15, 8, 0), 5)    # next 5 runs strictly after the given time
c.prev(datetime(2026, 10, 15, 8, 0))       # latest run strictly before (None if none in 400 years)
c.fires_at(t)                              # True if it fires in the minute containing t
c.explain()   # 'Every 15 minutes during hour 9 through 17, on Monday through Friday'
c.lint()      # list of warnings
python cron.py "0 0 29 2 *" --from 2026-03-01 -n 3   # explain + warnings + next runs
python cron.py --selftest
```

- Day rule (Vixie): if the DOM field or the DOW field starts with `*`, a day must match both. If both are restricted, a day matches when either one does. `*/2` in DOM counts as "starts with `*`", so it is ANDed. `lint` reports which rule applies.
- Names are case-insensitive (`jan`, `MON-FRI`). DOW `7` means Sunday, and `5-7` gives Fri, Sat, Sun. A wrapped range such as `FRI-SUN` is rejected as reversed; write `5-7`. The form `a/s` is read as `a-max/s` and flagged as non-portable.
- Rejected with `CronError`: a field count other than 5, out-of-range values (minute 60, hour 24, DOM 0 or 32, month 13, DOW 8), step 0, reversed ranges, empty list items, unknown names, and `@reboot`.
- Times: naive datetimes are treated as wall-clock time with no DST. UTC-aware datetimes come back UTC-aware, and any other offset raises `ValueError`. **Time zones and DST are out of scope.** Convert to UTC first. A local-time cron around a DST change (a skipped or repeated hour) is not modelled.
- The search runs over at most 400 years, which is one Gregorian cycle, so `[]` or `None` really means "never fires". For example, `0 0 30 2 *` returns `[]`, and `lint` says why.

## Uses and limits

Use it to check a schedule before you hand it to Task Scheduler, a cloud routine or a crontab, to work out whether a nightly job should have run by now (compare `prev(now)` with the last log line), to list the next week of runs for a chain, or to explain an inherited cron line. The selftest compares next and previous runs against a brute-force minute scan over 2 years for 40 random expressions. It also covers OR and AND day semantics, month ends, Feb 29 across the non-leap year 2100, steps, names, 16 invalid expressions and the lint warnings. Limits: standard 5-field cron only, so there is no seconds field, no year field, and none of the Quartz `L`/`W`/`#`/`?` extensions. The explanation is functional English, not polished prose.
