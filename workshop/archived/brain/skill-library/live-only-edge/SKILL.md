---
name: live-only-edge
description: Catch bugs that only appear against the real world (closed markets, silent sockets, slow servers, real symbol lists) - thin adapters with fake-clock tests plus one short real smoke run on a quiet market. Use when writing any network stream, poller, long-running client or timeout, and before calling such code done because its unit tests pass.
---

# live-only-edge

2026-10-12: the Alpaca stream had 10 passing tests and still ran forever on its first real run. `--seconds 20` was only
checked when a message arrived, and a closed market sends none after the login. The suite could not see it: it drives
coroutines without a real event loop (sockets are forbidden in tests), so real timeouts cannot exist there.

## The pattern
1. **Pure core, thin live adapter.** Parsing, counting, storing and deciding stay in plain functions tested offline.
   Everything that waits on the world (socket reads, sleeps, timeouts, retries, reconnects) lives in a small adapter.
2. **Test the adapter with a fake clock and a scripted socket**: messages, then silence, then close. Assert the waits
   are bounded by the time left (record the `timeout=` each call got), that silence ends the run on time, that a close
   message ends it, that zero time left means no wait at all.
3. **One real smoke run on a quiet world** before calling it done: a stream on a closed market, a poller at night, a
   bulk call with a long real symbol list. Time it from outside (`Get-Date` before and after) and compare with what you
   asked for. Record it in the ledger or a receipt.
4. **Probe the real limits** the first time (see `measure-first`, `harvest-ceilings`): Alpaca rejects a whole request
   for one invalid symbol (`BRK-B` must be `BRK.B`); its IEX feed carries 3-6% of volume; 2,000 symbols fit one request.

## Checklist for any live client
- Every wait has a deadline, and the deadline is checked while waiting, not after something arrives.
- Silence, a close message, an error message and a refused key each end the run with a different, plain message.
- A key never appears in a message or exception (headers only).
- The run says what it got: "nothing received" is a valid, explicit result.

## The tool (ships with this skill)
```python
from fake_clock import FakeClock, ScriptedSocket, Closed, check_waits
clock = FakeClock()
sock = ScriptedSocket(clock, [(0.5, "login ok")], close_at=None)   # a message, then silence forever
result = my_adapter(sock.recv, clock.now, seconds=20)              # recv(timeout=...) raises TimeoutError / Closed
assert check_waits(sock.waits, clock, start=0.0, seconds=20) == []
```
`python fake_clock.py --selftest`. The scripted socket records the timeout every wait was given and advances the fake
clock; `check_waits` fails a wait with no timeout, a timeout longer than the time left, a wait at zero time left, and a run
that ended after its deadline. The selftest includes the 2026-10-12 bug (deadline checked only after a message) and catches it.
