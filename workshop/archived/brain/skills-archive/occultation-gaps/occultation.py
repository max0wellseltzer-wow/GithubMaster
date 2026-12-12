"""occultation-gaps: tell one shared outage apart from many separate gaps across many series on one time grid.

When the moon passes in front of a star field many stars blink out together; one star going dark alone is that
star. Input: observations (series, time) - CSV lines "series,time" or JSONL with --series-field/--time-field - and
the grid (--period seconds, --anchor). Each time maps to a grid slot; a time off the grid by more than --tol of a
period REFUSES the run. A series is "active" from its first to its last slot; a missing slot inside that span is a
gap. A slot where at least --min-series series AND at least --share of the active series are missing is occulted;
consecutive occulted slots form one OCCULTATION (a shared outage). Gaps outside occultations are PRIVATE to their
series. Times: epoch seconds or ISO.
Read-only. Exit 0 no gaps, 1 gaps found, 2 refused.
"""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path


class Refused(ValueError):
    pass


def to_epoch(v):
    s = str(v).strip()
    try:
        return float(s)
    except ValueError:
        pass
    try:
        d = datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        raise Refused(f"unreadable time {v!r}")
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return d.timestamp()


def slots(obs, period, anchor=0.0, tol=0.1):
    """{series: set(slot)}; refuses off-grid times."""
    out = {}
    for s, t in obs:
        x = (to_epoch(t) - anchor) / period
        k = round(x)
        if abs(x - k) > tol:
            raise Refused(f"{s} at {t} is off the grid by {abs(x - k):.2f} periods")
        out.setdefault(s, set()).add(k)
    return out


def analyse(sl, min_series=2, share=0.5):
    span = {s: (min(v), max(v)) for s, v in sl.items()}
    missing = {}
    for s, v in sl.items():
        lo, hi = span[s]
        for k in range(lo, hi + 1):
            if k not in v:
                missing.setdefault(k, []).append(s)
    occulted = []
    for k in sorted(missing):
        active = sum(1 for lo, hi in span.values() if lo <= k <= hi)
        if len(missing[k]) >= min_series and len(missing[k]) >= share * active:
            occulted.append(k)
    events, cur = [], None
    for k in occulted:
        if cur and k == cur["end"] + 1:
            cur["end"] = k
            cur["series"] |= set(missing[k])
        else:
            cur = {"start": k, "end": k, "series": set(missing[k])}
            events.append(cur)
    occ = set(occulted)
    private = {}
    for k in sorted(missing):
        if k in occ:
            continue
        for s in missing[k]:
            private.setdefault(s, []).append(k)
    return {"events": events, "private": private, "n_series": len(sl),
            "missing_slots": sum(len(v) for v in missing.values())}


def runs(ks):
    out, cur = [], None
    for k in ks:
        if cur and k == cur[1] + 1:
            cur[1] = k
        else:
            cur = [k, k]
            out.append(cur)
    return out


