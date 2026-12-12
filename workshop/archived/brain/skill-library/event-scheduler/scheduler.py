"""scheduler.py - heapq priority/time event scheduler with a simulated clock (pure stdlib).

Discrete-event simulation core: events fire in (time, priority, insertion order) order -
lower priority number first, FIFO among exact ties. Cancel is O(1) (lazy deletion).
Recurring events fire every `every` time units up to `count` times; each next occurrence
is queued when the previous one fires, so for FIFO ties it counts as inserted then. run_until(t)
advances the simulated clock and fires everything due at or before t, including events
scheduled by handlers while running.

    s = Scheduler(start=0.0)
    eid = s.schedule(5.0, fn=handler, payload={"x": 1}, priority=0)
    s.schedule(1.0, payload="tick", every=2.0, count=10)
    s.cancel(eid); s.peek(); s.next_due()
    fired = s.run_until(100.0)     # [(time, payload), ...]; handler(sched, payload) called

    python scheduler.py --selftest
"""
import heapq
import itertools
import random
import sys


class _Event:
    __slots__ = ("id", "fn", "payload", "priority", "every", "remaining", "cancelled")

    def __init__(self, eid, fn, payload, priority, every, remaining):
        self.id = eid
        self.fn = fn
        self.payload = payload
        self.priority = priority
        self.every = every
        self.remaining = remaining  # firings left incl. the pending one; None = unbounded
        self.cancelled = False


class Scheduler:
    def __init__(self, start=0.0):
        self.now = start
        self._heap = []                  # (time, priority, seq, event)
        self._seq = itertools.count()
        self._ids = itertools.count(1)
        self._live = {}                  # id -> event (pending, not cancelled)
        self.fired_count = 0

    # -- scheduling
    def schedule(self, at, fn=None, payload=None, priority=0, every=None, count=None):
        """Schedule at absolute time `at` (>= now). Returns an event id."""
        if at != at or at < self.now:
            raise ValueError(f"cannot schedule at {at!r}: in the past (now={self.now})")
        if every is not None and not every > 0:
            raise ValueError(f"every must be > 0, got {every!r}")
        if count is not None:
            if every is None and count != 1:
                raise ValueError("count > 1 needs every=")
            if count < 1:
                raise ValueError(f"count must be >= 1, got {count!r}")
        remaining = count if every is not None else 1
        ev = _Event(next(self._ids), fn, payload, priority, every, remaining)
        self._push(at, ev)
        self._live[ev.id] = ev
        return ev.id

    def schedule_in(self, delay, **kw):
        return self.schedule(self.now + delay, **kw)

    def _push(self, at, ev):
        heapq.heappush(self._heap, (at, ev.priority, next(self._seq), ev))

    def cancel(self, eid):
        """Cancel a pending (or recurring) event. True if it was live."""
        ev = self._live.pop(eid, None)
        if ev is None:
            return False
        ev.cancelled = True
        return True

    # -- inspection
    def _clean_top(self):
        h = self._heap
        while h and h[0][3].cancelled:
            heapq.heappop(h)

    def peek(self):
        """(time, priority, payload) of the next live event, or None."""
        self._clean_top()
        if not self._heap:
            return None
        t, p, _, ev = self._heap[0]
        return (t, p, ev.payload)

    def next_due(self):
        nxt = self.peek()
        return None if nxt is None else nxt[0]

    def __len__(self):
        return len(self._live)

    # -- running
    def step(self):
        """Fire the single next live event (advancing now). Returns (time, payload) or None."""
        self._clean_top()
        if not self._heap:
            return None
        t, _, _, ev = heapq.heappop(self._heap)
        self.now = t
        if ev.every is not None and (ev.remaining is None or ev.remaining > 1):
            if ev.remaining is not None:
                ev.remaining -= 1
            self._push(t + ev.every, ev)      # reschedule before firing; handler may cancel
        else:
            self._live.pop(ev.id, None)
        self.fired_count += 1
        if ev.fn is not None:
            ev.fn(self, ev.payload)
        return (t, ev.payload)

    def run_until(self, t):
        """Fire every live event with time <= t (incl. ones scheduled while running); now = t."""
        if t < self.now:
            raise ValueError(f"run_until({t}) is before now={self.now}")
        fired = []
        while True:
            self._clean_top()
            if not self._heap or self._heap[0][0] > t:
                break
            fired.append(self.step())
        self.now = t
        return fired

    def run_all(self, max_events=1_000_000):
        """Drain the queue (guarded against unbounded recurring events)."""
        fired = []
        while len(fired) < max_events:
            r = self.step()
            if r is None:
                return fired
            fired.append(r)
        raise RuntimeError(f"run_all exceeded max_events={max_events} (unbounded recurring event?)")


# ---------------------------------------------------------------- selftest

