"""check_eta - how long will this check take, from the registry's own history (read-only).

The registry chain (shared/registry.chain.jsonl, written by tv_core.checklog) has one RUN record per finished
project check, stamped when it ENDS (run_id and time_utc are both end times - there is no start time and no duration
field). check_all runs projects one after another, so a project's duration is estimated as the gap from the
previous registry record to its own, kept only when that gap is under --max-gap (a longer gap means idle time,
not a check). The estimate is therefore an UPPER BOUND per sample; the tool says so.

    python check_eta.py <registry.chain.jsonl> [project ...] [--root DIR] [--heavy N] [--elapsed MIN]
                        [--max-gap MIN] [--per-job F]
    python check_eta.py --selftest

Per project: n samples, median and p90 duration, seconds per test, test count now (from DIR/<project>/tests.json
when --root is given) vs the last run's passed count, and the estimate = median per-test time x tests now x the
load factor (1 + F*N for N other heavy jobs, F=0.5 by default - an assumption, printed). --elapsed flags OVERDUE
when a run has gone past p90 x load factor. With several projects it also prints the sum (a check_all ETA).
Exit 0, or 3 when --elapsed is OVERDUE for any project, 2 on bad input.
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path


def _t(s: str) -> datetime:
    t = datetime.fromisoformat(s.replace("Z", "+00:00"))
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def load(registry: Path) -> list:
    recs = []
    with open(registry, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                recs.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return recs


def samples(recs: list, max_gap_s: float) -> dict:
    """project -> [(duration_s, passed or None, status, end_iso)], durations from the gap to the previous record."""
    out: dict = {}
    prev = None
    for r in recs:
        try:
            end = _t(r["time_utc"])
        except (KeyError, ValueError):
            continue
        b = r.get("body") or {}
        d = b.get("details") or {}
        if d.get("kind") == "check" and prev is not None:
            gap = (end - prev).total_seconds()
            if 0 < gap <= max_gap_s:
                passed = (d.get("coverage") or {}).get("passed")
                out.setdefault(b.get("project", "?"), []).append((gap, passed, b.get("status"), r["time_utc"]))
        prev = end
    return out


def p90(xs: list) -> float:
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(0.9 * (len(xs) - 1) + 0.999))] if xs else 0.0


def tests_now(root: Path | None, project: str):
    if root is None:
        return None
    p = Path(root) / project / "tests.json"
    if not p.exists():
        return None
    data = json.loads(p.read_text(encoding="utf-8"))
    checks = data.get("checks", data) if isinstance(data, dict) else data
    return len(checks)


def estimate(rows: list, n_tests, load: float) -> dict:
    durs = [d for d, *_ in rows]
    per_test = [d / p for d, p, *_ in rows if p]
    last_passed = next((p for _, p, *_ in reversed(rows) if p), None)
    med = statistics.median(durs)
    if per_test and n_tests:
        base = statistics.median(per_test) * n_tests
        basis = f"{statistics.median(per_test):.2f} s/test x {n_tests} tests"
    else:
        base, basis = med, "median duration (no test counts)"
    return {"n": len(durs), "median": med, "p90": p90(durs), "last_passed": last_passed, "tests_now": n_tests,
            "est": base * load, "basis": basis, "load": load}


def hms(s: float) -> str:
    s = int(round(s))
    return f"{s // 3600}h{s % 3600 // 60:02d}m" if s >= 3600 else f"{s // 60}m{s % 60:02d}s"


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["--selftest"]:
        return 0 if _selftest() else 1
    ap = argparse.ArgumentParser(prog="check_eta")
    ap.add_argument("registry")
    ap.add_argument("projects", nargs="*")
    ap.add_argument("--root")
    ap.add_argument("--heavy", type=int, default=0, help="other heavy jobs running at the same time")
    ap.add_argument("--per-job", type=float, default=0.5, help="slowdown per other heavy job (assumption)")
    ap.add_argument("--elapsed", type=float, help="minutes the current run has been going")
    ap.add_argument("--max-gap", type=float, default=180.0, help="minutes; longer gaps are idle time, dropped")
    try:
        a = ap.parse_args(argv)
    except SystemExit:
        return 2
    reg = Path(a.registry)
    if not reg.exists():
        print(f"no registry at {reg}")
        return 2
    by = samples(load(reg), a.max_gap * 60)
    projects = a.projects or sorted(by)
    load_f = 1 + a.per_job * max(0, a.heavy)
    total, overdue = 0.0, []
    print(f"durations = gap to the previous registry record (upper bound); load factor {load_f:.2f} "
          f"({a.heavy} other heavy job(s) x {a.per_job})")
    for proj in projects:
        rows = by.get(proj)
        if not rows:
            print(f"{proj}: NO HISTORY (no check record within {a.max_gap:.0f} min of a previous record)")
            continue
        e = estimate(rows, tests_now(Path(a.root) if a.root else None, proj), load_f)
        total += e["est"]
        grow = ""
        if e["tests_now"] and e["last_passed"] and e["tests_now"] != e["last_passed"]:
            grow = f" (last run passed {e['last_passed']})"
        line = (f"{proj}: n={e['n']} median {hms(e['median'])} p90 {hms(e['p90'])} | tests now "
                f"{e['tests_now'] if e['tests_now'] is not None else '?'}{grow} | ETA {hms(e['est'])} [{e['basis']}"
                f" x {load_f:.2f}]")
        if a.elapsed is not None:
            limit = e["p90"] * load_f
            if a.elapsed * 60 > limit:
                overdue.append(proj)
                line += f" | OVERDUE: {a.elapsed:.0f} min > p90 x load {hms(limit)}"
            else:
                line += f" | within p90 ({a.elapsed:.0f} min of {hms(limit)})"
        print(line)
    if len(projects) > 1:
        print(f"TOTAL ETA {hms(total)} for {len(projects)} project(s) run one after another")
    return 3 if overdue else 0


def _selftest() -> bool:
    ok = {}
    d = Path(tempfile.mkdtemp(prefix="checketa_"))
    reg = d / "registry.chain.jsonl"

    def rec(seq, t, proj, passed, kind="check", status="OK"):
        return json.dumps({"body": {"details": {"kind": kind, "coverage": {"passed": passed}}, "project": proj,
                                    "run_id": "check-" + t, "status": status}, "kind": "RUN", "seq": seq, "time_utc": t})

    lines = [rec(0, "2026-10-15T10:00:00+00:00", "tv-core", 500),
             rec(1, "2026-10-15T10:10:00+00:00", "tv-lens", 350),          # 10 min
             rec(2, "2026-10-15T12:00:00+00:00", "tv-forge", 680),         # 110 min
             rec(3, "2026-10-15T12:10:00+00:00", "tv-core", 500),          # 10 min
             rec(4, "2026-10-15T20:00:00+00:00", "tv-lens", 350),          # 8 h idle gap: dropped
             rec(5, "2026-10-15T20:30:00+00:00", "x", None, kind="harvest"),
             rec(6, "2026-10-15T20:40:00+00:00", "tv-lens", 350),          # 10 min after a non-check record
             "{torn"]
    reg.write_text("\n".join(lines) + "\n", encoding="utf-8")
    by = samples(load(reg), 180 * 60)
    ok["idle gaps over --max-gap are dropped"] = [r[0] for r in by["tv-lens"]] == [600.0, 600.0]
    ok["non-check records are not projects but still bound the next gap"] = "x" not in by and len(by["tv-lens"]) == 2
    ok["forge sample is 110 min"] = by["tv-forge"][0][0] == 6600.0
    ok["the very first record has no duration"] = [r[3][11:16] for r in by["tv-core"]] == ["12:10"]
    (d / "tv-forge").mkdir()
    (d / "tv-forge" / "tests.json").write_text(json.dumps({"note": "n", "checks": [{"id": i} for i in range(1020)]}),
                                               encoding="utf-8")
    e = estimate(by["tv-forge"], tests_now(d, "tv-forge"), 1.0)
    ok["ETA scales with tests now (680 -> 1020 tests = 1.5x)"] = abs(e["est"] - 9900.0) < 1e-6
    ok["load factor multiplies the ETA"] = abs(estimate(by["tv-forge"], 680, 1.5)["est"] - 9900.0) < 1e-6
    ok["no tests.json falls back to the median"] = estimate(by["tv-lens"], None, 1.0)["est"] == 600.0
    ok["p90 of 1..10 is 10 (conservative)"] = p90(list(range(1, 11))) == 10
    ok["just over p90 (11 min vs 10) is OVERDUE (exit 3)"] = main([str(reg), "tv-lens", "--elapsed", "11"]) == 3
    ok["the load factor stretches the OVERDUE line (11 min, 1 heavy job)"] = main(
        [str(reg), "tv-lens", "--elapsed", "11", "--heavy", "1"]) == 0
    ok["inside p90 exits 0"] = main([str(reg), "tv-lens", "tv-forge", "--elapsed", "5", "--root", str(d)]) == 0
    ok["missing registry exits 2"] = main([str(d / "nope.jsonl")]) == 2
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


if __name__ == "__main__":
    sys.exit(main())
