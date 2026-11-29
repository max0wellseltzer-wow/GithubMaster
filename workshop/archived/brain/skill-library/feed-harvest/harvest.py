"""harvest - one polite, testable poller step (backs the feed-harvest skill).

Each step: wait for a token (token-bucket) -> call the injected fetch with retries on ONLY the listed exceptions
and behind a circuit breaker (backoff-retry) -> optionally through a record/replay cassette (replay-recorder) ->
land the batch with data-intake (contract check, content-addressed store, WAL record, duplicate-safe).
Fetch, clock, sleep, rng and the intake timestamp are injected, so a test never touches the network or real time.
Imports the sibling tools; copies none.

    from harvest import Harvester
    h = Harvester(fetch, contract, "feed/store", "feed/intake.wal", source="halts",
                  rate=0.5, burst=1, retry_on=(TimeoutError, ConnectionError), max_attempts=4)
    rep = h.step(since="2026-10-15")   # kwargs go to fetch(**kw); fetch must return a list of dict rows
    rep["status"]   # clean | quarantined | rejected | duplicate | fetch_failed | circuit_open | rate_limited
    python harvest.py --selftest

With a Cassette (replay-recorder) in "record" mode each real fetch is written down; in "replay" mode fetch is
never called and recorded errors come back as ReplayedError, which is then retried like a listed exception.
"""
from __future__ import annotations

import os
import random
import shutil
import sys
import tempfile
import time
from pathlib import Path

sys.dont_write_bytecode = True                      # importing a sibling must not leave __pycache__ in its folder
SK = Path(__file__).resolve().parents[1]
for _s in ("token-bucket", "backoff-retry", "replay-recorder", "data-intake"):
    sys.path.insert(0, str(SK / _s))

from token_bucket import TokenBucket                            # noqa: E402
from backoff import retry, CircuitBreaker, CircuitOpenError     # noqa: E402
from replay import Cassette, ReplayedError                      # noqa: E402
from intake import ingest                                       # noqa: E402


class Harvester:
    def __init__(self, fetch, contract, store_root, wal_path, source, *, rate=1.0, burst=1,
                 retry_on=(TimeoutError, ConnectionError), max_attempts=4, max_time=None, base=0.5, cap=30.0,
                 breaker_threshold=5, cooldown=60.0, max_wait=None, quarantine=False, cassette=None,
                 clock=time.monotonic, sleep=time.sleep, rng=None, now=None):
        self.retry_on = tuple(retry_on) if not isinstance(retry_on, type) else (retry_on,)
        self.fetch = fetch
        if cassette is not None:
            self.fetch = cassette.wrap(fetch, name="feed-harvest.fetch")
            if cassette.mode == "replay":
                self.retry_on += (ReplayedError,)
        self.contract, self.store_root, self.wal_path, self.source = contract, store_root, wal_path, source
        self.bucket = TokenBucket(rate, burst, clock=clock)
        self.breaker = CircuitBreaker(breaker_threshold, cooldown, clock=clock)
        self.max_attempts, self.max_time, self.base, self.cap = max_attempts, max_time, base, cap
        self.max_wait, self.quarantine = max_wait, quarantine
        self.clock, self.sleep, self.rng, self.now = clock, sleep, rng, now

    def step(self, **params) -> dict:
        if not self.bucket.acquire(1, sleep=self.sleep, timeout=self.max_wait):
            return {"status": "rate_limited", "attempts": 0}
        tries = []
        try:
            rows = retry(lambda: self.fetch(**params), retry_on=self.retry_on, max_attempts=self.max_attempts,
                         max_time=self.max_time, base=self.base, cap=self.cap, breaker=self.breaker,
                         clock=self.clock, sleep=self.sleep, rng=self.rng,
                         on_retry=lambda a, e, d: tries.append(a))
        except CircuitOpenError as e:
            return {"status": "circuit_open", "attempts": len(tries), "error": str(e)}
        except self.retry_on as e:
            return {"status": "fetch_failed", "attempts": len(tries) + 1, "error": f"{type(e).__name__}: {e}"}
        rep = ingest(rows, self.contract, self.store_root, self.wal_path, self.source,
                     quarantine=self.quarantine, now=self.now() if self.now else None)
        return {"status": rep["status"], "attempts": len(tries) + 1, "batch": rep["batch"], "intake": rep}


