---
name: pulsar-timing
description: Time a scheduled job the way radio astronomers time a pulsar - fit its period from run timestamps, then read the timing residuals for missed ticks (with the dates they should have run), glitches (a jump to a new time that persists), drift (the schedule creeping later or earlier per cycle), jitter, and STOPPED when the job has gone silent past its period. Use this whenever Max asks whether the nightly job, a poller, a backup or any scheduled task is really running on time, why a forward record stopped growing, when a job last ran and when it should run next, or whether a schedule has quietly slipped. Pairs with cron-parse, long-job, built-not-wired, changepoint and interval-merge.
---

# pulsar-timing

A pulsar ticks so regularly that any disturbance shows up in its timing residuals: observed arrival minus the arrival the fitted period predicts. A scheduled job is the same kind of object. This would have caught the screen snapshot that went silent on 2026-10-11 the day it happened, instead of five days later.

## The tool (ships with this skill)

`pulsar.py` - pure stdlib, selftest 7/7:

```
from pulsar import timing
timing(run_timestamps, now=None, period=86400)   # epoch seconds or datetimes
# -> {verdict STEADY|IRREGULAR|STOPPED, period_s, missed[], glitch, drift_s_per_cycle, jitter_s, since_last_s, expected_next}
python pulsar.py runs.txt --period 86400
```

- Pass `period` when you know the intended schedule (daily = 86400). Otherwise it's fitted by least squares on integer cycle numbers.
- First real run (2026-10-16), on `data/nightly/NIGHTLY_LOG.jsonl`: every nightly step has **exactly one** real (non-dry-run) run. The nightly has never run as a schedule, so there's nothing to time yet, and the tool refuses below 3 runs rather than guessing.

## Uses and limits

It times one job from its own timestamps. To check whether a job is installed at all, use `built-not-wired`. Glitch detection needs at least 6 runs. A job with genuinely irregular timing (event-driven) isn't a pulsar, so read `jitter_s` before trusting the verdict.
