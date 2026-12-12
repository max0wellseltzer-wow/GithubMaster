"""db-replication-ledger: are the copies of a keyed truth store consistent with the primary?

Each file is JSONL; every row has a key field, an integer version field and a timestamp field (epoch or ISO).
A file may hold several versions of a key (a log); the highest version is the current one.

python replica_ledger.py PRIMARY.jsonl REPLICA.jsonl ... [--key id] [--version v] [--ts ts]
                         [--max-lag-versions 0] [--max-lag-seconds 3600] [--quorum KEY] [--json]
python replica_ledger.py --selftest

Per replica, per key:  SAME, LAGGING (behind by n versions; lag seconds = primary's ts of its current version minus
the replica's ts), CONFLICT (same version, different payload), AHEAD (replica holds a version the primary never had
- a write went to the wrong place), MISSING, ORPHAN (key the primary does not have).
SELF-CONFLICT: one file holds two different payloads for the same (key, version).
Replica verdict: DIVERGED (any CONFLICT / AHEAD / ORPHAN / SELF-CONFLICT), STALE (a MISSING key, or the worst lag
exceeds BOTH --max-lag-versions and --max-lag-seconds), else FRESH.
--quorum KEY: the payload held by a majority of all copies for that key's newest version, or NO-QUORUM.
"""
import argparse, json, sys, tempfile
from datetime import datetime, timezone
from pathlib import Path


def ts_of(v):
    if v is None:
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        d = datetime.fromisoformat(str(v).replace("Z", "+00:00"))
        return (d if d.tzinfo else d.replace(tzinfo=timezone.utc)).timestamp()


def payload(row, key, ver, ts):
    return json.dumps({k: v for k, v in row.items() if k not in (ver, ts)}, sort_keys=True)


def load(rows, key="id", ver="v", ts="ts"):
    cur, selfc = {}, []
    seen = {}
    for r in rows:
        k, v = str(r[key]), int(r[ver])
        p = payload(r, key, ver, ts)
        if (k, v) in seen and seen[(k, v)] != p:
            selfc.append((k, v))
        seen[(k, v)] = p
        if k not in cur or v >= cur[k][0]:
            cur[k] = (v, p, ts_of(r.get(ts)))
    return cur, selfc, seen


def compare(primary, replica, max_lag_versions=0, max_lag_seconds=3600.0):
    P, pself, pall = primary
    R, rself, _ = replica
    rows = []
    for k in sorted(set(P) | set(R)):
        if k not in R:
            rows.append((k, "MISSING", None))
            continue
        if k not in P:
            rows.append((k, "ORPHAN", None))
            continue
        (pv, pp, pt), (rv, rp, rt) = P[k], R[k]
        if rv == pv:
            rows.append((k, "SAME" if rp == pp else "CONFLICT", None))
        elif rv > pv:
            # Version order decides: only a replica version ABOVE the primary's is AHEAD. A lower version is behind
            # (LAGGING) even when the primary file is a snapshot that no longer carries that old version (the
            # 2026-10-24 survey saw a v1 replica called AHEAD of a v2 primary for exactly that reason).
            rows.append((k, "AHEAD", f"replica v{rv}, primary v{pv}"))
        elif (k, rv) in pall and pall[(k, rv)] != rp:
            rows.append((k, "CONFLICT", f"v{rv} payload differs"))
        else:
            lag_s = (pt - rt) if pt is not None and rt is not None else None
            rows.append((k, "LAGGING", {"versions": pv - rv, "seconds": lag_s}))
    st = {s for _, s, _ in rows}
    lags = [d for _, s, d in rows if s == "LAGGING"]
    worst_v = max((d["versions"] for d in lags), default=0)
    worst_s = max((d["seconds"] or 0 for d in lags), default=0)
    if st & {"CONFLICT", "AHEAD", "ORPHAN"} or rself:
        verdict = "DIVERGED"
    elif (worst_v > max_lag_versions and worst_s > max_lag_seconds) or "MISSING" in st:
        verdict = "STALE"
    else:
        verdict = "FRESH"
    return {"rows": rows, "self_conflicts": rself, "worst_lag_versions": worst_v, "worst_lag_seconds": worst_s,
            "verdict": verdict}


def quorum(copies, key):
    votes = {}
    for cur, _, _ in copies:
        if key in cur:
            v, p, _ = cur[key]
            votes[(v, p)] = votes.get((v, p), 0) + 1
    if not votes:
        return "NO-QUORUM", None
    best = max(votes.items(), key=lambda x: (x[1], x[0][0]))
    return ("QUORUM" if best[1] * 2 > len(copies) else "NO-QUORUM"), {"version": best[0][0], "payload": json.loads(best[0][1]),
                                                                     "votes": best[1], "copies": len(copies)}


def read(p):
    return [json.loads(x) for x in Path(p).read_text(encoding="utf-8").splitlines() if x.strip()]


