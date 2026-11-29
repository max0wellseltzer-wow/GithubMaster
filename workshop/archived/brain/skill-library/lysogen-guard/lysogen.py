"""lysogen-guard: dormant checks that sit beside a pipeline and go red only once their trigger appears.

A guard file (JSON) lists prophages. Each has a probe, a file (relative to the guard file) and settings:
  stale     trigger: file has >= min_rows rows.        red: newest row time older than max_age_h at --now.
  unscored  trigger: >= min_rows prediction rows.      red: a prediction is due (older than max_lag_h) and no
                                                         score row is at or after the newest due prediction.
  absent    trigger: --now >= "after".                 red: the file does not exist or has no rows.
Any prophage may carry "after" (ISO or epoch): it stays DORMANT until then. Each prophage is DORMANT (trigger not
met, reason shown), HELD (triggered, green) or LYSED (triggered, red).
Read-only. Exit 0 none lysed, 1 any LYSED, 2 refused (bad guard file, unknown probe, unreadable time).
"""
import argparse
import json
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path


class Refused(ValueError):
    pass


def to_epoch(v):
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return float(v)
    s = str(v).strip()
    try:
        return float(s)
    except ValueError:
        pass
    s = s.replace("Z", "+00:00")
    try:
        d = datetime.fromisoformat(s)
    except ValueError:
        raise Refused(f"unreadable time {v!r}")
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return d.timestamp()


def rows_of(path):
    p = Path(path)
    if not p.exists():
        return None
    out = []
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                raise Refused(f"{p.name}: a line is not JSON")
    return out


def times(rows, field, kind=None, kind_field="kind"):
    out = []
    for r in rows:
        if kind is not None and r.get(kind_field) != kind:
            continue
        if r.get(field) is not None:
            out.append(to_epoch(r[field]))
    return out


def probe(ph, base, now):
    name = ph.get("name") or ph.get("probe")
    kind = ph.get("probe")
    if kind not in ("stale", "unscored", "absent"):
        raise Refused(f"{name}: unknown probe {kind!r}")
    if "file" not in ph:
        raise Refused(f"{name}: no file")
    after = ph.get("after")
    if after is not None and now < to_epoch(after):
        return name, "DORMANT", f"waits until {after}"
    rows = rows_of(base / ph["file"])
    tf = ph.get("time_field", "t")
    min_rows = int(ph.get("min_rows", 1))
    if kind == "absent":
        if not rows:
            return name, "LYSED", f"{ph['file']} missing or empty after {after}"
        return name, "HELD", f"{ph['file']} has {len(rows)} rows"
    if rows is None:
        return name, "DORMANT", f"{ph['file']} does not exist yet"
    if kind == "stale":
        ts = times(rows, tf, ph.get("kind"))
        if len(ts) < min_rows:
            return name, "DORMANT", f"{len(ts)} rows < {min_rows}"
        age_h = (now - max(ts)) / 3600.0
        lim = float(ph["max_age_h"])
        if age_h > lim:
            return name, "LYSED", f"newest row {age_h:.1f} h old > {lim} h - the feed went stale"
        return name, "HELD", f"newest row {age_h:.1f} h old"
    pk, sk = ph.get("pred_kind", "pred"), ph.get("score_kind", "score")
    preds = times(rows, tf, pk)
    if len(preds) < min_rows:
        return name, "DORMANT", f"{len(preds)} {pk} rows < {min_rows}"
    scores = times(rows, ph.get("score_time_field", tf), sk)
    lag = float(ph.get("max_lag_h", 0)) * 3600.0
    due = [t for t in preds if t <= now - lag]
    if not due:
        return name, "HELD", f"{len(preds)} {pk} rows, none due yet"
    if not scores or max(scores) < max(due):
        last = "never" if not scores else f"last score {(now - max(scores)) / 3600.0:.1f} h ago"
        return name, "LYSED", f"{len(due)} {pk} rows due, newest due not scored ({last}) - ledger has rows but no score"
    return name, "HELD", f"{len(due)} due, scored through the newest due row"


def run(guard_path, now):
    g = json.loads(Path(guard_path).read_text(encoding="utf-8"))
    phs = g.get("prophages")
    if not isinstance(phs, list) or not phs:
        raise Refused("guard file has no prophages list")
    base = Path(guard_path).parent
    return [probe(ph, base, now) for ph in phs]


