---
name: call-time-collaborators
description: Find and fix parameters whose default binds a function at import time (def fetch(get=http_get), clock=time.time) - monkeypatching the module then does nothing and the real network call runs. Use when writing any function that takes an injectable getter/clock/sleeper/client, before landing network code, and when a patched function "is not being called". Pairs with replay-recorder, backoff-retry (injectable clocks) and windows-port-audit.
---

# call-time-collaborators

Errata E52 (2026-10-12): `massive.fetch_day(get=http_get)` and `nightly.acquire(alive=pid_alive)` bound their
collaborators when the module loaded. Tests that patched `massive.http_get` still called the real network; only the
offline-test guard noticed. The scanner below then found the same shape in code written the same day (`fred.poll`).

## The shape to write
```python
def fetch(day: str, key: str, get: Getter | None = None) -> ...:
    get = get or http_get          # resolved when called, so a patched http_get is the one used
```
Tests may still pass `get=fake` explicitly; the point is that patching the module attribute also works, so no path
silently reaches the real thing.

## Scan
```
python ~/.claude/skills/call-time-collaborators/scripts/default_trap.py <file or folder> [--allow print,time.sleep]
```
Flags defaults that are a bare name or attribute chain (`http_get`, `net.get`, `time.time`, `urllib.request.urlopen`);
skips literals, None/True/False, ALL_CAPS constants, calls, lambdas, `item=item` loop captures and test files.

First real run (2026-10-13): tv-screener 28, tv-core 7, tv-harvest 16, tools 3. Most are low risk (`sleep=time.sleep`,
`say=print`) and can go on `--allow`. The ones that matter reach the network:
- `tv-screener/screener/feeds/fred.py poll(get=http_get)` - fixed in the scratch clone build4 (commit 40e2b75), with a
  test that is red on the old code.
- `tv-harvest/harvest/archives.py` - ten planners with `get=net.get` (s3_walk, binance_plan, kalshi_plan,
  polymarket_plan, ...). Not fixed: another session owns tv-harvest; reported to it.

## Rule for each hit
Network, filesystem-writing or clock collaborators: change to `None` + resolve in the body, and add the test
"a patched module attribute is the one used" (it must fail on the old code). Pure helpers: allow-list them.
Tests: `scripts/test_default_trap.py` (16 tests; 8 of 8 planted bugs caught). Stdlib-only check: `python scripts/default_trap.py --selftest`.