def _selftest():
    ok_all = True

    def report(name, ok, detail):
        nonlocal ok_all
        ok_all &= bool(ok)
        print(f"{'PASS' if ok else 'FAIL'} {name}: {detail}")

    rng = random.Random(20261015)

    # 1. order matches stable sorted brute force on 2000 events with heavy ties
    s = Scheduler()
    evs = []
    for i in range(2000):
        t = float(rng.randint(0, 200))
        p = rng.randint(0, 2)
        s.schedule(t, payload=i, priority=p)
        evs.append((t, p, i))
    want = [i for (_, _, i) in sorted(evs, key=lambda e: (e[0], e[1]))]  # sorted() is stable
    got = [pl for (_, pl) in s.run_all()]
    ties = len(evs) - len({(t, p) for t, p, _ in evs})
    report("order_matches_stable_sort", got == want,
           f"2000 events, {ties} exact (time,priority) ties, order identical={got == want}")

    # 2. cancel removes exactly the cancelled ones
    s = Scheduler()
    ids = {}
    for i in range(2000):
        ids[i] = s.schedule(float(rng.randint(0, 200)), payload=i, priority=rng.randint(0, 2))
    cancelled = set(rng.sample(range(2000), 500))
    ret = [s.cancel(ids[i]) for i in cancelled]
    again = s.cancel(ids[next(iter(cancelled))])
    live_before = len(s)
    got = [pl for (_, pl) in s.run_all()]
    ok = (set(got) == set(range(2000)) - cancelled and len(got) == 1500 and all(ret)
          and again is False and live_before == 1500 and len(s) == 0)
    report("cancel_exact", ok, f"cancelled 500, fired {len(got)} (1500), none cancelled fired="
           f"{not (set(got) & cancelled)}, double-cancel returns {again}")

    # 3. recurring fires the right count at the right times
    s = Scheduler()
    s.schedule(1.0, payload="r", every=2.5, count=4)
    s.schedule(0.0, payload="u", every=10.0)                # unbounded
    fired = s.run_until(100.0)
    r_times = [t for t, p in fired if p == "r"]
    u_times = [t for t, p in fired if p == "u"]
    ok = r_times == [1.0, 3.5, 6.0, 8.5] and u_times == [10.0 * k for k in range(11)] and len(s) == 1
    report("recurring_count_and_times", ok,
           f"every=2.5 count=4 fired at {r_times}; unbounded every=10 fired {len(u_times)}x by t=100")

    # 4. run_until does not fire future events; clock lands on t; later run picks them up
    s = Scheduler()
    for t in (1.0, 5.0, 10.0, 10.5, 20.0):
        s.schedule(t, payload=t)
    a = [p for _, p in s.run_until(10.0)]
    now_a, nd = s.now, s.next_due()
    b = [p for _, p in s.run_until(30.0)]
    ok = a == [1.0, 5.0, 10.0] and now_a == 10.0 and nd == 10.5 and b == [10.5, 20.0]
    report("run_until_respects_future", ok,
           f"run_until(10) fired {a}, now={now_a}, next_due={nd}; then {b}")

    # 5. events scheduled during execution (same time and later) are handled in order
    s = Scheduler()
    log = []

    def spawner(sched, payload):
        log.append((sched.now, payload))
        depth = payload
        if depth < 3:
            sched.schedule(sched.now, fn=spawner, payload=depth + 1)        # same instant
            sched.schedule(sched.now + 1.0, fn=spawner, payload=depth + 10)  # later
    s.schedule(0.0, fn=spawner, payload=0)
    s.schedule(0.0, payload="peer")   # scheduled before the child -> fires before it (FIFO)
    fired = s.run_until(5.0)
    order = [p for _, p in fired]
    ok = order[:3] == [0, "peer", 1] and len(log) == 7 and s.next_due() is None
    report("schedule_during_execution", ok,
           f"fired {len(fired)} events, first three {order[:3]}, handler calls={len(log)} (7)")

    # 6. cancel from inside a handler, and cancel stops a recurring event mid-run
    s = Scheduler()
    victim = s.schedule(3.0, payload="victim")
    rec = s.schedule(0.0, payload="rec", every=1.0, count=100)
    s.schedule(2.0, fn=lambda sc, _: (sc.cancel(victim), sc.cancel(rec)), payload="killer")
    fired = [p for _, p in s.run_until(50.0)]
    # rec's t=2 occurrence is re-queued at t=1, after killer was queued -> killer wins the tie
    ok = "victim" not in fired and fired.count("rec") == 2 and len(s) == 0
    report("cancel_in_handler_and_recurring", ok,
           f"recurring fired {fired.count('rec')}x (t=0,1; killer wins t=2 FIFO tie) before cancel; "
           f"victim fired={'victim' in fired}")

    # 7. peek / next_due skip cancelled heads
    s = Scheduler()
    e1 = s.schedule(1.0, payload="a")
    e2 = s.schedule(2.0, payload="b", priority=5)
    s.schedule(2.0, payload="c", priority=7)
    s.cancel(e1)
    pk = s.peek()
    s.cancel(e2)
    pk2 = s.peek()
    ok = pk == (2.0, 5, "b") and pk2 == (2.0, 7, "c") and s.next_due() == 2.0
    report("peek_skips_cancelled", ok, f"after cancel a: peek={pk}; after cancel b: peek={pk2}")

    # 8. planted bad inputs rejected
    s = Scheduler(start=10.0)
    bad = [
        ("at in the past", lambda: s.schedule(9.999, payload="x")),
        ("NaN time", lambda: s.schedule(float("nan"))),
        ("every=0", lambda: s.schedule(11.0, every=0)),
        ("count=0", lambda: s.schedule(11.0, every=1.0, count=0)),
        ("count>1 without every", lambda: s.schedule(11.0, count=3)),
        ("run_until past", lambda: s.run_until(5.0)),
    ]
    caught = []
    for name, fn in bad:
        try:
            fn()
        except ValueError:
            caught.append(name)
    report("bad_inputs_rejected", len(caught) == len(bad) and len(s) == 0,
           f"{len(caught)}/{len(bad)} planted bad inputs raised ValueError, queue untouched={len(s) == 0}")

    return ok_all


def main(argv):
    if not argv or "--selftest" in argv:
        return 0 if _selftest() else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
