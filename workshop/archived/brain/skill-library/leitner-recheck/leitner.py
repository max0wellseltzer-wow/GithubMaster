"""leitner - re-verify claims on a spaced schedule, the way language learners review flash cards in Leitner boxes
(backs leitner-recheck).

Every check (a claim with a command that verifies it) sits in a box. A pass moves it up one box and it waits longer;
a fail drops it to box 1 and it comes back tomorrow. The state is rebuilt by replaying an append-only JSONL log, so
the schedule cannot be edited by hand.
  intervals (days) per box: --intervals 1,2,4,8,16,32 (box 1 .. 6)
  checks file (JSON): {"ground-truth-hourly-job": {"cmd": ["python", "x.py", "--check"], "claim": "the hourly job ran"}}
  log rows: {"check": id, "t": "2026-10-16T10:00:00Z", "result": "pass"|"fail", "box": n}

    python leitner.py due LOG.jsonl [--checks checks.json] [--now T] [--intervals ...]
    python leitner.py record LOG.jsonl --check ID --result pass|fail [--now T]
    python leitner.py run LOG.jsonl --checks checks.json [--now T] [--timeout 120]      # run what is due, record it
    python leitner.py --selftest
`due` lists DUE (with days overdue) and NEW checks, then the rest with their next date; `run` executes each due
check's argv (no shell; exit 0 = pass) and appends the results. Exit 0 nothing due / all run checks passed, 1 something
due (due) or a check failed (run), 2 bad arguments.
"""
from __future__ import annotations

import datetime as dt
import json
import subprocess
import sys
import tempfile
from pathlib import Path

DEFAULT = (1, 2, 4, 8, 16, 32)


def now_utc() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0)


def parse_t(s: str) -> dt.datetime:
    t = dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
    return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)


def fmt(t: dt.datetime) -> str:
    return t.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def read_log(p: Path) -> list:
    if not p.exists():
        return []
    return [json.loads(ln) for ln in p.read_text(encoding="utf-8").splitlines() if ln.strip()]


def replay(rows, intervals=DEFAULT) -> dict:
    """check -> {box, last, next, passes, fails}"""
    st = {}
    for r in sorted(rows, key=lambda r: parse_t(r["t"])):
        s = st.setdefault(r["check"], {"box": 1, "last": None, "passes": 0, "fails": 0})
        t = parse_t(r["t"])
        if r["result"] == "pass":
            s["box"] = min(s["box"] + 1, len(intervals))
            s["passes"] += 1
        else:
            s["box"] = 1
            s["fails"] += 1
        s["last"] = t
    for s in st.values():
        s["next"] = s["last"] + dt.timedelta(days=intervals[s["box"] - 1])
    return st


def due(rows, checks, now, intervals=DEFAULT) -> list:
    st = replay(rows, intervals)
    out = []
    for cid in sorted(set(checks) | set(st)):
        s = st.get(cid)
        if s is None:
            out.append({"check": cid, "state": "NEW", "box": 1, "next": None, "overdue_days": 0.0})
            continue
        od = (now - s["next"]).total_seconds() / 86400
        out.append({"check": cid, "state": "DUE" if od >= 0 else "WAIT", "box": s["box"], "next": s["next"],
                    "overdue_days": od, "passes": s["passes"], "fails": s["fails"]})
    out.sort(key=lambda d: ({"NEW": 0, "DUE": 1, "WAIT": 2}[d["state"]], -d["overdue_days"]))
    return out


