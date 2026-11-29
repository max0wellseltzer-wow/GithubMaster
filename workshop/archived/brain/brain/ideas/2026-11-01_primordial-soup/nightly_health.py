"""Nightly health loop (built inside code-cage): every calendar day of the bus's span gets one named state, appended once.

  python nightly_health.py            append the days not yet in nightly_health.jsonl; print the last 10 and the counts
  python nightly_health.py --selftest

CAGE    nightly health from shared/bus.chain.jsonl                                severity 3
PLAIN   loop the rows into a dict per day, then loop the days with if/elif on ok/failed/none, with a dry_run flag parameter
BURNED  1) two passes (collect, then classify)  2) if/elif ladder per status  3) a boolean parameter to include dry runs
BARS    ONE WALK (kills 1)   TABLE NOT TREE (kills 2)   ILLEGAL STATES UNREPRESENTABLE (kills 3: a day's state is one of four names from a table, never a flag)
DOOR    one walk over the rows fills a per-day pair (ok_count, failed_count); the day's state is STATE[(ok>0, failed>0)]; days with
        no row at all are enumerated from the span, so SILENT is a state like the others, not a missing key
SPARK   the four states are the whole vocabulary GT536 asked the bus for; a reader sees in one table what a night can be
ANCHOR  append-only, idempotent by identity (a day is written once), tz-aware UTC dates, stdlib only
"""
import datetime as dt, json, pathlib, sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BUS, OUT = ROOT / "shared/bus.chain.jsonl", HERE / "nightly_health.jsonl"
STATE = {(False, False): "SILENT", (True, False): "CLEAN", (True, True): "PARTIAL", (False, True): "FAILED"}


def days_from(rows):
    """pure core: bus rows -> [(day, state, ok, failed)] for every day of the span, in one walk over the rows"""
    tally = {}
    for r in rows:
        p = r.get("body", {}).get("payload", {})
        if r.get("body", {}).get("source") == "nightly" and "step" in p and not p.get("dry_run"):
            d = p["at"][:10]
            ok, failed = tally.get(d, (0, 0))
            tally[d] = (ok + (p.get("exit") == 0), failed + (p.get("exit") != 0))
    if not tally:
        return []
    first, last = min(tally), max(tally)
    a, b = dt.date.fromisoformat(first), dt.date.fromisoformat(last)
    out = []
    for i in range((b - a).days + 1):
        d = (a + dt.timedelta(days=i)).isoformat()
        ok, failed = tally.get(d, (0, 0))
        out.append((d, STATE[(ok > 0, failed > 0)], ok, failed))
    return out


def main():
    rows = [json.loads(l) for l in BUS.read_text(encoding="utf8").splitlines() if l.strip()]
    have = {json.loads(l)["day"] for l in OUT.read_text(encoding="utf8").splitlines() if l.strip()} if OUT.exists() else set()
    new = [x for x in days_from(rows) if x[0] not in have]
    with OUT.open("a", encoding="utf8", newline="\n") as f:
        for d, s, ok, failed in new:
            f.write(json.dumps(dict(day=d, state=s, ok=ok, failed=failed, written=dt.datetime.now(dt.UTC).isoformat(timespec="seconds"))) + "\n")
    allrows = [json.loads(l) for l in OUT.read_text(encoding="utf8").splitlines() if l.strip()]
    counts = {}
    for r in allrows:
        counts[r["state"]] = counts.get(r["state"], 0) + 1
    for r in allrows[-10:]:
        print(f"{r['day']}  {r['state']:<8} ok {r['ok']:>2} failed {r['failed']}")
    print(f"appended {len(new)}; {len(allrows)} days: {counts}")


def selftest():
    mk = lambda d, ex: {"body": {"source": "nightly", "payload": {"at": d + "T01:00:00+00:00", "step": "x", "exit": ex}}}
    rows = [mk("2026-01-01", 0), mk("2026-01-01", 1), mk("2026-01-03", 0), mk("2026-01-04", 1), {"body": {"source": "factory", "payload": {}}}]
    got = days_from(rows)
    assert [x[:2] for x in got] == [("2026-01-01", "PARTIAL"), ("2026-01-02", "SILENT"), ("2026-01-03", "CLEAN"), ("2026-01-04", "FAILED")], got
    assert days_from([]) == []
    dry = dict(mk("2026-01-05", 0)); dry["body"]["payload"]["dry_run"] = True
    assert days_from([dry]) == [], "a dry run must not count as a night"
    assert set(STATE.values()) == {"SILENT", "CLEAN", "PARTIAL", "FAILED"} and len(STATE) == 4, "exactly four states"
    print("PASS nightly_health selftest: mutants killed: PARTIAL<->CLEAN swap (row 1), missing-day enumeration (SILENT), dry_run counted (row 3)")


if __name__ == "__main__":
    selftest() if "--selftest" in sys.argv else main()
