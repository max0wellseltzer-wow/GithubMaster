"""How many arms were tried before this winner? Prints "best of N" beside every winner.

    python tries.py [--file config/ledger.md]       one line a sheet (task): arms tried, runs, the winner
    python tries.py --selftest

Counts every `run` row of ledger.record's L2 log, none left out: an arm is a (model, arm) pair. The winner is the
cheapest arm with a RIGHT verdict (usd must be a number); no RIGHT row means "no winner". Standard library only.
"""

import sys
from pathlib import Path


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
    for item in bad:
        print("  " + item)
    print("ledger.tries FAILED" if bad else "ledger.tries OK")
    return 1 if bad else 0


def main(argv: list) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    path = Path(argv[argv.index("--file") + 1] if "--file" in argv else "config/ledger.md")
    if not path.is_file():
        print(f"no file {path}")
        return 2
    print("\n".join(tries(path.read_text(encoding="utf-8-sig"))))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