def render(res, now):
    stamp = datetime.fromtimestamp(now, timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
    out = [f"lysogen-guard as of {stamp}: " + ", ".join(f"{s} {sum(1 for r in res if r[1] == s)}"
                                                       for s in ("LYSED", "HELD", "DORMANT"))]
    out += [f"  {s:<7} {n}: {why}" for n, s, why in res]
    return "\n".join(out)


def _selftest():
    ok = True

    def check(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    d = Path(tempfile.mkdtemp())
    now = to_epoch("2026-10-16T12:00:00Z")
    H = 3600.0

    def write(name, rows):
        (d / name).write_text("".join(json.dumps(r) + "\r\n" for r in rows), encoding="utf-8")

    U = {"name": "u", "probe": "unscored", "file": "led.jsonl", "time_field": "t", "max_lag_h": 24}
    S = {"name": "s", "probe": "stale", "file": "bars.jsonl", "time_field": "t", "max_age_h": 3}
    check("missing ledger -> DORMANT", probe(U, d, now)[1] == "DORMANT")
    check("missing ledger with min_rows 0 still DORMANT, not HELD",
          probe(dict(U, min_rows=0), d, now)[1] == "DORMANT")
    write("led.jsonl", [])
    check("empty ledger -> DORMANT", probe(U, d, now)[1] == "DORMANT")
    write("led.jsonl", [{"kind": "pred", "t": now - 2 * H}])
    check("predictions not yet due -> HELD", probe(U, d, now)[1] == "HELD")
    write("led.jsonl", [{"kind": "pred", "t": now - 30 * H}, {"kind": "pred", "t": now - 2 * H}])
    check("due prediction, no score row -> LYSED", probe(U, d, now)[1] == "LYSED")
    write("led.jsonl", [{"kind": "pred", "t": now - 50 * H}, {"kind": "score", "t": now - 49 * H},
                        {"kind": "pred", "t": now - 30 * H}])
    check("score older than newest due prediction -> LYSED", probe(U, d, now)[1] == "LYSED")
    write("led.jsonl", [{"kind": "pred", "t": now - 30 * H}, {"kind": "score", "t": now - 30 * H}])
    check("score at the newest due prediction -> HELD", probe(U, d, now)[1] == "HELD")
    write("bars.jsonl", [{"t": "2026-10-16T08:00:00Z"}, {"t": "2026-10-16T10:30:00Z"}])
    check("feed 1.5 h old (ISO times, CRLF) -> HELD", probe(S, d, now)[1] == "HELD")
    check("same feed 4 h later -> LYSED", probe(S, d, now + 4 * H)[1] == "LYSED")
    check("future 'after' keeps a prophage DORMANT", probe(dict(S, after="2026-10-20"), d, now)[1] == "DORMANT")
    A = {"name": "a", "probe": "absent", "file": "nope.jsonl", "after": "2026-10-15T00:00Z"}
    check("absent file after its date -> LYSED", probe(A, d, now)[1] == "LYSED")
    check("absent probe before its date -> DORMANT", probe(A, d, to_epoch("2026-10-14"))[1] == "DORMANT")
    try:
        probe({"probe": "vibes", "file": "x"}, d, now)
        check("unknown probe refused", False)
    except Refused:
        check("unknown probe refused", True)
    (d / "guard.json").write_text(json.dumps({"prophages": [U, S]}), encoding="utf-8")
    res = run(d / "guard.json", now + 4 * H)
    check("run() reads paths relative to the guard file", [r[1] for r in res] == ["HELD", "LYSED"])
    print("SELFTEST OK" if ok else "SELFTEST FAILED")
    return ok


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("guard", nargs="?", help="guard JSON with a 'prophages' list")
    ap.add_argument("--now", help="ISO or epoch; default is the clock, read once")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return 0 if _selftest() else 1
    if not a.guard:
        ap.error("guard is required")
    try:
        now = to_epoch(a.now) if a.now else time.time()
        res = run(a.guard, now)
    except (Refused, OSError, ValueError, KeyError) as e:
        print(f"REFUSED: {e}")
        return 2
    print(json.dumps([{"name": n, "state": s, "why": w} for n, s, w in res], indent=1) if a.json
          else render(res, now))
    return 1 if any(s == "LYSED" for _, s, _ in res) else 0


if __name__ == "__main__":
    sys.exit(main())
