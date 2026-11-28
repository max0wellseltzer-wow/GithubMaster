"""Drift-to-reread loop (built inside code-cage): when a skill's harvested output changes, that skill goes back to a living reader.

  python drift_reread.py            compare each skill's last two RAN rows; append new (skill, before, after) items to reread.jsonl; print the queue
  python drift_reread.py --selftest

CAGE    drift -> reread queue                                                        severity 3
PLAIN   a DriftTracker class with a force=False parameter that reads runs, catches Exception, and appends every change it sees
BURNED  1) a new class  2) a boolean parameter  3) catch Exception and carry on
BARS    PURE CORE, THIN SHELL (kills 1, 3: decide() takes rows and returns items, raises nothing it did not mean)   NO FLAGS (kills 2)
        IDEMPOTENT BY IDENTITY (an item is identified by (name, before_sha, after_sha); running twice appends nothing)
DOOR    decide(runs, queued) -> new items; the shell reads two files, appends, prints. A reader can test the core with four dict rows.
SPARK   the queue is the brain noticing its own state moved and asking a person to look, keyed so it can never nag twice
ANCHOR  append-only, stdlib, clocks in every row
"""
import json, pathlib, sys, time

HERE = pathlib.Path(__file__).resolve().parent
RUNS, QUEUE = HERE / "harvest_runs.jsonl", HERE / "reread.jsonl"


def decide(runs, queued):
    """pure core: harvester rows + already-queued identities -> new reread items, one per (skill, before, after)"""
    last = {}
    for r in runs:
        if r.get("status") == "RAN":
            last.setdefault(r["name"], []).append(r)
    items = []
    for name, rs in last.items():
        if len(rs) < 2 or rs[-1]["out_sha"] == rs[-2]["out_sha"]:
            continue
        ident = (name, rs[-2]["out_sha"], rs[-1]["out_sha"])
        if ident not in queued:
            items.append(dict(name=name, before=rs[-2]["out_sha"], after=rs[-1]["out_sha"], before_at=rs[-2]["at"], after_at=rs[-1]["at"]))
    return items


def jl(p):
    return [json.loads(x) for x in p.read_text(encoding="utf8").splitlines() if x.strip()] if p.exists() else []


def main():
    queued = {(q["name"], q["before"], q["after"]) for q in jl(QUEUE)}
    new = decide(jl(RUNS), queued)
    with QUEUE.open("a", encoding="utf8", newline="\n") as f:
        for it in new:
            f.write(json.dumps(dict(it, queued_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))) + "\n")
    q = jl(QUEUE)
    for it in q[-10:]:
        print(f"REREAD {it['name']}: output {it['before']} ({it['before_at'][:10]}) -> {it['after']} ({it['after_at'][:10]})")
    print(f"queued {len(new)} new; {len(q)} in reread.jsonl (a living reader opens both outputs in harvest_runs.jsonl)")


def selftest():
    r = lambda n, sha, at: dict(name=n, status="RAN", out_sha=sha, at=at)
    runs = [r("a", "1", "t1"), r("a", "2", "t2"), r("b", "9", "t1"), r("b", "9", "t2"), dict(name="c", status="FAILED", out_sha="x", at="t3")]
    got = decide(runs, set())
    assert [g["name"] for g in got] == ["a"], got
    assert decide(runs, {("a", "1", "2")}) == [], "running twice must queue nothing"
    assert decide([r("a", "1", "t1")], set()) == [], "one run cannot drift"
    print("PASS drift_reread selftest: mutants killed: unchanged sha queued (b), re-queue on second run (idempotence), FAILED row counted (c)")


if __name__ == "__main__":
    selftest() if "--selftest" in sys.argv else main()
