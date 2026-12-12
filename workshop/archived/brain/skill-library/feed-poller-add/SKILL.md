---
name: feed-poller-add
description: The recipe for adding a new free data feed to screener/feeds/pollers.py (a poller that follows the server's own refresh hints). Use when Max or a doc names a new public feed to watch (halts, rates, FX, filings, prediction markets).
---

# feed-poller-add

Treasury and Frankfurter each took one short pass because this recipe existed.

1. **Terms first.** Read the provider's terms/usage page. If it cannot be read (403, login), mark the source `default=False`
   with note "terms NOT READ" and say so. Never add a source whose terms bar scripted access (Kraken, D74).
2. **Capture a real response** with `curl -sL` into `tv-screener/tests/fixtures/feeds/<name>.<ext>`. Check the redirect and the
   headers (`-D -`): Cache-Control/Expires/ETag decide the polling pace. Never invent a fixture.
3. **Parser:** `parse_<name>(body: bytes, now: float) -> list[Event]`. Event = (source, key, ts, kind, payload). `key` makes the
   event unique (the store dedupes on it); `ts` is the PUBLISHER's time in UTC (convert US Eastern with zoneinfo).
4. **Register** a `Source(name, url, parser, min_interval, note=...)` in `SOURCES`. The interval is a floor: the server's own
   max-age wins when it is larger.
5. **Test** in `tests/test_feeds_pollers.py` against the fixture: counts, a key, a timestamp worked out by hand.
6. **Live check:** `python -m screener.feeds run --only <name> --seconds 5` then `python -m screener.feeds recent`.
7. Register the test id in `tests.json`; land with the `land-a-change` skill.
8. Watch for deprecation headers (Frankfurter v1 sends `deprecation:` and a successor link) and write them in the note.

## The tool (ships with this skill)
```python
from poll_pace import next_delay, conditional_headers, deprecation_note
wait_s, why = next_delay(resp_headers, min_interval=300, status=resp_status)
next_req_headers = conditional_headers(resp_headers)   # If-None-Match / If-Modified-Since
note = deprecation_note(resp_headers)                  # "" when not deprecated
```
`python poll_pace.py --selftest`

Applies steps 2, 4 and 8 to the headers you captured: the interval is a floor that Cache-Control max-age (less Age),
Expires or a 429/503 Retry-After can only lengthen; no-store keeps the floor; garbage hints fall back to the floor.
`screener/feeds/pollers.py` remains where the Source is registered.
