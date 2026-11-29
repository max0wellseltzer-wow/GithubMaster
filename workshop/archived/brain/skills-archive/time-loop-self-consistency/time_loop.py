"""time-loop-self-consistency: does re-running the frozen signal regenerate the predictions already logged?

Compares a forward ledger's logged predictions (rows {"kind":"pred","signal","asof","target","value"}, the
forward-score format) against a regenerated file produced by re-running the frozen code on today's data.
Each logged key is MATCH, DRIFT (value changed) or MISSING (not regenerated); a regenerated key at or before the
newest logged asof with no logged row is UNLOGGED (a hole in the log). Keys after the newest logged asof are FUTURE
and ignored. Drift is split by age: drift only in the newest --recent asofs reads as a feed revising recent bars;
drift in older asofs reads as code or data drift. With --code and --code-hash the frozen code file is re-hashed
(CRLF-insensitive) and a mismatch is reported as CODE CHANGED.
Read-only. Exit 0 consistent, 1 inconsistent, 2 refused (duplicate key, nothing to compare, bad input).
"""
import argparse
import hashlib
import json
import sys
import tempfile
from pathlib import Path


class Refused(ValueError):
    pass


def read_jsonl(path):
    rows = []
    for n, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError as e:
            raise Refused(f"{path}:{n} not JSON ({e})")
    return rows


def preds(rows, signal=None, kind="pred"):
    """{(signal, asof, target): value}. A row with no 'kind' counts as a prediction. Duplicate keys refuse."""
    out = {}
    for r in rows:
        if r.get("kind", kind) != kind:
            continue
        if signal is not None and str(r.get("signal")) != signal:
            continue
        k = (str(r.get("signal")), r.get("asof"), str(r.get("target")))
        if k in out:
            raise Refused(f"duplicate prediction {k}")
        out[k] = r.get("value")
    return out


def _order(x):
    try:
        return (0, float(x), "")
    except (TypeError, ValueError):
        return (1, 0.0, str(x))


def _num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def same(a, b, tol):
    if _num(a) and _num(b):
        return abs(a - b) <= tol
    return a == b


def file_hash(path):
    data = Path(path).read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def compare(logged, regen, tol=1e-9, recent=3, code_ok=None):
    if not logged:
        raise Refused("no logged predictions to compare")
    asofs = sorted({k[1] for k in logged}, key=_order)
    newest = asofs[-1]
    recent_set = set(map(repr, asofs[-recent:])) if recent > 0 else set()
    rows = []
    for k in sorted(logged, key=lambda k: (k[0], _order(k[1]), k[2])):
        if k not in regen:
            st = "MISSING"
        elif same(logged[k], regen[k], tol):
            st = "MATCH"
        else:
            st = "DRIFT"
        rows.append({"key": list(k), "status": st, "logged": logged[k], "regen": regen.get(k),
                     "recent": repr(k[1]) in recent_set})
    future = 0
    for k in regen:
        if k in logged:
            continue
        if _order(k[1]) <= _order(newest):
            rows.append({"key": list(k), "status": "UNLOGGED", "logged": None, "regen": regen[k],
                         "recent": repr(k[1]) in recent_set})
        else:
            future += 1
    count = {s: sum(1 for r in rows if r["status"] == s) for s in ("MATCH", "DRIFT", "MISSING", "UNLOGGED")}
    drift_recent = sum(1 for r in rows if r["status"] == "DRIFT" and r["recent"])
    drift_old = count["DRIFT"] - drift_recent
    if code_ok is False:
        verdict = "CODE CHANGED"
    elif drift_old:
        verdict = "CODE-OR-DATA DRIFT"
    elif drift_recent:
        verdict = "FEED-REVISION SUSPECTED"
    elif count["MISSING"] or count["UNLOGGED"]:
        verdict = "INCOMPLETE"
    else:
        verdict = "SELF-CONSISTENT"
    return {"verdict": verdict, "counts": count, "drift_recent": drift_recent, "drift_old": drift_old,
            "future_ignored": future, "newest_asof": newest, "recent_asofs": asofs[-recent:] if recent > 0 else [],
            "code_ok": code_ok, "rows": rows}


def render(rep, show=20):
    c = rep["counts"]
    out = [f"time-loop: {rep['verdict']}",
           f"  match {c['MATCH']}  drift {c['DRIFT']} (recent {rep['drift_recent']}, older {rep['drift_old']})"
           f"  missing {c['MISSING']}  unlogged {c['UNLOGGED']}  future-ignored {rep['future_ignored']}",
           f"  recent asofs = newest {len(rep['recent_asofs'])}: {rep['recent_asofs']}"]
    if rep["code_ok"] is not None:
        out.append(f"  frozen code hash {'matches' if rep['code_ok'] else 'DOES NOT MATCH'} the registered hash")
    bad = [r for r in rep["rows"] if r["status"] != "MATCH"]
    for r in bad[:show]:
        out.append(f"  {r['status']:<8} {r['key']}  logged={r['logged']!r} regen={r['regen']!r}")
    if len(bad) > show:
        out.append(f"  ... {len(bad) - show} more")
    return "\n".join(out)


