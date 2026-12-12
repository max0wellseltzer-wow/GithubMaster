"""catchup_eta - when will the nightly refresh catch up? (backs the nightly-catchup-eta skill).

Fits seconds per symbol from refresh progress snapshots (refresh.progress.json: done, total, elapsed_s), takes the
time the steps BEFORE the refresh eat out of each night from NIGHTLY_LOG.jsonl (non-dry-run rows of the pre-steps,
default update-bars), and projects how many scheduled nights the remaining backlog needs inside the task's time
limit (default 8 h), with a low/mid/high interval:
  * rate (s/symbol): with >= 3 snapshots, the bootstrap-ci interval of the mean rate; with fewer, the observed
    min/max widened by --band (default 15%) - an ASSUMPTION, printed as such.
  * overhead (s/night): min / median / max of the observed pre-step seconds (+-band when only one night is logged).
  * nights = ceil(backlog / floor((window - overhead) / rate)); the date is the nth scheduled weekday from --start.
Also says whether a FULL refresh of the universe fits one night (steady state after the catch-up).

    python catchup_eta.py --progress data/stocks/cache/refresh.progress.json --log data/nightly/NIGHTLY_LOG.jsonl
                          [--root $AUTOTRADE_ROOT] [--window-h 8] [--days Tue,Wed,Thu,Fri,Sat] [--start 2026-10-16]
                          [--backlog N] [--band 0.15] [--pre-steps update-bars]
    python catchup_eta.py --selftest
Paths are relative to --root (default $AUTOTRADE_ROOT, else the current directory). Read-only.
"""
from __future__ import annotations

import json
import math
import os
import statistics
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

sys.dont_write_bytecode = True
SK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SK / "bootstrap-ci"))
from bootstrap import ci  # noqa: E402

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def read_progress(paths) -> list:
    obs = []
    for p in paths:
        d = json.loads(Path(p).read_text(encoding="utf-8"))
        done, total, el = d.get("done"), d.get("total"), d.get("elapsed_s")
        if not (isinstance(done, (int, float)) and isinstance(el, (int, float)) and done > 0 and el > 0):
            raise ValueError(f"{p}: progress needs done > 0 and elapsed_s > 0 (got done={done}, elapsed_s={el})")
        obs.append({"done": done, "total": total, "elapsed_s": el, "rate": el / done, "at": d.get("updated_utc"),
                    "state": d.get("state"), "statuses": d.get("statuses")})
    return obs


def read_overheads(log_path, pre_steps=("update-bars",)) -> list:
    """Seconds per night spent in the pre-steps (non-dry-run rows), grouped by UTC date of the row."""
    nights = {}
    for line in Path(log_path).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        if r.get("dry_run") or r.get("step") not in pre_steps:
            continue
        day = str(r.get("at", ""))[:10]
        nights[day] = nights.get(day, 0.0) + float(r.get("seconds", 0.0))
    return sorted(nights.values())


def nth_run_date(start: date, n: int, weekdays) -> date:
    d, k = start, 0
    while True:
        if DAYS[d.weekday()] in weekdays:
            k += 1
            if k == n:
                return d
        d += timedelta(days=1)