def record(log: Path, cid, result, now, intervals=DEFAULT) -> dict:
    if result not in ("pass", "fail"):
        raise ValueError("result must be pass or fail")
    rows = read_log(log)
    if rows and max(parse_t(r["t"]) for r in rows) > now:
        raise ValueError("refusing a backdated record: the log already has a later row")
    st = replay(rows + [{"check": cid, "t": fmt(now), "result": result}], intervals)
    row = {"check": cid, "t": fmt(now), "result": result, "box": st[cid]["box"]}
    with log.open("a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(row) + "\n")
    return row


def main(argv) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if argv[:1] == ["--selftest"]:
        return 0 if _selftest() else 1
    if len(argv) < 2 or argv[0] not in ("due", "record", "run"):
        print(__doc__)
        return 2
    args, o = argv[2:], {}
    try:
        for f in ("--checks", "--now", "--intervals", "--check", "--result", "--timeout"):
            if f in args:
                i = args.index(f)
                o[f] = args[i + 1]
                del args[i:i + 2]
        if args:
            raise ValueError(f"unexpected {args}")
        log = Path(argv[1])
        now = parse_t(o["--now"]) if "--now" in o else now_utc()
        iv = tuple(float(x) for x in o["--intervals"].split(",")) if "--intervals" in o else DEFAULT
        checks = json.loads(Path(o["--checks"]).read_text(encoding="utf-8")) if "--checks" in o else {}
        if argv[0] == "record":
            row = record(log, o["--check"], o["--result"], now, iv)
            print(f"recorded {row['check']} {row['result']} -> box {row['box']}")
            return 0
        rows = read_log(log)
        d = due(rows, checks, now, iv)
    except (ValueError, KeyError, OSError, json.JSONDecodeError) as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2
    if argv[0] == "due":
        for x in d:
            nxt = "now" if x["next"] is None else fmt(x["next"])
            extra = f"{x['overdue_days']:.1f} d overdue" if x["state"] == "DUE" else ("never checked" if x["state"] == "NEW"
                                                                                        else f"next {nxt}")
            print(f"{x['state']:<5} box {x['box']}  {x['check']:<32} {extra}")
        n = sum(x["state"] in ("DUE", "NEW") for x in d)
        print(f"{n} of {len(d)} check(s) due")
        return 1 if n else 0
    failed = 0
    for x in d:
        if x["state"] not in ("DUE", "NEW"):
            continue
        spec = checks.get(x["check"])
        if not spec:
            print(f"SKIP  {x['check']} (no command in the checks file)")
            continue
        cmd = [sys.executable if a == "python" else a for a in spec["cmd"]]
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=float(o.get("--timeout", 120)))
            res = "pass" if r.returncode == 0 else "fail"
        except (OSError, subprocess.TimeoutExpired):
            res = "fail"
        row = record(log, x["check"], res, now, iv)
        failed += res == "fail"
        print(f"{res.upper():<5} {x['check']:<32} -> box {row['box']}  {spec.get('claim', '')}")
    return 1 if failed else 0


def _selftest() -> bool:
    ok = {}
    t0 = parse_t("2026-10-01T09:00:00Z")
    day = dt.timedelta(days=1)
    with tempfile.TemporaryDirectory() as td:
        log = Path(td) / "log.jsonl"
        r1 = record(log, "a", "pass", t0)
        ok["a first pass lands in box 2"] = r1["box"] == 2
        r2 = record(log, "a", "pass", t0 + 2 * day)
        ok["a second pass moves up to box 3"] = r2["box"] == 3
        st = replay(read_log(log))
        ok["box 3 waits 4 days"] = st["a"]["next"] == t0 + 6 * day
        r3 = record(log, "a", "fail", t0 + 6 * day)
        ok["a fail drops to box 1 (back tomorrow)"] = r3["box"] == 1 and replay(read_log(log))["a"]["next"] == t0 + 7 * day
        d = {x["check"]: x for x in due(read_log(log), {"a": {}, "b": {}}, t0 + 8 * day)}
        ok["a registered check never run is NEW"] = d["b"]["state"] == "NEW"
        ok["an overdue check is DUE with its days overdue"] = d["a"]["state"] == "DUE" and abs(d["a"]["overdue_days"] - 1) < 1e-9
        d2 = {x["check"]: x for x in due(read_log(log), {"a": {}}, t0 + 6.5 * day)}
        ok["a check not yet due WAITs"] = d2["a"]["state"] == "WAIT"
        try:
            record(log, "a", "pass", t0)
            ok["a backdated record is refused"] = False
        except ValueError:
            ok["a backdated record is refused"] = True
        for k in range(10):
            record(log, "c", "pass", t0 + (10 + 40 * k) * day)
        ok["the box is capped at the last interval"] = replay(read_log(log))["c"]["box"] == 6
        checks = {"ok": {"cmd": ["python", "-c", "pass"], "claim": "python runs"},
                  "bad": {"cmd": ["python", "-c", "import sys; sys.exit(3)"], "claim": "exits 3"}}
        log2 = Path(td) / "l2.jsonl"
        import contextlib, io
        with contextlib.redirect_stdout(io.StringIO()):
            rc = main(["run", str(log2), "--checks", str(_write(td, checks)),
                       "--now", "2026-10-02T00:00:00Z"])
            rcd = main(["due", str(log2), "--checks", str(_write(td, checks)), "--now", "2026-10-02T01:00:00Z"])
        st2 = replay(read_log(log2))
        ok["run executes due checks and records pass / fail (exit 1 on a fail)"] = (
            rc == 1 and st2["ok"]["box"] == 2 and st2["bad"]["box"] == 1)
        ok["right after a run the failed check is not due until tomorrow (due exits 0)"] = rcd == 0
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def _write(td, checks) -> Path:
    p = Path(td) / "checks.json"
    p.write_text(json.dumps(checks), encoding="utf-8")
    return p


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
