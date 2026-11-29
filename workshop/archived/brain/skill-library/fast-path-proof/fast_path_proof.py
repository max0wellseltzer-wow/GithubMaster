"""A harness that proves a fast path (cache, pre-filter, skip-if-unchanged) gives the slow path's answer in every cache state.

The fast-path-proof skill: name the cache's states (complete and current; incomplete; behind; damaged), make the
fast path prove its own validity before answering and fall back to the slow path when it cannot, test equality on
the damaged cases and not just the clean one, make every test say which path ran, and plant the bug (remove the
validity check) to show the guard is load-bearing. `prove(slow, fast, cases)` runs each named case and FAILS if
any answer differs, if the fast function does not report which path it took, if a required state has no case, or
if the clean complete case never takes the fast path (a shortcut that never fires is dead weight). `guard_is_load_bearing`
runs the same proof on a mutant with the validity check removed and passes only if the proof FAILS on it.
`file_signature_cases` builds the classic stat-shortcut traps (same size, different content; same time, different
size) for a skip-if-unchanged check.

Usage:
    from fast_path_proof import Case, prove, guard_is_load_bearing
    cases = [Case("clean", "complete", inputs), Case("holes", "incomplete", inputs2), ...]
    report = prove(slow_fn, fast_fn, cases)    # fast_fn(inputs) -> (answer, "fast" | "slow")
    report["ok"], report["lines"]
    guard_is_load_bearing(slow_fn, fast_without_guard, cases)   # True = the planted bug is caught
    python fast_path_proof.py --selftest
"""
import os
import sys
import tempfile

REQUIRED_STATES = ("complete", "incomplete", "behind", "damaged")


class Case:
    def __init__(self, name, state, inputs):
        if state not in REQUIRED_STATES:
            raise ValueError("state must be one of %s" % (REQUIRED_STATES,))
        self.name, self.state, self.inputs = name, state, inputs


def prove(slow, fast, cases, required_states=REQUIRED_STATES):
    lines, ok = [], True
    seen_states, clean_fast = set(), False
    for c in cases:
        seen_states.add(c.state)
        want = slow(c.inputs)
        try:
            got = fast(c.inputs)
        except Exception as e:  # a crash is a failure, never a pass
            lines.append("FAIL %s [%s]: fast path raised %r" % (c.name, c.state, e))
            ok = False
            continue
        if not (isinstance(got, tuple) and len(got) == 2 and got[1] in ("fast", "slow")):
            lines.append("FAIL %s [%s]: fast() must return (answer, 'fast'|'slow')" % (c.name, c.state))
            ok = False
            continue
        ans, path = got
        if ans != want:
            lines.append("FAIL %s [%s] via %s: fast=%r slow=%r" % (c.name, c.state, path, ans, want))
            ok = False
        else:
            lines.append("PASS %s [%s] via %s" % (c.name, c.state, path))
        if c.state == "complete" and path == "fast":
            clean_fast = True
    for s in required_states:
        if s not in seen_states:
            lines.append("FAIL no case for cache state %r" % s)
            ok = False
    if "complete" in seen_states and not clean_fast:
        lines.append("FAIL the complete/current case never took the fast path (dead shortcut)")
        ok = False
    return {"ok": ok, "lines": lines}


def guard_is_load_bearing(slow, fast_without_guard, cases):
    """True when the proof FAILS on the mutant: the validity check is not decoration."""
    return not prove(slow, fast_without_guard, cases)["ok"]


def file_signature_cases(directory):
    """Write pairs of files that defeat a (size, mtime) skip check. Returns [(name, path_a, path_b, same_content)]."""
    def w(name, data, mtime):
        p = os.path.join(directory, name)
        with open(p, "wb") as f:
            f.write(data)
        os.utime(p, (mtime, mtime))
        return p
    t = 1_700_000_000
    return [
        ("same size+time, last byte differs", w("a1", b"abcdef", t), w("a2", b"abcdeX", t), False),
        ("same time, different size", w("b1", b"abc", t), w("b2", b"abcd", t), False),
        ("same content, different time", w("c1", b"abc", t), w("c2", b"abc", t + 60), True),
    ]


def _selftest():
    ok = True

    def check(cond, desc):
        nonlocal ok
        print(("PASS " if cond else "FAIL ") + desc)
        ok = ok and bool(cond)

    # Domain: count hits >= threshold over a source table; the cache stores per-row values plus a __has marker date.
    def slow(inp):
        src, _cache = inp
        return sorted(k for k, v in src["rows"].items() if v >= 10)

    def fast(inp):
        src, cache = inp
        if cache.get("__has") != src["date"] or set(cache.get("rows", {})) != set(src["rows"]) \
                or any(v is None for v in cache["rows"].values()):
            return slow(inp), "slow"
        return sorted(k for k, v in cache["rows"].items() if v >= 10), "fast"

    def fast_no_guard(inp):
        _src, cache = inp
        return sorted(k for k, v in cache.get("rows", {}).items() if v is not None and v >= 10), "fast"

    src = {"date": "2026-10-11", "rows": {"A": 12, "B": 5, "C": 30, "D": 11}}
    cases = [
        Case("clean", "complete", (src, {"__has": "2026-10-11", "rows": dict(src["rows"])})),
        Case("holes", "incomplete", (src, {"__has": "2026-10-11", "rows": {"A": 12, "B": 5, "C": None, "D": 11}})),
        Case("missing rows", "incomplete", (src, {"__has": "2026-10-11", "rows": {"A": 12}})),
        Case("a day behind", "behind", (src, {"__has": "2026-10-10", "rows": {"A": 9, "B": 5, "C": 30, "D": 2}})),
        Case("no marker column", "damaged", (src, {"rows": {"A": 1, "B": 1, "C": 1, "D": 1}})),
    ]
    r = prove(slow, fast, cases)
    check(r["ok"], "guarded fast path equals slow path in all four cache states")
    check(any("via fast" in l and "[complete]" in l for l in r["lines"]) and any("via slow" in l and "[behind]" in l for l in r["lines"]),
          "every case reports which path ran (fast when clean, slow when behind)")
    check(guard_is_load_bearing(slow, fast_no_guard, cases), "planted bug (validity check removed) is CAUGHT")
    check(not prove(slow, fast, cases[:1])["ok"], "a best-case-only proof (clean case alone) is refused")
    dead = lambda inp: (slow(inp), "slow")
    check(not prove(slow, dead, cases)["ok"], "a shortcut that never takes the fast path is flagged as dead")
    check(not prove(slow, lambda inp: slow(inp), cases)["ok"], "a fast fn that does not name its path is refused")

    with tempfile.TemporaryDirectory() as d:
        sig = lambda p: (os.path.getsize(p), int(os.path.getmtime(p)))
        traps = file_signature_cases(d)
        fooled = [n for n, a, b, same in traps if (sig(a) == sig(b)) != same]
        check(fooled == ["same size+time, last byte differs", "same content, different time"],
              "stat-signature traps expose the two cases a size+mtime skip check gets wrong")
    return ok


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
