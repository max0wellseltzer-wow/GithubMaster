---
name: feed-harvest
description: Use this whenever Max builds or tests a poller, downloader or feed harvester that must be polite (rate-limited), resilient (retry only real transients, circuit breaker), testable offline (record/replay) and land every batch safely (validated, content-addressed, logged, duplicate-safe). Combines token-bucket, backoff-retry, replay-recorder and data-intake. Also use when a pull saved web pages or refusals as data files.
---

# feed-harvest

A poller step has to do four things: wait its turn, survive a flaky feed without retrying bugs or hammering a service that is down, be testable without the network, and never land an unchecked batch. `Harvester.step()` wires the four sibling tools that do each of these. The fetch function, clock, sleep, RNG and intake timestamp are all injected. It imports their code and copies none.

## The tool (ships with this skill)

`harvest.py` - stdlib plus the sibling tools `token_bucket.py`, `backoff.py`, `replay.py` and `intake.py`, found relative to the file. Selftest 7/7, no network.

```
from harvest import Harvester
h = Harvester(fetch, contract, "feed/store", "feed/intake.wal", source="halts",
              rate=0.5, burst=1, retry_on=(TimeoutError, ConnectionError), max_attempts=4,
              breaker_threshold=5, cooldown=60, quarantine=False,
              cassette=None, clock=time.monotonic, sleep=time.sleep, rng=None, now=None)
rep = h.step(since="2026-10-15")     # kwargs go to fetch(**kw); fetch returns a list of dict rows
rep["status"]    # clean | quarantined | rejected | duplicate   (from data-intake)
                 # fetch_failed | circuit_open | rate_limited    (from the polite layer)
rep["attempts"], rep.get("batch"), rep.get("intake")
python harvest.py --selftest
```

- Only exceptions listed in `retry_on` are retried. Any other exception propagates on the first call, because a bug is not a transient failure.
- Pass `Cassette(path, mode="record")` to save real calls, then `mode="replay"` in tests. In replay the real fetch is never called. Recorded errors return as `ReplayedError`, which is retried like a listed exception.
- `max_wait` limits how long one step may wait for a token. Past it the step returns `rate_limited`.

## Check the body inside fetch, before it becomes rows
`step()` validates rows, so a fetch that turns a web page into rows has already lost. Inside `fetch`, call
data-intake's `sniff_body(body, expect)` on the raw bytes and raise a non-retried error when it names a problem
(an HTML maintenance page is not a transient for this run; the next scheduled run tries again). A downloader that
writes raw files (tv-harvest) does the same before every write, and moves any junk already on disk with
`quarantine_files(..., apply=True)` to `_rejected_html_<date>` - never deletes it.
Also test the "valid but empty" bodies: FRED's JSON `error_message` and Alpha Vantage's HTTP 200 premium and
per-second refusals (api-probe `refusal_kind`). Record each as a cassette entry or fixture.

## Uses and limits

Use it as the core of any new feed poller (see feed-poller-add and api-probe for choosing the endpoint and its limits). Limits:
- One step makes one fetch. Pagination, scheduling and following server refresh hints belong to the caller.
- The limiter and breaker live in memory, so a restarted process starts with a full bucket and a closed breaker.
- Read the feed's terms first (terms-reader). Being polite to a feed does not give you permission to use it.
- For a whole new tv-harvest source (module, fixtures, sources.toml, tests.json, schedule, D row) follow
  harvest-source-add; this skill is the polite fetch core inside it.

## Scars
- 2026-10-21 L7049, L7491: FRED's maintenance page was saved as 172 data files; nothing between fetch and write
  looked at the bytes. Moved to `_rejected_html_2026-10-21`, not deleted.
- 2026-10-22 L10855, L11103: iShares "csv" is SpreadsheetML with bare `&`; bond funds lead with "Name", not
  "Ticker". Both looked like parser bugs and were the file (data-intake Format scars).