def run(ledger, regen, signal=None, tol=1e-9, recent=3, code=None, code_hash=None, kind="pred"):
    code_ok = None
    if code or code_hash:
        if not (code and code_hash):
            raise Refused("--code and --code-hash go together")
        code_ok = file_hash(code) == code_hash.split(":", 1)[-1].lower()
    return compare(preds(read_jsonl(ledger), signal, kind), preds(read_jsonl(regen), signal, kind),
                   tol, recent, code_ok)


def exit_code(rep):
    return 0 if rep["verdict"] == "SELF-CONSISTENT" else 1


def _selftest():
    ok = True

    def check(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    def P(asof, v, target="BTC", sig="s"):
        return {"kind": "pred", "signal": sig, "asof": asof, "target": target, "value": v}

    base = [P(t, 0.1 * t) for t in range(1, 8)]
    L = preds(base)
    check("identical regen is SELF-CONSISTENT", compare(L, preds(base))["verdict"] == "SELF-CONSISTENT")
    r = compare(L, preds([P(t, 0.1 * t + (0.5 if t == 7 else 0)) for t in range(1, 8)]), recent=2)
    check("drift only in newest asof -> FEED-REVISION SUSPECTED",
          r["verdict"] == "FEED-REVISION SUSPECTED" and r["drift_recent"] == 1)
    r = compare(L, preds([P(t, 0.1 * t + (0.5 if t == 2 else 0)) for t in range(1, 8)]), recent=2)
    check("drift in an old asof -> CODE-OR-DATA DRIFT", r["verdict"] == "CODE-OR-DATA DRIFT" and r["drift_old"] == 1)
    r = compare(L, preds(base[:-1]))
    check("logged but not regenerated -> MISSING", r["counts"]["MISSING"] == 1 and r["verdict"] == "INCOMPLETE")
    r = compare(preds([P(1, 1.0), P(3, 3.0)]), preds([P(1, 1.0), P(2, 2.0), P(3, 3.0), P(9, 9.0)]))
    check("hole in the log -> UNLOGGED, later asof -> future ignored",
          r["counts"]["UNLOGGED"] == 1 and r["future_ignored"] == 1)
    check("tolerance: 1e-12 matches, 1e-6 drifts",
          compare(preds([P(1, 1.0)]), preds([P(1, 1.0 + 1e-12)]))["verdict"] == "SELF-CONSISTENT"
          and compare(preds([P(1, 1.0)]), preds([P(1, 1.0 + 1e-6)]))["counts"]["DRIFT"] == 1)
    check("non-numeric values compared exactly",
          compare(preds([P(1, "up")]), preds([P(1, "down")]))["counts"]["DRIFT"] == 1)
    try:
        preds([P(1, 1.0), P(1, 2.0)])
        check("duplicate key refused", False)
    except Refused:
        check("duplicate key refused", True)
    try:
        compare({}, preds(base))
        check("empty ledger refused", False)
    except Refused:
        check("empty ledger refused", True)
    check("ISO asofs ordered so the newest is recent",
          compare(preds([P("2026-10-15T00:00Z", 1), P("2026-10-16T00:00Z", 2)]),
                  preds([P("2026-10-15T00:00Z", 1), P("2026-10-16T00:00Z", 3)]), recent=1)["drift_recent"] == 1)
    check("numeric asofs ordered as numbers (10 is newer than 9)",
          compare(preds([P(9, 1), P(10, 2)]), preds([P(9, 1), P(10, 3)]), recent=1)["drift_recent"] == 1)
    d = Path(tempfile.mkdtemp())
    (d / "code.py").write_bytes(b"x = 1\r\ny = 2\r\n")
    h = hashlib.sha256(b"x = 1\ny = 2\n").hexdigest()
    (d / "led.jsonl").write_text("\n".join(json.dumps(x) for x in base + [{"kind": "register", "signal": "s"}]),
                                 encoding="utf-8")
    (d / "regen.jsonl").write_text("\n".join(json.dumps(x) for x in base), encoding="utf-8")
    r = run(d / "led.jsonl", d / "regen.jsonl", code=d / "code.py", code_hash="sha256:" + h)
    check("CRLF-insensitive code hash matches; non-pred rows skipped", r["verdict"] == "SELF-CONSISTENT")
    r = run(d / "led.jsonl", d / "regen.jsonl", code=d / "code.py", code_hash="0" * 64)
    check("code hash mismatch -> CODE CHANGED, exit 1", r["verdict"] == "CODE CHANGED" and exit_code(r) == 1)
    print("SELFTEST OK" if ok else "SELFTEST FAILED")
    return ok


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("ledger", nargs="?")
    ap.add_argument("regen", nargs="?", help="JSONL of predictions regenerated by re-running the frozen code")
    ap.add_argument("--signal")
    ap.add_argument("--kind", default="pred")
    ap.add_argument("--tol", type=float, default=1e-9)
    ap.add_argument("--recent", type=int, default=3, help="newest N asofs counted as recent (feed-revision zone)")
    ap.add_argument("--code")
    ap.add_argument("--code-hash")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return 0 if _selftest() else 1
    if not (a.ledger and a.regen):
        ap.error("ledger and regen are required")
    try:
        rep = run(a.ledger, a.regen, a.signal, a.tol, a.recent, a.code, a.code_hash, a.kind)
    except (Refused, OSError) as e:
        print(f"REFUSED: {e}")
        return 2
    print(json.dumps(rep, indent=1, default=str) if a.json else render(rep))
    return exit_code(rep)


if __name__ == "__main__":
    sys.exit(main())
