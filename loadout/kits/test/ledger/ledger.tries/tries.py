"""How many arms were tried before this winner? Prints "best of N" beside every winner.

    python tries.py [--file config/ledger.md]       one line a sheet (task): arms tried, runs, the winner
    python tries.py --selftest

Counts every `run` row of ledger.record's L2 log, none left out: an arm is a (model, arm) pair. The winner is the arm that
was right most surely, (right + 1) / (runs + 2), so 9 of 10 beats a lucky 1 of 1; among equals the one with the lowest
median cost of all its runs. (Until 2026-12-24 the cheapest single RIGHT run won, also for an arm wrong twice.) An arm
with no RIGHT run or no cost that is a number cannot win; with none left it says "no winner". Standard library only.
    python tries.py --kind KIND [--file config/tries.jsonl]   held/total for the kind and the 2 nearest (rows {"kind","held"})
Carries the per-kind held rate from ledger.actuary (folded 2026-12-18).
"""

import difflib
import json
import statistics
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
        arms: dict = {}
        for r in rows:
            arm = arms.setdefault((r[3], r[4]), {"runs": 0, "right": 0, "usd": []})
            arm["runs"] += 1
            arm["right"] += r[5] == "RIGHT"
            try:
                arm["usd"] += [float(r[6])]
            except ValueError:
                pass
        wins = sorted((-(a["right"] + 1) / (a["runs"] + 2), statistics.median(a["usd"]), arm, model, a)
                      for (model, arm), a in arms.items() if a["right"] and a["usd"])
        said = "no winner"
        if wins:
            _, usd, arm, model, a = wins[0]
            said = (f"{arm} ({model}) right {a['right']} of {a['runs']} at ${usd:g} median, best of {len(arms)}"
                    + ("; thin: under 3 runs" if a["runs"] < 3 else ""))
        out.append(f"{task}: {len(arms)} arms, {len(rows)} runs: {said}")
    return out


def selftest() -> int:
    log = ("## L2 log (x)\nd|run|t1|m|a|RIGHT|0.5||\nd|run|t1|m|b|RIGHT|0.3||\nd|run|t1|m|c|WRONG|0.1||\nd|run|t1|m|b|RIGHT|0.35||\n"
           "d|decide|t1|m|b|keep|||why\nd|run|t2|m|a|WRONG|0.2||\n")
    out = tries(log)
    bad = ["t1 not counted as 3 arms, 4 runs"] * ("3 arms, 4 runs" not in out[0])
    bad += [f"winner not the surest arm with best of 3: {out[0]}"] * ("b (m) right 2 of 2 at $0.325 median, best of 3" not in out[0])
    row = lambda arm, verdict, usd: f"d|run|t|m|{arm}|{verdict}|{usd}||\n"  # noqa: E731
    lucky = "## L2 log (x)\n" + row("steady", "RIGHT", 0.05) * 2 + row("lucky", "WRONG", 0.02) * 2 + row("lucky", "RIGHT", 0.02)
    bad += [f"an arm wrong twice and right once beat one right twice: {tries(lucky)}"] * ("steady (m) right 2 of 2" not in tries(lucky)[0])
    once = "## L2 log (x)\n" + row("ten", "RIGHT", 0.05) * 9 + row("ten", "WRONG", 0.05) + row("one", "RIGHT", 0.01)
    bad += [f"one lucky run beat 9 of 10: {tries(once)}"] * ("ten (m) right 9 of 10" not in tries(once)[0])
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
