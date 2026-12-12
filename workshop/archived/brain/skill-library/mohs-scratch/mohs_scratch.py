"""mohs_scratch - order tests by which "scratches" which, the way the Mohs scale orders minerals (backs mohs-scratch).

From a kill matrix (which test killed which mutant / planted bug) test A SCRATCHES test B when A kills every mutant B
kills (B's kill set is a subset of A's). That is a partial order; the tool reports
  DEAD        tests that kill nothing
  TWINS       groups of tests with identical kill sets (same hardness - keep the cheapest)
  SUBSUMED    tests strictly scratched by another (every catch is also caught by a harder test), with the harder one
  MAXIMAL     tests nothing scratches; together they kill everything the suite kills (checked)
  HASSE       the cover edges A > B (no test strictly between) and the longest hardness chain (the Mohs ladder)
Inputs: CSV with the mutant id in the first column and one column per test (1 / 0 / blank = not run, treated as 0),
or JSONL rows {"mutant": ..., "test": ..., "killed": true|false}. Read-only.

    python mohs_scratch.py KILLS.csv [--json]
    python mohs_scratch.py --selftest
Exit 0 report printed, 2 bad arguments.
"""
from __future__ import annotations

import csv
import json
import sys
import tempfile
from pathlib import Path


def read(path) -> dict:
    p = Path(path)
    kills = {}
    if p.suffix.lower() == ".jsonl":
        for ln in p.read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            r = json.loads(ln)
            s = kills.setdefault(str(r["test"]), set())
            if r.get("killed") in (True, 1, "1", "true", "KILLED"):
                s.add(str(r["mutant"]))
        return kills
    with p.open(encoding="utf-8", newline="") as fh:
        rows = list(csv.reader(fh))
    tests = [t.strip() for t in rows[0][1:]]
    for t in tests:
        kills.setdefault(t, set())
    for r in rows[1:]:
        if not r or not r[0].strip():
            continue
        for t, cell in zip(tests, r[1:]):
            if cell.strip() in ("1", "true", "KILLED", "x", "X"):
                kills[t].add(r[0].strip())
    return kills


def order(kills: dict) -> dict:
    tests = sorted(kills)
    dead = [t for t in tests if not kills[t]]
    groups = {}
    for t in tests:
        if kills[t]:
            groups.setdefault(frozenset(kills[t]), []).append(t)
    twins = [sorted(g) for g in groups.values() if len(g) > 1]
    reps = {k: sorted(v)[0] for k, v in groups.items()}
    classes = list(groups)
    stronger = {a: [b for b in classes if a < b] for a in classes}           # strict superset = harder
    subsumed = []
    for k in classes:
        if stronger[k]:
            hard = max(stronger[k], key=len)
            for t in groups[k]:
                subsumed.append((t, reps[hard]))
    maximal = sorted(t for k in classes if not stronger[k] for t in groups[k])
    union_all = set().union(*kills.values()) if kills else set()
    union_max = set().union(*(kills[t] for t in maximal)) if maximal else set()
    hasse = []
    for a in classes:
        for b in classes:
            if b < a and not any(b < c < a for c in classes):
                hasse.append((reps[a], reps[b]))
    best = {}
    for k in sorted(classes, key=len):                        # longest chain, weakest first
        prev = [best[c] for c in classes if c < k and c in best]
        best[k] = (max(prev, key=len) if prev else []) + [reps[k]]
    ladder = max(best.values(), key=len) if best else []
    return {"tests": len(tests), "mutants_killed": len(union_all), "dead": dead, "twins": twins,
            "subsumed": sorted(subsumed), "maximal": maximal, "maximal_cover_ok": union_all == union_max,
            "hasse": sorted(hasse), "ladder": ladder}


def main(argv) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if argv[:1] == ["--selftest"]:
        return 0 if _selftest() else 1
    as_json = "--json" in argv
    args = [a for a in argv if a != "--json"]
    if len(args) != 1 or not Path(args[0]).is_file():
        print(__doc__)
        return 2
    try:
        r = order(read(args[0]))
    except (ValueError, KeyError, OSError, IndexError) as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2
    if as_json:
        print(json.dumps(r, indent=1))
        return 0
    print(f"{r['tests']} tests, {r['mutants_killed']} mutants killed by at least one")
    for t in r["dead"]:
        print(f"DEAD      {t}")
    for g in r["twins"]:
        print(f"TWINS     {', '.join(g)}")
    for t, h in r["subsumed"]:
        print(f"SUBSUMED  {t}  (scratched by {h})")
    print(f"MAXIMAL   {', '.join(r['maximal'])}  ({'cover every kill' if r['maximal_cover_ok'] else 'DO NOT cover every kill'})")
    for a, b in r["hasse"]:
        print(f"HASSE     {a} > {b}")
    print(f"LADDER    {' < '.join(r['ladder'])}")
    return 0


def _selftest() -> bool:
    ok = {}
    kills = {"t_soft": {"m1"}, "t_mid": {"m1", "m2"}, "t_hard": {"m1", "m2", "m3"}, "t_twin": {"m1", "m2"},
             "t_side": {"m4"}, "t_dead": set()}
    r = order(kills)
    ok["a test that kills nothing is DEAD"] = r["dead"] == ["t_dead"]
    ok["identical kill sets are TWINS"] = r["twins"] == [["t_mid", "t_twin"]]
    sub = dict(r["subsumed"])
    ok["strictly weaker tests are SUBSUMED by a harder one"] = (
        sub.get("t_soft") == "t_hard" and sub.get("t_mid") == "t_hard" and "t_hard" not in sub and "t_side" not in sub)
    ok["MAXIMAL tests are the unscratched ones and cover every kill"] = (
        r["maximal"] == ["t_hard", "t_side"] and r["maximal_cover_ok"])
    ok["HASSE keeps only cover edges (no hard > soft shortcut)"] = (
        ("t_hard", "t_mid") in r["hasse"] and ("t_mid", "t_soft") in r["hasse"] and ("t_hard", "t_soft") not in r["hasse"])
    ok["the ladder is the longest chain, weakest first"] = r["ladder"] == ["t_soft", "t_mid", "t_hard"]
    ok["mutants killed counts the union"] = r["mutants_killed"] == 4
    with tempfile.TemporaryDirectory() as td:
        c = Path(td) / "k.csv"
        c.write_text("mutant,t_a,t_b,t_c\nm1,1,1,\nm2,1,0,0\nm3,0,0,1\n", encoding="utf-8")
        rc = order(read(c))
        ok["CSV input (blank = not killed) parses into the same order"] = (
            dict(rc["subsumed"]) == {"t_b": "t_a"} and rc["maximal"] == ["t_a", "t_c"] and read(c)["t_c"] == {"m3"})
        j = Path(td) / "k.jsonl"
        j.write_text("\n".join(json.dumps(x) for x in [
            {"mutant": "m1", "test": "a", "killed": True}, {"mutant": "m1", "test": "b", "killed": True},
            {"mutant": "m2", "test": "a", "killed": True}, {"mutant": "m2", "test": "b", "killed": False}]) + "\n",
            encoding="utf-8")
        ok["JSONL input parses"] = dict(order(read(j))["subsumed"]) == {"b": "a"}
        import contextlib, io
        with contextlib.redirect_stdout(io.StringIO()):
            ok["the CLI prints and exits 0; a missing file exits 2"] = main([str(c)]) == 0 and main([str(c) + "x"]) == 2
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