def project(backlog: int, rates: list, overheads: list, window_s: float = 8 * 3600, start: date | None = None,
            weekdays=tuple(DAYS), band: float = 0.15, total: int | None = None, seed: int = 0) -> dict:
    if backlog < 0 or not rates or any(r <= 0 for r in rates):
        raise ValueError("need backlog >= 0 and at least one positive seconds-per-symbol rate")
    if not weekdays or any(w not in DAYS for w in weekdays):
        raise ValueError(f"weekdays must be drawn from {DAYS}")
    start = start or date.today()
    mid_rate = sum(rates) / len(rates)
    if len(rates) >= 3:
        c = ci(rates, n_boot=1000, seed=seed)
        rate_lo, rate_hi, rate_basis = c["low"], c["high"], f"bootstrap 95% CI over {len(rates)} snapshots"
    else:
        rate_lo, rate_hi = min(rates) * (1 - band), max(rates) * (1 + band)
        rate_basis = f"{len(rates)} snapshot(s) +-{band:.0%} ASSUMED band"
    ov = overheads or [0.0]
    ov_mid = statistics.median(ov)
    ov_lo, ov_hi = (min(ov), max(ov)) if len(ov) > 1 else (ov[0] * (1 - band), ov[0] * (1 + band))
    out = {"backlog": backlog, "window_s": window_s, "rate_basis": rate_basis, "caught_up": backlog == 0,
           "overhead_basis": f"{len(overheads)} logged night(s)" if overheads else "no pre-step rows - assumed 0"}
    for name, rate, ovh in (("fast", rate_lo, ov_lo), ("mid", mid_rate, ov_mid), ("slow", rate_hi, ov_hi)):
        per_night = math.floor(max(0.0, window_s - ovh) / rate)
        nights = math.ceil(backlog / per_night) if per_night > 0 else None
        out[name] = {"rate_s": rate, "overhead_s": ovh, "per_night": per_night, "nights": nights,
                     "date": (nth_run_date(start, nights, weekdays).isoformat() if nights else None)}
    if total:
        need = total * mid_rate + ov_mid
        out["steady_state"] = {"full_refresh_h": need / 3600, "fits": need <= window_s}
    return out


def render(r: dict) -> str:
    lines = [f"backlog {r['backlog']} symbols, window {r['window_s']/3600:.1f} h; rate: {r['rate_basis']}; "
             f"overhead: {r['overhead_basis']}"]
    if r.get("caught_up"):
        # survey 2026-10-24: backlog 0 printed "NEVER night(s) -> never"; nights = 0 means nothing is left to refresh
        lines.append("  CAUGHT UP: backlog 0 - no catch-up night needed (0 nights at every rate)")
    else:
        for k in ("fast", "mid", "slow"):
            s = r[k]
            lines.append(f"  {k:<4} {s['rate_s']:.2f} s/sym, overhead {s['overhead_s']/3600:.2f} h -> {s['per_night']} "
                         f"sym/night -> {'NEVER' if s['nights'] is None else s['nights']} night(s) -> {s['date'] or 'never'}")
    if "steady_state" in r:
        ss = r["steady_state"]
        lines.append(f"  steady state: a full-universe refresh needs {ss['full_refresh_h']:.1f} h -> "
                     f"{'fits' if ss['fits'] else 'DOES NOT FIT'} the window")
    return "\n".join(lines)


