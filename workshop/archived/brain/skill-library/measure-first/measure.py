"""Measure before optimising: time a callable N times, report ms per call (min / median), project to the real count.

`time_it(fn, n)` runs fn n times with time.perf_counter and returns min / median / max ms per call.
`project(ms_per_item, count)` multiplies by the real workload (stocks x indicators) and renders minutes, so
"25 ms a check" becomes "about 90 minutes of nothing". `report` writes the one line the skill asks for:
ms per item, projected total, the machine/load label, and a claim grade from the closed vocabulary
MEASURED / PROBED / MEMORY / IDEA (anything else is refused). `compare` gives the speedup of a shortcut
over the baseline from medians - it does not prove the answers are the same (that is fast-path-proof).

Usage:
    from measure import time_it, project, report, compare
    t = time_it(lambda: check_one(file), n=200)
    print(report("up-to-date check", t, count=7000 * 12, machine="3.9 GB, build running"))
    python measure.py --selftest
"""
import statistics
import sys
import time

GRADES = ("MEASURED", "PROBED", "MEMORY", "IDEA")


def time_it(fn, n=200, warmup=1):
    if n < 1:
        raise ValueError("n must be >= 1")
    for _ in range(warmup):
        fn()
    ms = []
    for _ in range(n):
        t0 = time.perf_counter()
        fn()
        ms.append((time.perf_counter() - t0) * 1000.0)
    return {"n": n, "min_ms": min(ms), "median_ms": statistics.median(ms), "max_ms": max(ms)}


def project(ms_per_item, count):
    if count < 0:
        raise ValueError("count must be >= 0")
    total_ms = ms_per_item * count
    return {"count": count, "total_s": total_ms / 1000.0, "total_min": total_ms / 60000.0}


def report(name, timing, count, machine, grade="MEASURED"):
    if grade not in GRADES:
        raise ValueError("grade must be one of %s, got %r" % (GRADES, grade))
    if not str(machine).strip():
        raise ValueError("name the machine and load")
    p = project(timing["median_ms"], count)
    return ("%s [%s]: %.3f ms/item median (min %.3f, n=%d) x %d = %.1f min on %s"
            % (name, grade, timing["median_ms"], timing["min_ms"], timing["n"], count, p["total_min"], machine))


def compare(base, fast):
    """Speedup of `fast` over `base` from median ms (>1 means faster)."""
    if fast["median_ms"] <= 0:
        return float("inf")
    return base["median_ms"] / fast["median_ms"]


def _selftest():
    results = []

    def check(desc, ok):
        results.append(ok)
        print(("PASS " if ok else "FAIL ") + desc)

    calls = []
    t = time_it(lambda: calls.append(1), n=7, warmup=2)
    check("callable runs warmup + n times", len(calls) == 9 and t["n"] == 7)
    check("min <= median <= max", t["min_ms"] <= t["median_ms"] <= t["max_ms"])

    check("25 ms x 216,000 checks projects to 90 minutes", abs(project(25.0, 216000)["total_min"] - 90.0) < 1e-9)

    slow = time_it(lambda: sum(range(20000)), n=5)
    fast = time_it(lambda: None, n=5)
    check("a slower callable measures slower (speedup > 1)", compare(slow, fast) > 1.0)

    line = report("check", {"n": 5, "min_ms": 0.8, "median_ms": 0.9, "max_ms": 1.1}, 1000, "3.9 GB idle")
    check("report line carries ms/item, total and machine",
          "0.900 ms/item" in line and "0.0 min" in line and "3.9 GB idle" in line and "[MEASURED]" in line)
    for desc, kwargs in (("unknown claim grade 'FASTER' is refused", {"grade": "FASTER"}),
                         ("report without machine/load is refused", {"machine": " "})):
        args = dict({"machine": "m", "grade": "MEASURED"}, **kwargs)
        try:
            report("x", t, 1, args["machine"], args["grade"])
            check(desc, False)
        except ValueError:
            check(desc, True)
    try:
        time_it(lambda: None, n=0)
        check("n=0 is refused", False)
    except ValueError:
        check("n=0 is refused", True)
    return all(results)


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
