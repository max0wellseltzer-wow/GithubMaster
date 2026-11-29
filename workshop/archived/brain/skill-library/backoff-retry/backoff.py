"""Retry a callable with exponential backoff + jitter, a time/attempt budget, and a circuit breaker.

Transient failures (timeouts, 429s, flaky feeds) should be retried, but naive retry loops hammer a
struggling service in lockstep and retry bugs that will never succeed. This tool retries ONLY on the
exception types you list (anything else propagates at once, untouched), waits with full jitter
(sleep = uniform(0, min(cap, base*2**k))) or decorrelated jitter (sleep = min(cap, uniform(base,
3*prev))), stops at max_attempts or when the next sleep would exceed max_time, and can sit behind a
circuit breaker: CLOSED -> OPEN after `threshold` consecutive listed failures; OPEN rejects calls
immediately (CircuitOpenError) until `cooldown` seconds pass; then HALF_OPEN lets exactly one trial
through - success closes, failure reopens for another cooldown. Clock, sleep and RNG are injectable
so tests run instantly against a fake clock.

Usage:
    from backoff import retry, CircuitBreaker
    retry(fetch, retry_on=(TimeoutError,), max_attempts=5, max_time=30, jitter="full")
    br = CircuitBreaker(threshold=5, cooldown=60); retry(fetch, retry_on=(OSError,), breaker=br)
    python backoff.py --selftest
"""
import random
import sys
import time

CLOSED, OPEN, HALF_OPEN = "CLOSED", "OPEN", "HALF_OPEN"


class CircuitOpenError(Exception):
    """Raised without calling the function while the breaker is OPEN (or HALF_OPEN with a trial in flight)."""


class CircuitBreaker:
    def __init__(self, threshold=5, cooldown=30.0, clock=time.monotonic):
        if threshold < 1 or cooldown < 0:
            raise ValueError("threshold >= 1 and cooldown >= 0 required")
        self.threshold, self.cooldown, self.clock = threshold, cooldown, clock
        self._state, self.failures, self.opened_at, self._trial = CLOSED, 0, None, False

    @property
    def state(self):
        if self._state == OPEN and self.clock() - self.opened_at >= self.cooldown:
            self._state, self._trial = HALF_OPEN, False
        return self._state

    def before(self):
        s = self.state
        if s == OPEN:
            raise CircuitOpenError("circuit open")
        if s == HALF_OPEN:
            if self._trial:
                raise CircuitOpenError("half-open trial already in flight")
            self._trial = True

    def on_success(self):
        self._state, self.failures, self._trial = CLOSED, 0, False

    def on_failure(self):
        if self._state == HALF_OPEN:
            self._open()
            return
        self.failures += 1
        if self.failures >= self.threshold:
            self._open()

    def on_ignored(self):
        """A non-listed exception: not a health signal; just release a half-open trial slot."""
        self._trial = False

    def _open(self):
        self._state, self.opened_at, self._trial = OPEN, self.clock(), False

    def call(self, fn, *args, retry_on=(Exception,), **kw):
        self.before()
        try:
            out = fn(*args, **kw)
        except retry_on:
            self.on_failure()
            raise
        except BaseException:
            self.on_ignored()
            raise
        self.on_success()
        return out


def delays(jitter="full", base=0.1, cap=10.0, rng=None):
    """Infinite generator of sleep durations for the chosen jitter strategy."""
    rng = rng or random.Random()
    k, prev = 0, base
    while True:
        if jitter == "full":
            d = rng.uniform(0, min(cap, base * (2 ** k)))
        elif jitter == "decorrelated":
            d = min(cap, rng.uniform(base, prev * 3))
            prev = d
        elif jitter == "none":
            d = min(cap, base * (2 ** k))
        else:
            raise ValueError("jitter must be full, decorrelated or none")
        k += 1
        yield d