def _selftest():
    ok = True

    def ck(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    prim = [{"id": "a", "v": 1, "ts": 0, "x": 1}, {"id": "a", "v": 2, "ts": 7200, "x": 2},
            {"id": "b", "v": 1, "ts": 0, "x": 5}, {"id": "c", "v": 1, "ts": 0, "x": 9}]
    P = load(prim)
    ck("identical copy is FRESH", compare(P, load(prim))["verdict"] == "FRESH")
    lag = compare(P, load(prim[:1] + prim[2:]))
    r = {k: (s, d) for k, s, d in lag["rows"]}
    ck("replica with old version of a is LAGGING by 1 version, 7200 s", r["a"][0] == "LAGGING" and r["a"][1] == {"versions": 1, "seconds": 7200})
    ck("2 h lag beyond 1 h policy is STALE", lag["verdict"] == "STALE")
    ck("same lag within a 3 h policy is FRESH", compare(P, load(prim[:1] + prim[2:]), 0, 3 * 3600)["verdict"] == "FRESH")
    conf = prim[:3] + [{"id": "c", "v": 1, "ts": 0, "x": 999}]
    ck("same version different payload is CONFLICT -> DIVERGED", compare(P, load(conf))["verdict"] == "DIVERGED")
    ahead = prim + [{"id": "b", "v": 2, "ts": 10, "x": 6}]
    ck("replica-only version is AHEAD", ("b", "AHEAD") in [(k, s) for k, s, _ in compare(P, load(ahead))["rows"]])
    snap = load([{"id": "a", "v": 2, "ts": 7200, "x": 2}, {"id": "b", "v": 1, "ts": 0, "x": 5}])   # primary keeps only v2
    behind = compare(snap, load([{"id": "a", "v": 1, "ts": 0, "x": 1}, {"id": "b", "v": 1, "ts": 0, "x": 5}]))
    rb = {k: (s, d) for k, s, d in behind["rows"]}
    ck("survey 2026-10-24: replica v1 behind a snapshot primary v2 is LAGGING (1 version, 7200 s), not AHEAD",
       rb["a"][0] == "LAGGING" and rb["a"][1] == {"versions": 1, "seconds": 7200} and behind["verdict"] == "STALE")
    ck("missing key is reported", ("c", "MISSING") in [(k, s) for k, s, _ in compare(P, load(prim[:3]))["rows"]])
    sc = prim + [{"id": "b", "v": 1, "ts": 1, "x": 6}]
    ck("two payloads for one (key, version) in a file is SELF-CONFLICT", compare(P, load(sc))["self_conflicts"] == [("b", 1)])
    q = quorum([P, load(prim), load(conf)], "c")
    ck("2 of 3 copies agree -> QUORUM on x=9", q[0] == "QUORUM" and q[1]["payload"]["x"] == 9)
    ck("ISO timestamps", ts_of("1970-01-01T01:00:00Z") == 3600.0)
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "p.jsonl"
        p.write_text("\r\n".join(json.dumps(x) for x in prim) + "\r\n", encoding="utf-8")
        ck("CRLF jsonl reads", len(read(p)) == 4)
    return ok


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*")
    ap.add_argument("--key", default="id")
    ap.add_argument("--version", default="v")
    ap.add_argument("--ts", default="ts")
    ap.add_argument("--max-lag-versions", type=int, default=0)
    ap.add_argument("--max-lag-seconds", type=float, default=3600.0)
    ap.add_argument("--quorum")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return 0 if _selftest() else 1
    if len(a.files) < 2:
        ap.error("give PRIMARY and at least one REPLICA")
    copies = [load(read(f), a.key, a.version, a.ts) for f in a.files]
    worst = 0
    out = {}
    for f, c in zip(a.files[1:], copies[1:]):
        r = compare(copies[0], c, a.max_lag_versions, a.max_lag_seconds)
        out[f] = r
        worst = max(worst, {"FRESH": 0, "STALE": 1, "DIVERGED": 2}[r["verdict"]])
        if not a.json:
            print(f"{f}: {r['verdict']} (worst lag {r['worst_lag_versions']} versions, {r['worst_lag_seconds']} s)")
            for k, s, d in r["rows"]:
                if s != "SAME":
                    print(f"   {s:<9} {k} {d if d else ''}")
            for k, v in r["self_conflicts"]:
                print(f"   SELF-CONFLICT {k} v{v}")
    if copies[0][1] and not a.json:
        print(f"primary itself has SELF-CONFLICT rows: {copies[0][1]}")
    if a.quorum:
        q = quorum(copies, a.quorum)
        out["quorum"] = q
        if not a.json:
            print(f"quorum for {a.quorum}: {q[0]} {q[1]}")
    if a.json:
        print(json.dumps(out, indent=1, default=str))
    return worst


if __name__ == "__main__":
    sys.exit(main())