def _selftest() -> bool:
    import random
    import shutil
    import tempfile
    rng = random.Random("nightly-catchup-eta/selftest")
    ok = {}
    r = project(10000, [4.0], [3600.0], window_s=8 * 3600, start=date(2026, 10, 13), weekdays=("Tue", "Wed"), band=0.0)
    ok["planted: 4 s/sym, 1 h overhead, 8 h window -> 6300/night, 2 nights, 2nd Tue/Wed run = Wed 2026-10-14"] = (
        r["mid"]["per_night"] == 6300 and r["mid"]["nights"] == 2 and r["mid"]["date"] == "2026-10-14")
    ok["schedule skips non-run days (3rd Tue-Sat run from Fri 10-16 is Tue 10-20)"] = (
        nth_run_date(date(2026, 10, 16), 3, ("Tue", "Wed", "Thu", "Fri", "Sat")) == date(2026, 10, 20))
    r2 = project(12747, [4.18], [5632.0], start=date(2026, 10, 16), total=12747)
    ok["interval is ordered fast <= mid <= slow and steady state flags a 15 h refresh as NOT fitting 8 h"] = (
        r2["fast"]["nights"] <= r2["mid"]["nights"] <= r2["slow"]["nights"] and not r2["steady_state"]["fits"])
    rates = [rng.gauss(4.0, 0.2) for _ in range(6)]
    r3 = project(5000, rates, [3000, 3600, 4200], start=date(2026, 10, 16))
    ok["with >= 3 snapshots the rate interval is the bootstrap CI and brackets the mean"] = (
        "bootstrap" in r3["rate_basis"] and r3["fast"]["rate_s"] <= sum(rates) / 6 <= r3["slow"]["rate_s"])
    ok["overhead >= window -> NEVER, not a crash"] = project(100, [1.0], [9 * 3600.0])["mid"]["nights"] is None
    r0 = project(0, [4.18], [5632.0], start=date(2026, 10, 24), weekdays=("Tue", "Wed", "Thu", "Fri", "Sat"), total=12747)
    txt0 = render(r0)
    ok["backlog 0 -> caught up: 0 nights, a CAUGHT UP line, no NEVER, steady state still reported (survey 2026-10-24)"] = (
        r0["caught_up"] and r0["mid"]["nights"] == 0 and "CAUGHT UP" in txt0 and "NEVER" not in txt0 and "steady state" in txt0
        and "NEVER" in render(project(100, [1.0], [9 * 3600.0])))
    tmp = Path(tempfile.mkdtemp(prefix="eta_"))
    try:
        (tmp / "p.json").write_text(json.dumps({"done": 5520, "total": 12747, "elapsed_s": 23065.0}), encoding="utf-8")
        (tmp / "log.jsonl").write_text("\n".join(json.dumps(x) for x in (
            {"at": "2026-10-11T10:00:00", "step": "update-bars", "seconds": 0.0, "dry_run": True},
            {"at": "2026-10-14T07:33:55", "step": "update-bars", "seconds": 5631.9, "dry_run": False},
            {"at": "2026-10-14T07:40:00", "step": "rank-stocks", "seconds": 5.0, "dry_run": False})), encoding="utf-8")
        obs = read_progress([tmp / "p.json"])
        ok["readers: rate = elapsed/done (4.178 s), overhead keeps only the real update-bars night"] = (
            abs(obs[0]["rate"] - 23065 / 5520) < 1e-9 and read_overheads(tmp / "log.jsonl") == [5631.9])
        (tmp / "bad.json").write_text(json.dumps({"done": 0, "total": 10, "elapsed_s": 5}), encoding="utf-8")
        try:
            read_progress([tmp / "bad.json"])
            ok["planted bad progress (done = 0) refused"] = False
        except ValueError:
            ok["planted bad progress (done = 0) refused"] = True
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    try:
        project(10, [4.0], [0.0], weekdays=("Funday",))
        ok["bad weekday name refused"] = False
    except ValueError:
        ok["bad weekday name refused"] = True
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def _arg(argv, flag, default=None):
    return argv[argv.index(flag) + 1] if flag in argv else default


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    root = Path(_arg(argv, "--root", os.environ.get("AUTOTRADE_ROOT", ".")))
    prog = [root / p for p in _arg(argv, "--progress", "data/stocks/cache/refresh.progress.json").split(",")]
    log = root / _arg(argv, "--log", "data/nightly/NIGHTLY_LOG.jsonl")
    try:
        obs = read_progress(prog)
        ovs = read_overheads(log, tuple(_arg(argv, "--pre-steps", "update-bars").split(","))) if log.exists() else []
        last = obs[-1]
        backlog = int(_arg(argv, "--backlog", (last["total"] or 0) - last["done"]))
        start = _arg(argv, "--start")
        start = date.fromisoformat(start) if start else (
            (datetime.fromisoformat(last["at"]).date() + timedelta(days=1)) if last["at"] else date.today())
        r = project(backlog, [o["rate"] for o in obs], ovs, float(_arg(argv, "--window-h", 8)) * 3600, start,
                    tuple(_arg(argv, "--days", ",".join(DAYS)).split(",")), float(_arg(argv, "--band", 0.15)),
                    total=last["total"])
    except (ValueError, OSError) as e:
        print(f"refused: {e}")
        return 2
    print(f"progress: {last['state']} {last['done']}/{last['total']} at {last['at']} "
          f"({last['rate']:.2f} s/sym; statuses {last['statuses']}); first projected night {start}")
    print(render(r))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