def retry(fn, *args, retry_on, max_attempts=5, max_time=None, jitter="full", base=0.1, cap=10.0,
          breaker=None, clock=time.monotonic, sleep=time.sleep, rng=None, on_retry=None, **kw):
    """Call fn(*args, **kw); retry only on retry_on exceptions. Re-raises the last listed exception when
    attempts or the time budget run out. CircuitOpenError and non-listed exceptions are never retried."""
    if isinstance(retry_on, type):
        retry_on = (retry_on,)
    retry_on = tuple(retry_on)
    if not retry_on or not all(isinstance(e, type) and issubclass(e, BaseException) for e in retry_on):
        raise ValueError("retry_on must be a non-empty tuple of exception classes")
    if CircuitOpenError in retry_on:
        raise ValueError("CircuitOpenError cannot be retried (it would defeat the breaker)")
    if max_attempts < 1:
        raise ValueError("max_attempts must be >= 1")
    start = clock()
    gen = delays(jitter, base, cap, rng)
    attempt = 0
    while True:
        attempt += 1
        if breaker is not None:
            breaker.before()
        try:
            out = fn(*args, **kw)
        except retry_on as e:
            if breaker is not None:
                breaker.on_failure()
            if attempt >= max_attempts:
                raise
            d = next(gen)
            if max_time is not None and clock() - start + d > max_time:
                raise
            if on_retry:
                on_retry(attempt, e, d)
            sleep(d)
            continue
        except BaseException:
            if breaker is not None:
                breaker.on_ignored()
            raise
        if breaker is not None:
            breaker.on_success()
        return out


class FakeClock:
    def __init__(self):
        self.t = 0.0
        self.sleeps = []

    def __call__(self):
        return self.t

    def sleep(self, d):
        self.sleeps.append(d)
        self.t += d


