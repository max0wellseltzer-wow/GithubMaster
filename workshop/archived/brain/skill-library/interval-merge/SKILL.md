---
name: interval-merge
description: Interval toolkit - merge overlapping intervals, intersect two interval lists, sweep-line peak concurrent overlap (and when it happens), gaps and covered length inside a window, and fast point-in-intervals queries via bisect, with an explicit half-open vs closed convention. Use this whenever Max wants to merge trading sessions or market hours, find data outages or missing-bar gaps, compute uptime/coverage of a feed, count how many jobs/positions/holds overlap at once (peak concurrency), intersect two schedules, check whether a timestamp falls inside any session, or asks "when were we not covered?" / "what's the most that ran at the same time?" - and to verify intervals TILE a range exactly (no gaps, no overlaps, every point covered once - bin edges, time windows, key-range shards, schedule blocks; "do these cover everything with no overlap?"). Pairs with union-find, conserve-check, topo-sort, data-hygiene, and long-job.
---

# interval-merge

Many timing questions are interval questions: when was the feed down, which hours do two exchanges share, how many jobs ran at once, was this trade inside a session. This tool answers them with sorting and sweeps instead of hand-written loops, and it makes you pick one rule for touching endpoints so that 9:30-16:00 followed by 16:00-20:00 is handled the same way every time.

## The tool (ships with this skill)

`intervals.py` - pure stdlib, selftest 8/8:

```
from intervals import merge, intersect, max_overlap, gaps, coverage, IntervalIndex
merge([(9, 12), (11, 16), (16, 18)])        # [(9, 18)]  (touching joins: the union is contiguous)
intersect(nyse_hours, lse_hours)            # shared windows
max_overlap(job_runtimes)                   # (peak_count, earliest_time_peak_is_reached)
gaps(outages, lo, hi); coverage(feed_up, lo, hi)   # holes in / covered length of [lo, hi)
idx = IntervalIndex(sessions); idx.contains(ts); idx.find(ts)   # O(log n) bisect
python intervals.py --selftest   # merge/overlap/coverage/intersect/point vs brute force, 400 random lists each
```

- `closed=False` (default) means half-open `[start, end)`: `(1,3)` and `(3,5)` do NOT overlap, peak = 1, intersection empty, 3 is not in `(1,3)`, and `(2,2)` is empty and dropped. `closed=True` means `[start, end]`: they overlap at 3 (peak 2 at t=3, intersection `[(3,3)]`) and `(2,2)` is a point.
- Any interval with start > end raises ValueError (never silently swapped). Works with ints, floats, or epoch seconds; the `gaps`/`coverage` window is always `[lo, hi)`.

## Uses and limits

Use it to turn a list of outage records into total downtime, find the gaps in a bar history before trusting a backtest, count peak concurrent holds against a position limit, or check a fill timestamp against session hours. Limits: `merge` loses which original interval covered a point (IntervalIndex answers "is it covered", not "by whom"); everything is in memory and O(n log n); timezones and DST are your job, so convert to one clock (UTC epoch) first.

## Exact tiling check (merged from tessellation)

A tessellation covers with no gaps and no overlaps. A gap means something falls through uncovered; an overlap means something is counted twice - both bugs, both easy to miss by eye.

```
from tessellation import check_cover
check_cover([[0, 3], [3, 7], [7, 10]], lo=0, hi=10)   # -> {covers: True, gaps: [], overlaps: []}
python tessellation.py --selftest   # 6/6
```
`covers` is True only if the intervals exactly tile `[lo, hi]`; `gaps` and `overlaps` name WHERE it breaks; order doesn't matter. Then `conserve-check` can confirm the counts across the bins sum to the whole.
