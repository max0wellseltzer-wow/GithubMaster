"""Bar ledger for a hybrid protocol: validates Levels 1-2 and applies Level 3 (bars expire).

A hybrid protocol may carry at most three bars on the work (Level 1); every bar must name the check that
would turn it red (Level 2); after each use, a bar that caught nothing is DROPPED and a bar that caught
something is KEPT with the catch written beside it (Level 3). This module holds that ledger as plain dicts
so the "restrict the restrictions" rule is applied mechanically instead of from memory. It also checks the
Level 0 anchor on a list of claims: every claim must carry a receipt or be marked UNFINISHED.

Usage:
    from bar_ledger import validate_bars, apply_use, check_claims
    bars = [{"name": "no bare optimizer", "check": "report shows selection cost", "catches": []}]
    problems = validate_bars(bars)                 # [] when Level 1-2 hold
    bars, report = apply_use(bars, {"no bare optimizer": "caught a top-1 pick with no null"})
    check_claims([{"text": "tests green", "receipt": "pytest run 14:02"}])
    python bar_ledger.py --selftest
"""
import sys

MAX_BARS = 3


def validate_bars(bars):
    """Return a list of problem strings; empty means Level 1 (<=3 bars) and Level 2 (each can fail) hold."""
    problems = []
    if len(bars) > MAX_BARS:
        problems.append("Level 1: %d bars, at most %d allowed" % (len(bars), MAX_BARS))
    seen = set()
    for i, bar in enumerate(bars):
        name = str(bar.get("name", "")).strip()
        if not name:
            problems.append("bar #%d has no name" % (i + 1))
        elif name in seen:
            problems.append("bar %r appears twice" % name)
        seen.add(name)
        if not str(bar.get("check", "")).strip():
            problems.append("Level 2: bar %r has no check that would turn it red" % (name or i + 1))
    return problems


def apply_use(bars, catches):
    """Apply Level 3 after one use. `catches` maps bar name -> catch text (missing/empty = caught nothing).

    Returns (kept_bars, report) where report is a list of 'KEEP name: catch' / 'DROP name: caught nothing'.
    Bars are not mutated in place.
    """
    unknown = set(catches) - {b.get("name") for b in bars}
    if unknown:
        raise ValueError("catches name unknown bars: %s" % sorted(unknown))
    kept, report = [], []
    for bar in bars:
        catch = str(catches.get(bar["name"], "") or "").strip()
        if catch:
            new = dict(bar)
            new["catches"] = list(bar.get("catches", [])) + [catch]
            kept.append(new)
            report.append("KEEP %s: %s" % (bar["name"], catch))
        else:
            report.append("DROP %s: caught nothing on this use" % bar["name"])
    return kept, report


def check_claims(claims):
    """Level 0: return claims that have neither a receipt nor an UNFINISHED status."""
    bad = []
    for c in claims:
        has_receipt = bool(str(c.get("receipt", "")).strip())
        unfinished = str(c.get("status", "")).upper() == "UNFINISHED"
        if not (has_receipt or unfinished):
            bad.append(c.get("text", "<no text>"))
    return bad


def _selftest():
    results = []

    def check(desc, ok):
        results.append(ok)
        print(("PASS " if ok else "FAIL ") + desc)

    good = [{"name": "a", "check": "red if x"}, {"name": "b", "check": "red if y"}]
    check("two well-formed bars validate clean", validate_bars(good) == [])

    four = good + [{"name": "c", "check": "z"}, {"name": "d", "check": "w"}]
    check("four bars rejected by Level 1", any("Level 1" in p for p in validate_bars(four)))

    nocheck = [{"name": "a", "check": "  "}]
    check("bar without a red-check rejected by Level 2", any("Level 2" in p for p in validate_bars(nocheck)))

    kept, report = apply_use(good, {"a": "caught a fake receipt"})
    check("bar that caught something is KEPT with its catch",
          [b["name"] for b in kept] == ["a"] and kept[0]["catches"] == ["caught a fake receipt"])
    check("bar that caught nothing is DROPPED", any(r.startswith("DROP b") for r in report))
    check("input bars not mutated", "catches" not in good[0])

    try:
        apply_use(good, {"zzz": "x"})
        check("unknown bar name in catches is refused", False)
    except ValueError:
        check("unknown bar name in catches is refused", True)

    claims = [{"text": "tests green", "receipt": "run 1"}, {"text": "half done", "status": "unfinished"},
              {"text": "it works"}]
    check("Level 0 flags only the receipt-less, unmarked claim", check_claims(claims) == ["it works"])
    return all(results)


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
