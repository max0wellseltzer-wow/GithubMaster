"""lever_mult.py - what several cost levers add up to, and the ceiling they cannot pass. Levers multiply, they do
not add: each one cuts the same tokens, so a second lever finds less to cut (23-the-80-playbook.md).

    python3 -B lever_mult.py --lever NAME:SAVE:ON[:SOURCE] ... [--target 0.8] [--measured]
    python3 -B lever_mult.py --selftest

SAVE  the fraction a lever saves on the part of the bill it touches (0.30 means 30 percent).
ON    that part's share of the whole bill (0.476 means 47.6 percent).
SOURCE  the file the saving was measured in. Required with --measured; a lever without one is refused.

Prints: the product (the bill left and the cut), the plain sum (what the paper says, which overstates), and the
ceiling, the most any set of non-overlapping parts can cut (the sum of the ON shares). Standard library only.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


def parse(specs: list[str]) -> list[dict]:
    levers = []
    for spec in specs:
        parts = spec.split(":")
        if len(parts) not in (3, 4):
            raise SystemExit(f"REFUSED: --lever takes NAME:SAVE:ON[:SOURCE], got {spec!r}")
        save, on = float(parts[1]), float(parts[2])
        if not (0 <= save <= 1 and 0 <= on <= 1):
            raise SystemExit(f"REFUSED: SAVE and ON must be between 0 and 1: {spec!r}")
        levers.append({"name": parts[0], "save": save, "on": on, "source": parts[3] if len(parts) == 4 else ""})
    return levers


def arithmetic(levers: list[dict], target: float) -> dict:
    left, paper, ceiling = 1.0, 0.0, 0.0
    for lever in levers:
        left *= 1 - lever["save"] * lever["on"]
        paper += lever["save"] * lever["on"]
        ceiling += lever["on"]
    cut = 1 - left
    return {"left": left, "cut": cut, "paper": min(paper, 1.0), "ceiling": min(ceiling, 1.0),
            "target": target, "short": max(0.0, target - cut), "reachable": min(ceiling, 1.0) >= target}


def report(levers: list[dict], target: float, measured: bool) -> list[str]:
    unsourced = [lever["name"] for lever in levers if not (lever["source"] and Path(lever["source"]).is_file())]
    if measured and unsourced:
        raise SystemExit("REFUSED (--measured): no existing SOURCE for: " + ", ".join(unsourced))
    got = arithmetic(levers, target)
    lines = [f"  {lever['name']:<24} saves {lever['save']:.0%} of {lever['on']:.1%} of the bill"
             + (f"  [{lever['source']}]" if lever["source"] else "  [no source]") for lever in levers]
    lines += [f"PRODUCT:  bill left {got['left']:.3f}, cut {got['cut']:.1%} (levers multiply)",
              f"PAPER:    plain sum {got['paper']:.1%} (overstates: the levers share tokens)",
              f"CEILING:  {got['ceiling']:.1%} at most (sum of the parts, if none overlap)"]
    if not got["reachable"]:
        lines.append(f"CANNOT REACH {target:.0%}: the parts cannot be cut by that much with these levers")
    elif got["short"] > 0:
        lines.append(f"SHORT by {got['short']:.1%} of the bill to reach {target:.0%}")
    else:
        lines.append(f"REACHES {target:.0%} on paper (product); measured only if every lever has a SOURCE")
    return lines


def selftest() -> int:
    bad = []
    got = arithmetic(parse(["a:0.3:1.0", "b:0.3:1.0", "c:0.3:1.0"]), 0.8)
    bad += ["product of three 30 percent cuts is not 0.343"] * (abs(got["left"] - 0.343) > 1e-9)
    bad += ["three 30 percent cuts should be short of 80 percent"] * (got["reachable"] and got["short"] <= 0)
    shares = arithmetic(parse(["x:1.0:0.476", "y:1.0:0.35", "z:1.0:0.174"]), 0.8)
    bad += ["shares of 47.6, 35.0 and 17.4 percent should reach a ceiling of 100 percent"] * (abs(shares["ceiling"] - 1.0) > 1e-9)
    try:
        report(parse(["a:0.3:1.0"]), 0.8, measured=True)
        bad.append("a lever with no SOURCE was accepted under --measured")
    except SystemExit:
        pass
    for item in bad:
        print("  " + item)
    print("LEVER MULTIPLIER FAILED" if bad else "LEVER MULTIPLIER OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    ap = argparse.ArgumentParser(description="levers multiply; the ceiling is the sum of their shares")
    ap.add_argument("--lever", action="append", default=[], metavar="NAME:SAVE:ON[:SOURCE]")
    ap.add_argument("--target", type=float, default=0.8, help="the cut asked for, as a fraction (default 0.8)")
    ap.add_argument("--measured", action="store_true", help="refuse any lever with no existing SOURCE file")
    a = ap.parse_args()
    if not a.lever:
        ap.error("give at least one --lever NAME:SAVE:ON")
    print("\n".join(report(parse(a.lever), a.target, a.measured)))
