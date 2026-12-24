"""piece_costs - which pieces go with dearer or cheaper right answers, from the bench's usage log alone.

    python -B workshop/research/2026-11-29_piece-costs/piece_costs.py             # the two tables of README.md
    python -B workshop/research/2026-11-29_piece-costs/piece_costs.py --top 20    # more rows each
    python -B workshop/research/2026-11-29_piece-costs/piece_costs.py --selftest

No model is called, nothing is written. The steps are README.md's "How": rows with an arm and a RIGHT or WRONG
verdict, grouped per (sheet, model, arm), a row counted once; cost per right = cost / RIGHT; ratio = an arm's cost per
right over bare's in the same sheet and model, the median over its groups; a piece's diff = median ratio of arms
holding it minus that of arms without it, for pieces held by at least 3 arms and missing from at least 3.
Correlation only: arms differ in more than one piece.
"""
import argparse
import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "workshop" / "bench").is_dir())
sys.path.insert(0, str(ROOT / "workshop" / "bench"))
sys.dont_write_bytecode = True
import rowsGHM  # noqa: E402   the log is one file per row (usage.d/)


def ratios(lines) -> dict:
    """Each arm's median ratio of cost per right against bare's."""
    groups = defaultdict(lambda: [0.0, 0, set()])
    for line in lines:
        try:
            row = json.loads(line)
        except ValueError:
            continue
        arm = row.get("arm")
        if not arm or row.get("verdict") not in ("RIGHT", "WRONG"):
            continue
        group = groups[(row.get("sheet"), row.get("model"), arm)]
        key = (row.get("t"), row.get("repo"), row.get("q"))
        if key in group[2]:
            continue
        group[2].add(key)
        group[0] += row.get("cost_list_usd") or 0
        group[1] += row["verdict"] == "RIGHT"
    per_right = {k: v[0] / v[1] for k, v in groups.items() if v[1]}
    out = defaultdict(list)
    for (sheet, model, arm), cost in per_right.items():
        bare = per_right.get((sheet, model, "bare"))
        if arm != "bare" and bare:
            out[arm].append(cost / bare)
    return {arm: statistics.median(v) for arm, v in out.items()}


def held_by_preset(presets: Path) -> dict:
    held = {}
    for path in presets.rglob("*.json"):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(data, dict) and isinstance(data.get("pieces"), list):
            held[data.get("name", path.stem)] = {str(p) for p in data["pieces"]}
    return held


def table(arm_ratio: dict, held: dict) -> list:
    """(diff, piece, arms with it, ratio with, ratio without), dearest first."""
    arms = [a for a in arm_ratio if a in held]
    rows = []
    for piece in set().union(*(held[a] for a in arms)) if arms else ():
        have = [arm_ratio[a] for a in arms if piece in held[a]]
        lack = [arm_ratio[a] for a in arms if piece not in held[a]]
        if len(have) >= 3 and len(lack) >= 3:
            w, wo = statistics.median(have), statistics.median(lack)
            rows.append((w - wo, piece, len(have), w, wo))
    return sorted(rows, reverse=True)


def selftest() -> int:
    lines = []
    for arm, cost in (("bare", 1.0), ("a", 0.5), ("b", 0.5), ("c", 0.5), ("d", 0.9), ("e", 0.9), ("f", 0.9)):
        lines.append(json.dumps({"arm": arm, "sheet": "s", "model": "m", "t": arm, "repo": "r", "q": "q",
                                 "verdict": "RIGHT", "cost_list_usd": cost}))
    lines.append(json.dumps({"arm": "a", "sheet": "s", "model": "m", "t": "a", "repo": "r", "q": "q",
                             "verdict": "RIGHT", "cost_list_usd": 99}))          # the same row again: counted once
    held = {a: {"cheap"} if a in "abc" else {"dear"} for a in "abcdef"}
    got = table(ratios(lines), held)
    problems = []
    if [p for _, p, *_ in got] != ["dear", "cheap"]:
        problems.append(f"order: {got}")
    if got and abs(got[0][0] - 0.4) > 1e-9:
        problems.append(f"dear's diff is not +0.40: {got[0][0]}")
    print("PIECE COSTS OK" if not problems else "PIECE COSTS FAILED: " + "; ".join(problems))
    return 1 if problems else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--top", type=int, default=8)
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()
    if args.selftest:
        return selftest()
    usage = ROOT / "workshop" / "bench" / "usage.txt"
    arm_ratio = ratios(rowsGHM.lines(usage))
    held = held_by_preset(ROOT / "loadout" / "presets")
    rows = table(arm_ratio, held)
    print(f"{len(arm_ratio)} arms have a ratio against bare; {sum(a in held for a in arm_ratio)} have a preset file.")
    print("\n| piece | arms with it | ratio with | ratio without | diff |\n|---|---|---|---|---|")
    for title, part in (("Dearest", rows[:args.top]), ("Cheapest", sorted(rows)[:args.top])):
        print(f"| **{title}** | | | | |")
        for diff, piece, n, w, wo in part:
            print(f"| {piece[:60]} | {n} | {w:.2f} | {wo:.2f} | {diff:+.2f} |")
    return 0


if __name__ == "__main__":
    sys.exit(main())
