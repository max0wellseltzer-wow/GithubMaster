"""FakeClock + ScriptedSocket: test the waiting adapter of a live client without a network or real time.

The live-only-edge pattern keeps parsing pure and puts every wait in a thin adapter. This module gives that
adapter a fake clock and a scripted socket (messages at given times, then silence, then optionally a close)
whose recv(timeout) records each timeout it was handed and advances the clock - by the gap to the next
message, or by the whole timeout when silence wins. `check_waits(...)` then asserts the checklist: every
wait had a deadline, no wait exceeded the time left, the run ended by the deadline, and zero time left
meant no wait at all. A loop that only checks its deadline after a message arrives is caught (it waits
with timeout=None or overruns the deadline on a silent script).

Usage:
    from fake_clock import FakeClock, ScriptedSocket, Closed, check_waits
    clock = FakeClock()
    sock = ScriptedSocket(clock, [(0.5, "login ok"), (1.0, "bar 1")], close_at=None)
    result = my_adapter(sock.recv, clock.now, seconds=20)   # adapter calls recv(timeout=...) and now()
    problems = check_waits(sock.waits, clock, start=0.0, seconds=20)   # [] when bounded and on time
    python fake_clock.py --selftest
"""
import sys


class Closed(Exception):
    """Raised by ScriptedSocket.recv when the scripted close arrives."""


class FakeClock:
    def __init__(self, start=0.0):
        self.t = float(start)

    def now(self):
        return self.t

    def sleep(self, seconds):
        if seconds < 0:
            raise ValueError("negative sleep %r" % seconds)
        self.t += seconds


class ScriptedSocket:
    """script: list of (at_time, message). close_at: time a close frame arrives (None = silence forever).

    recv(timeout) returns the next message if it arrives within `timeout`, raises TimeoutError otherwise,
    raises Closed at close_at. Each call's (now, timeout) is appended to self.waits. A recv with
    timeout=None on a silent script would block forever; it is recorded and raises RuntimeError instead.
    """

    def __init__(self, clock, script, close_at=None):
        self.clock = clock
        self.script = sorted(script, key=lambda m: m[0])
        self.close_at = close_at
        self.waits = []

    def recv(self, timeout=None):
        now = self.clock.now()
        self.waits.append((now, timeout))
        nxt = self.script[0][0] if self.script else None
        events = [t for t in (nxt, self.close_at) if t is not None]
        first = max(min(events), now) if events else None
        if first is None or (timeout is not None and first - now > timeout):
            if timeout is None:
                raise RuntimeError("recv(timeout=None) on silence: a real run would hang forever")
            self.clock.sleep(timeout)
            raise TimeoutError("silence")
        self.clock.sleep(first - now)
        if self.script and self.script[0][0] <= first and (self.close_at is None or self.script[0][0] <= self.close_at):
            return self.script.pop(0)[1]
        raise Closed("close frame")


def check_waits(waits, clock, start, seconds, slack=1e-9):
    """Return problems with the recorded waits of a run that was asked to last `seconds` from `start`."""
    problems = []
    deadline = start + seconds
    for now, timeout in waits:
        left = deadline - now
        if timeout is None:
            problems.append("wait at t=%.3f had no timeout" % now)
        elif timeout > left + slack:
            problems.append("wait at t=%.3f got timeout %.3f but only %.3f was left" % (now, timeout, left))
        elif left <= slack and timeout > slack:
            problems.append("wait at t=%.3f with zero time left" % now)
    if clock.now() > deadline + slack:
        problems.append("run ended at t=%.3f, after its deadline %.3f" % (clock.now(), deadline))
    return problems


# ---- reference adapters used by the selftest (the right one, and the 2026-10-12 bug) ----

def good_adapter(recv, now, seconds):
    end = now() + seconds
    got = []
    while True:
        left = end - now()
        if left <= 0:
            return got, "deadline"
        try:
            got.append(recv(timeout=left))
        except TimeoutError:
            return got, "silence until deadline"
        except Closed:
            return got, "closed"


def buggy_adapter(recv, now, seconds):
    """Checks the deadline only after a message arrives - the bug that ran forever on a closed market."""
    end = now() + seconds
    got = []
    while True:
        try:
            got.append(recv(timeout=None))
        except Closed:
            return got, "closed"
        if now() >= end:
            return got, "deadline"


def _selftest():
    results = []

    def check(desc, ok):
        results.append(ok)
        print(("PASS " if ok else "FAIL ") + desc)

    clock = FakeClock()
    sock = ScriptedSocket(clock, [(0.5, "login"), (1.0, "bar")])
    got, why = good_adapter(sock.recv, clock.now, 20)
    check("good adapter: messages then silence ends on time",
          got == ["login", "bar"] and why == "silence until deadline" and abs(clock.now() - 20) < 1e-9)
    check("good adapter: every wait bounded by time left", check_waits(sock.waits, clock, 0.0, 20) == [])

    clock = FakeClock()
    sock = ScriptedSocket(clock, [(0.5, "login")], close_at=3.0)
    got, why = good_adapter(sock.recv, clock.now, 20)
    check("close frame ends the run early with its own reason", why == "closed" and clock.now() == 3.0)

    clock = FakeClock()
    sock = ScriptedSocket(clock, [(0.5, "login")])
    try:
        buggy_adapter(sock.recv, clock.now, 20)
        caught = False
    except RuntimeError:
        caught = True
    check("buggy adapter (deadline checked only after a message) is caught on a closed market",
          caught and any("no timeout" in p for p in check_waits(sock.waits, clock, 0.0, 20)))

    clock = FakeClock(100.0)
    sock = ScriptedSocket(clock, [])
    good_adapter(sock.recv, clock.now, 0)
    check("zero time left means no wait at all", sock.waits == [])

    clock = FakeClock()
    planted = [(0.0, 30.0)]
    clock.sleep(30.0)
    check("a wait longer than the time left is flagged", len(check_waits(planted, clock, 0.0, 20)) == 2)

    try:
        FakeClock().sleep(-1)
        check("negative sleep rejected", False)
    except ValueError:
        check("negative sleep rejected", True)
    return all(results)


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