def _selftest():
    results = []

    def check(desc, ok):
        results.append(bool(ok))
        print(("PASS " if ok else "FAIL ") + desc)

    def flaky(n_fail, exc=TimeoutError):
        state = {"calls": 0}

        def f():
            state["calls"] += 1
            if state["calls"] <= n_fail:
                raise exc("boom")
            return "ok"
        return f, state

    # 1 full-jitter envelope
    ok = True
    for seed in range(50):
        fc = FakeClock()
        f, st = flaky(7)
        retry(f, retry_on=(TimeoutError,), max_attempts=8, base=0.5, cap=4.0, clock=fc, sleep=fc.sleep,
              rng=random.Random(seed))
        ok &= len(fc.sleeps) == 7 and all(0 <= d <= min(4.0, 0.5 * 2 ** k) for k, d in enumerate(fc.sleeps))
    check("full jitter: 7 sleeps each within [0, min(cap, base*2^k)] over 50 seeds", ok)

    # 2 decorrelated envelope
    ok = True
    for seed in range(50):
        fc = FakeClock()
        f, st = flaky(9)
        retry(f, retry_on=(TimeoutError,), max_attempts=10, jitter="decorrelated", base=0.2, cap=3.0,
              clock=fc, sleep=fc.sleep, rng=random.Random(seed))
        prev = 0.2
        for d in fc.sleeps:
            ok &= 0.2 <= d <= min(3.0, 3 * prev) + 1e-12
            prev = d
    check("decorrelated jitter: each sleep in [base, min(cap, 3*prev)] over 50 seeds", ok)

    # 3 non-listed exception propagates immediately
    fc = FakeClock()
    f, st = flaky(3, exc=KeyError)
    try:
        retry(f, retry_on=(TimeoutError,), clock=fc, sleep=fc.sleep)
        raised = False
    except KeyError:
        raised = True
    check("non-listed KeyError propagates after 1 call, 0 sleeps", raised and st["calls"] == 1 and fc.sleeps == [])

    # 4 max_attempts exhausted re-raises last
    fc = FakeClock()
    f, st = flaky(100)
    try:
        retry(f, retry_on=TimeoutError, max_attempts=4, clock=fc, sleep=fc.sleep, rng=random.Random(1))
        raised = False
    except TimeoutError:
        raised = True
    check("max_attempts=4: exactly 4 calls, 3 sleeps, then the TimeoutError is re-raised",
          raised and st["calls"] == 4 and len(fc.sleeps) == 3)

    # 5 time budget
    fc = FakeClock()
    f, st = flaky(100)
    try:
        retry(f, retry_on=TimeoutError, max_attempts=1000, max_time=5.0, jitter="none", base=1.0, cap=100,
              clock=fc, sleep=fc.sleep)
    except TimeoutError:
        pass
    check("max_time=5 with sleeps 1,2,4..: stops at total %.0fs (never exceeds budget), %d calls"
          % (fc.t, st["calls"]), fc.t <= 5.0 and fc.sleeps == [1.0, 2.0] and st["calls"] == 3)

    # 6 success after failures returns value
    fc = FakeClock()
    f, st = flaky(2)
    check("succeeds on 3rd call and returns its value",
          retry(f, retry_on=(TimeoutError,), clock=fc, sleep=fc.sleep, rng=random.Random(0)) == "ok"
          and st["calls"] == 3)

    # 7 breaker transitions exactly
    fc = FakeClock()
    br = CircuitBreaker(threshold=3, cooldown=10, clock=fc)
    trace = [br.state]

    def bad():
        raise OSError("down")

    def good():
        return 1
    for _ in range(2):
        try:
            br.call(bad, retry_on=(OSError,))
        except OSError:
            pass
    trace.append(br.state)                  # still CLOSED after 2
    try:
        br.call(bad, retry_on=(OSError,))
    except OSError:
        pass
    trace.append(br.state)                  # OPEN after 3
    calls = {"n": 0}

    def counted():
        calls["n"] += 1
        return 1
    try:
        br.call(counted); rejected = False
    except CircuitOpenError:
        rejected = True
    fc.t = 9.99
    trace.append(br.state)                  # OPEN just before cooldown
    fc.t = 10.0
    trace.append(br.state)                  # HALF_OPEN at cooldown
    br.before()                             # trial in flight
    try:
        br.before(); second_rejected = False
    except CircuitOpenError:
        second_rejected = True
    br.on_failure()
    trace.append(br.state)                  # reopened
    fc.t = 20.0
    trace.append(br.state)                  # HALF_OPEN again
    br.call(good)
    trace.append(br.state)                  # CLOSED
    want = [CLOSED, CLOSED, OPEN, OPEN, HALF_OPEN, OPEN, HALF_OPEN, CLOSED]
    check("breaker: CLOSED-(3 fails)->OPEN-(cooldown)->HALF_OPEN-(fail)->OPEN->HALF_OPEN-(ok)->CLOSED",
          trace == want and rejected and calls["n"] == 0 and second_rejected)

    # 8 success resets consecutive count
    fc = FakeClock()
    br = CircuitBreaker(threshold=3, cooldown=10, clock=fc)
    for fn in (bad, bad, good, bad, bad):
        try:
            br.call(fn, retry_on=(OSError,))
        except OSError:
            pass
    check("breaker counts CONSECUTIVE failures (fail,fail,ok,fail,fail stays CLOSED)", br.state == CLOSED)

    # 9 retry + breaker: open breaker stops retry loop immediately
    fc = FakeClock()
    br = CircuitBreaker(threshold=2, cooldown=60, clock=fc)
    f, st = flaky(100, exc=OSError)
    try:
        retry(f, retry_on=(OSError,), max_attempts=10, breaker=br, clock=fc, sleep=fc.sleep, rng=random.Random(2))
        out = None
    except CircuitOpenError:
        out = "open"
    check("retry behind breaker(threshold=2): 2 calls then CircuitOpenError, not 10 calls",
          out == "open" and st["calls"] == 2 and br.state == OPEN)

    # 10 bad configs rejected
    caught = 0
    for kwargs in ({"retry_on": ()}, {"retry_on": (CircuitOpenError,)}, {"retry_on": ("x",)},
                   {"retry_on": (OSError,), "max_attempts": 0}, {"retry_on": (OSError,), "jitter": "bogus"}):
        try:
            retry(good, clock=FakeClock(), sleep=lambda d: None, **kwargs)
            if kwargs.get("jitter") == "bogus":
                # jitter only consulted on a failure; force one
                retry(flaky(1, OSError)[0], clock=FakeClock(), sleep=lambda d: None, **kwargs)
        except ValueError:
            caught += 1
    check("bad configs rejected (empty retry_on, retrying CircuitOpenError, non-class, 0 attempts, bad jitter)",
          caught == 5)

    print("%d/%d checks passed" % (sum(results), len(results)))
    return all(results)


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
