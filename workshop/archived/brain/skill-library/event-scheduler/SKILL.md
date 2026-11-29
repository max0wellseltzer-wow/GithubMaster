---
name: event-scheduler
description: A heapq-based time/priority event scheduler with a simulated clock for discrete-event simulation - schedule(at, fn/payload, priority), stable FIFO tie-breaking, O(1) cancel (lazy deletion), recurring events (every N, up to count), peek/next_due, and run_until(t) that fires everything due including events handlers schedule while running. Use this whenever Max wants to simulate a market/order book/queue/poller timeline, replay events in time order, backtest something event-driven (fills, expiries, settlements, rebalances on a calendar), model "what fires when" for jobs and timers, or asks for a priority queue of timed tasks or a deterministic fake-clock timeline. Pairs with topo-sort (dependency order instead of time order), interval-merge, long-job, token-bucket and monte-carlo-paths.
---

# event-scheduler

Many problems are "things happen at times, and handling one thing schedules others": order expiries, settlement dates, poll timers, queue arrivals. A discrete-event scheduler keeps them in a heap keyed by (time, priority, insertion order), jumps the simulated clock straight to the next event, and makes the order of simultaneous events deterministic, so a simulation gives the same answer every run.

## The tool (ships with this skill)

`scheduler.py` - pure stdlib, selftest 8/8:

```
from scheduler import Scheduler
s = Scheduler(start=0.0)
eid = s.schedule(5.0, fn=on_expiry, payload=order, priority=0)   # fn(sched, payload)
s.schedule(0.0, payload="rebalance", every=7.0, count=52)       # recurring
s.schedule_in(2.5, payload="ping")                               # relative to s.now
s.cancel(eid); s.peek(); s.next_due(); len(s)                    # live events only
fired = s.run_until(365.0)    # [(time, payload), ...]; s.now == 365.0 afterwards
python scheduler.py --selftest
```

- Order: earlier time first, then lower `priority` number, then FIFO by insertion (a recurring event's next occurrence counts as inserted when the previous one fired).
- `schedule` rejects times before `now` (and NaN), `every <= 0`, `count < 1`, `count > 1` without `every`; `run_until(t)` rejects `t < now`.
- Handlers may schedule (including at the current instant) and cancel; anything due `<= t` fires within the same `run_until`.
- `step()` fires one event; `run_all(max_events=...)` drains the queue and raises instead of looping forever on an unbounded recurring event.

## Uses and limits

Good for deterministic simulations and replays where wall-clock time is irrelevant; for real timers drive it with `run_until(time.monotonic())` from a loop. Limits: single-threaded; cancelled entries stay in the heap until they reach the top (memory grows if you cancel far more than you fire); recurring times accumulate `t + every`, so non-binary steps like 0.1 drift by float rounding over very many repeats - use integer ticks when exact times matter.