# -------------------------------------------------------------------- selftest
_CONTRACT = {"columns": {"t": {"type": "int", "min": 0}, "px": {"type": "float", "min": 0}}, "unique": ["t"]}


class _Clock:
    def __init__(self):
        self.t, self.slept = 0.0, 0.0

    def __call__(self):
        return self.t

    def sleep(self, d):
        self.t += d
        self.slept += d


def _selftest() -> bool:
    rng = random.Random("harvest/selftest")
    root = tempfile.mkdtemp(prefix="harvest-selftest-")
    ok = {}
    try:
        def rows(page):
            return [{"t": page * 10 + i, "px": round(100 + rng.random(), 4)} for i in range(5)]

        def make(fetch, sub, **kw):
            c = _Clock()
            d = os.path.join(root, sub)
            return Harvester(fetch, _CONTRACT, os.path.join(d, "store"), os.path.join(d, "w.wal"), "fake",
                             clock=c, sleep=c.sleep, rng=random.Random(1), now=lambda: "2026-10-15T00:00:00+00:00",
                             **kw), c

        pages = {p: rows(p) for p in range(3)}
        h, c = make(lambda page: pages[page], "rate", rate=1.0, burst=1)
        st = [h.step(page=p)["status"] for p in range(3)]
        ok["token bucket: 3 steps at 1/s burst 1 wait >= 2 s; all land clean"] = (
            st == ["clean"] * 3 and c.slept >= 2.0 - 1e-9)
        ok["same batch again: duplicate (data-intake wired)"] = h.step(page=0)["status"] == "duplicate"

        calls = []

        def flaky(page):
            calls.append(page)
            if len(calls) < 3:
                raise TimeoutError("slow feed")
            return pages[page]
        h, _ = make(flaky, "flaky")
        r = h.step(page=1)
        ok["two timeouts then success: retried, clean, 3 attempts"] = r["status"] == "clean" and r["attempts"] == 3

        calls.clear()

        def buggy(page):
            calls.append(page)
            raise KeyError("bug, not a transient")
        h, _ = make(buggy, "buggy")
        try:
            h.step(page=0)
            ok["planted non-listed exception propagates, fetched once"] = False
        except KeyError:
            ok["planted non-listed exception propagates, fetched once"] = len(calls) == 1

        calls.clear()

        def down(page):
            calls.append(page)
            raise ConnectionError("down")
        h, _ = make(down, "down", max_attempts=2, breaker_threshold=2, cooldown=1e6)
        a, b = h.step(page=0), h.step(page=0)
        ok["breaker: fetch_failed, then circuit_open without fetching"] = (
            a["status"] == "fetch_failed" and b["status"] == "circuit_open" and len(calls) == 2)

        bad = [dict(r) for r in pages[2]]
        bad[3]["px"] = -5.0
        h, _ = make(lambda page: bad, "bad")
        r = h.step(page=2)
        ok["planted negative price batch: rejected, nothing logged"] = (
            r["status"] == "rejected" and r["intake"]["record"] is None)

        cas_path = os.path.join(root, "cas.jsonl")
        with Cassette(cas_path, mode="record", clock_start=0, seed="s") as cas:
            h, _ = make(lambda page: pages[page], "rec", cassette=cas)
            rec = h.step(page=1)

        def offline(page):
            raise AssertionError("replay must not call the real fetch")
        with Cassette(cas_path, mode="replay") as cas:
            h, _ = make(offline, "rep", cassette=cas)
            rep = h.step(page=1)
            cas.assert_exhausted()
        ok["record then replay offline: same batch hash, fetch never called"] = (
            rep["status"] == "clean" and rep["batch"] == rec["batch"])
    finally:
        shutil.rmtree(root, ignore_errors=True)
    for name, passed in ok.items():
        print(("PASS " if passed else "FAIL ") + name)
    print(f"{sum(ok.values())}/{len(ok)} checks passed")
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
