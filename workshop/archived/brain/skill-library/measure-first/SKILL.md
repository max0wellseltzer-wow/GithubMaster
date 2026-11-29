---
name: measure-first
description: Before optimising code or building a data path, measure where the time or the data actually is, and probe for bulk, batch, calendar and stream routes before downloading things one by one. Use when asked to make something faster, to find free data, or when a job seems slow or stuck.
---

# measure-first

Two misses today came from the same habit: optimising what was already built. (1) The cache re-read and re-hashed every
up-to-date file once per indicator: 25 ms a check, about 90 minutes of nothing, until a one-minute timing showed it; a size and
modified-time check made it 0.9 ms. (2) Free data was fetched one stock at a time while one request could return the whole market
(Nasdaq's listing: 7,004 stocks, sector and market cap, in 1.9 s).

## Speed
1. Time the "nothing changed" path first. Run the operation 200 times on real data, print ms per item, then multiply by the real
   count (stocks x indicators). The slowest line of a long job is usually the checking, not the work.
2. Use `python tools/jobs.py` to see whether a job is moving, and `refresh.progress.json` (written by `fast refresh`) to see how
   far and how fast. Silence is not a measurement.
3. Name the machine and the load ("3.9 GB, build running"). Report ms or stocks per minute, never "faster".
4. Prove the shortcut gives the same answer (skill `fast-path-proof`) and plant bugs in it (skill `plant-the-bug`).

## Data: probe in this order before building anything
1. **Bulk file** (one file for the whole market, one date).
2. **Batch endpoint** (many symbols per call; find the real limit: Yahoo spark took 20, rejected 100).
3. **Calendar** (earnings, dividends, splits by date).
4. **Stream** (websocket / server-sent events).
5. Only then one-request-per-symbol.
For each: call it with `curl -s -m 20 -D -`, look at status, size, time and the cache headers, save a trimmed real response as a
fixture, and read its terms before relying on it (or mark "terms NOT READ"). If Python's TLS rejects a chain that Windows accepts,
fetch through `curl.exe`; never switch certificate checking off.
Grade every claim: MEASURED (ran here), PROBED (answered, nothing built), MEMORY (my recollection of docs), IDEA.

## The tool (ships with this skill)
```python
from measure import time_it, project, report, compare
t = time_it(lambda: check_one(path), n=200)                     # min / median / max ms per call
print(report("up-to-date check", t, count=7000 * 12, machine="3.9 GB, build running"))
compare(baseline_timing, shortcut_timing)                        # speedup from medians
```
`python measure.py --selftest`. It times the callable N times, projects ms/item to the real count in minutes, and writes
the one-line report with the machine/load and a grade from MEASURED / PROBED / MEMORY / IDEA (other labels are refused).
It does not prove a shortcut gives the same answer - that stays with fast-path-proof.
