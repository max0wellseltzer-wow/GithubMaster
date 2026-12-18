"""How many arms were tried before this winner? Prints "best of N" beside every winner.

    python tries.py [--file config/ledger.md]       one line a sheet (task): arms tried, runs, the winner
    python tries.py --selftest

Counts every `run` row of ledger.record's L2 log, none left out: an arm is a (model, arm) pair. The winner is the
cheapest arm with a RIGHT verdict (usd must be a number); no RIGHT row means "no winner". Standard library only.
    python tries.py --kind KIND [--file config/tries.jsonl]   held/total for the kind and the 2 nearest (rows {"kind","held"})
Carries the per-kind held rate from ledger.actuary (folded 2026-12-18).
"""

import difflib
import json
import sys
from pathlib import Path


def rates(lines: list, kind: str) -> list:
    """[(kind, held, total)] for `kind`, then the two nearest kinds, from {"kind", "held"} JSON lines."""
    tally: dict = {}
    for text in lines:
        try:
            row = json.loads(text)
            slot = tally.setdefault(str(row["kind"]), [0, 0])
            slot[0] += bool(row["held"])
            slot[1] += 1
        except (ValueError, KeyError, TypeError):
            continue
    near = difflib.get_close_matches(kind, [k for k in tally if k != kind], n=2, cutoff=0.0)
    return [(k, *tally[k]) for k in [kind, *near] if k in tally]


def tries(text: str) -> list:
    sheets, on = {}, False
    for line in text.splitlines():
        if line.startswith("## "):
            on = line.startswith("## L2")
            continue
        f = line.split("|", 8)
        if on and len(f) == 9 and f[1] == "run":
            sheets.setdefault(f[2], []).append(f)
    out = []
    for task, rows in sorted(sheets.items()):
        arms = {(r[3], r[4]) for r in rows}
        wins = []
        for r in rows:
            try:
                wins += [(float(r[6]), r[4], r[3])] if r[5] == "RIGHT" else []
            except ValueError:
                pass
        said = f"{min(wins)[1]} ({min(wins)[2]}) at ${min(wins)[0]:g}, best of {len(arms)}" if wins else "no winner"
        out.append(f"{task}: {len(arms)} arms, {len(rows)} runs: {said}")
    return out


def selftest() -> int:
    log = ("## L2 log (x)\nd|run|t1|m|a|RIGHT|0.5||\nd|run|t1|m|b|RIGHT|0.3||\nd|run|t1|m|c|WRONG|0.1||\nd|run|t1|m|b|RIGHT|0.35||\n"
           "d|decide|t1|m|b|keep|||why\nd|run|t2|m|a|WRONG|0.2||\n")
    out = tries(log)
    bad = ["t1 not counted as 3 arms, 4 runs"] * ("3 arms, 4 runs" not in out[0])
    bad += ["winner not the cheapest RIGHT with best of 3"] * ("b (m) at $0.3, best of 3" not in out[0])
    bad += ["t2 should have no winner"] * ("no winner" not in out[1])
    bad += ["a decision row was counted as a run"] * (len(out) != 2)
    bad += ["silent case: empty ledger gave lines"] * bool(tries(""))
    rows = [json.dumps({"kind": "perf", "held": i % 4 != 0}) for i in range(20)] + [json.dumps({"kind": "perf-ci", "held": False})] * 3
    got = rates(rows + ["garbage", '{"kind": "perf"}'], "perf")
    bad += [f"kind rate {got}"] * (got[0] != ("perf", 15, 20) or len(got) != 2 or got[1] != ("perf-ci", 0, 3))
    bad += ["unknown kind has a rate"] * (rates(rows, "nope")[0][0] == "nope")
    for item in bad:
        print("  " + item)
    print("ledger.tries FAILED" if bad else "ledger.tries OK")
    return 1 if bad else 0


def main(argv: list) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    if argv[:1] == ["--kind"] and len(argv) > 1:
        try:
            lines = Path(argv[argv.index("--file") + 1] if "--file" in argv else "config/tries.jsonl").read_text(encoding="utf-8").splitlines()
        except OSError as err:
            print(f"no tries: {err}")
            return 2
        got = rates(lines, argv[1])
        print(f"{argv[1]}: no rows" if not got or got[0][0] != argv[1] else "", end="\n" if not got or got[0][0] != argv[1] else "")
        for k, held, total in got:
            print(f"{k}: {held}/{total} held ({100 * held // total}%)" + ("  thin: under 20 rows" if total < 20 else ""))
        return 0
    path = Path(argv[argv.index("--file") + 1] if "--file" in argv else "config/ledger.md")
    if not path.is_file():
        print(f"no file {path}")
        return 2
    print("\n".join(tries(path.read_text(encoding="utf-8-sig"))))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