def render(rep, period, anchor):
    def iso(k):
        return datetime.fromtimestamp(anchor + k * period, timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
    out = [f"occultation-gaps: {len(rep['events'])} shared outage(s), "
           f"{sum(len(v) for v in rep['private'].values())} private missing slot(s) across {rep['n_series']} series"]
    for e in rep["events"]:
        out.append(f"  OCCULTATION {iso(e['start'])} .. {iso(e['end'])} ({e['end'] - e['start'] + 1} slots), "
                   f"{len(e['series'])} series dark: {', '.join(sorted(e['series'])[:8])}")
    for s in sorted(rep["private"]):
        for a, b in runs(rep["private"][s]):
            out.append(f"  PRIVATE     {s}: {iso(a)}" + ("" if a == b else f" .. {iso(b)}") + f" ({b - a + 1} slots)")
    return "\n".join(out)


def load(path, sf="series", tf="t"):
    text = Path(path).read_text(encoding="utf-8")
    obs = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("{"):
            r = json.loads(line)
            obs.append((str(r[sf]), r[tf]))
        else:
            s, t = line.split(",", 1)
            if s.strip().lower() == sf:
                continue
            obs.append((s.strip(), t.strip()))
    if not obs:
        raise Refused("no observations")
    return obs


def _selftest():
    ok = True

    def check(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    names = list("ABCDE")
    obs = [(s, t * 3600) for s in names for t in range(20)
           if not (s != "E" and 8 <= t <= 10) and not (s == "B" and t == 15)]
    rep = analyse(slots(obs, 3600))
    check("4 of 5 dark for slots 8-10 -> one OCCULTATION of 3 slots",
          len(rep["events"]) == 1 and (rep["events"][0]["start"], rep["events"][0]["end"]) == (8, 10)
          and rep["events"][0]["series"] == set("ABCD"))
    check("B alone at slot 15 -> PRIVATE", rep["private"] == {"B": [15]})
    late = obs + [("F", t * 3600) for t in range(12, 20)]
    rep = analyse(slots(late, 3600))
    check("a series that starts late is not missing before it starts", "F" not in rep["private"]
          and all("F" not in e["series"] for e in rep["events"]))
    obs3 = [(s, t) for s in "ABC" for t in range(20) if not (s in "AB" and t == 5)]
    obs3 += [(s, t) for s in "DEFG" for t in range(15, 20)]
    check("share counts only series active at that slot (2 of 3, not 2 of 7)",
          len(analyse(slots(obs3, 1))["events"]) == 1)
    obs2 = [(s, t) for s in "ABCD" for t in range(10) if not (s in "AB" and t == 4)]
    check("2 of 4 dark meets share 0.5 -> occulted", len(analyse(slots(obs2, 1))["events"]) == 1)
    check("same gap under share 0.6 -> two private gaps",
          analyse(slots(obs2, 1), share=0.6)["private"] == {"A": [4], "B": [4]})
    check("one dark series never makes an occultation, even alone",
          analyse(slots([("A", 0), ("A", 2)], 1), min_series=2, share=0.0)["events"] == [])
    check("ISO times on an hourly grid", slots([("A", "2026-10-16T01:00:00Z")], 3600) ==
          {"A": {round(to_epoch("2026-10-16T01:00:00Z") / 3600)}})
    try:
        slots([("A", 1800)], 3600)
        check("off-grid time refused", False)
    except Refused:
        check("off-grid time refused", True)
    check("two separate outages stay separate",
          len(analyse(slots([(s, t) for s in "ABC" for t in range(10) if t not in (2, 6)], 1))["events"]) == 2)
    print("SELFTEST OK" if ok else "SELFTEST FAILED")
    return ok


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("observations", nargs="?", help="CSV 'series,time' lines or JSONL")
    ap.add_argument("--period", type=float, help="grid period in seconds")
    ap.add_argument("--anchor", default="0", help="one grid time (ISO or epoch)")
    ap.add_argument("--tol", type=float, default=0.1, help="allowed distance from the grid, in periods")
    ap.add_argument("--min-series", type=int, default=2)
    ap.add_argument("--share", type=float, default=0.5)
    ap.add_argument("--series-field", default="series")
    ap.add_argument("--time-field", default="t")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return 0 if _selftest() else 1
    if not a.observations or not a.period:
        ap.error("observations and --period are required")
    try:
        anchor = to_epoch(a.anchor)
        rep = analyse(slots(load(a.observations, a.series_field, a.time_field), a.period, anchor, a.tol),
                      a.min_series, a.share)
    except (Refused, OSError, ValueError, KeyError) as e:
        print(f"REFUSED: {e}")
        return 2
    if a.json:
        print(json.dumps({**rep, "events": [dict(e, series=sorted(e["series"])) for e in rep["events"]]}, indent=1))
    else:
        print(render(rep, a.period, anchor))
    return 1 if rep["missing_slots"] else 0


if __name__ == "__main__":
    sys.exit(main())
