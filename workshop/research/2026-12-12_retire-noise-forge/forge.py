"""SKETCH (unverified): does retireGHM's "this piece COSTS" list stand above noise?

What it tries: retireGHM lists a piece for taking out when ANY of its leave-one-out rows says COSTS, and benchGHM's
rent() judges each row alone at ODDS_ONE (1 in 20). A piece with k testable rows is then crowned by noise alone
about 1 - 0.95**k of the time. benchGHM's odds() already judges a piece's rows together (stratified dealt_chance)
and calls by Benjamini-Hochberg; this sketch measures both rules on worlds where the answer is known.
Why it matters here: every piece retire lists is a token cost Max is asked to weigh (article 11) and a removal he
is asked to make (article 12). A list driven by noise spends his attention and can take out a piece that helps.
What record it reads: workshop/bench/usage.txt, through benchGHM.rent_sides (read only; nothing is written).
How a later cycle proves it: retire reads odds()'s calls, its selftest keeps the planted and the noise worlds below,
and the next long-sheet series is read by both rules.
ARMED TRIPWIRE: a piece planted to cost +25% on every question must be crowned COSTS by both rules, or every
other line this prints is VOID.
Run: python -B workshop/research/2026-12-12_retire-noise-forge/forge.py   (--selftest: SELFTEST PASS)

Forge kit (fascination-forge skill, brain repo): armed, noise_crowning, burned, KillLog. Standard library only.
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = HERE.parents[3]
sys.path[:0] = [str(ROOT / "workshop" / "bench")]
for brain in (ROOT.parent / "brain", Path("C:/brain")):
    kit = brain / "skill-library" / "fascination-forge" / "scripts"
    if (kit / "forge_kit.py").is_file():
        sys.path.insert(0, str(kit))
        break
import benchGHM as bench  # noqa: E402
from forge_kit import KillLog, armed, burned, noise_crowning  # noqa: E402

bench.ODDS_SHUFFLES = 2000          # p to 1/2000 is enough to tell 0.05 from 0.43; keeps the sketch under ~20 s
ROWS, RUNS, NOISE = 11, 3, 0.10     # reads.fence's testable rows, 3 runs a side, usage.txt's noise (a tenth of the mean)
BURN = [{"name": "Bonferroni per row (alpha/k): one row alone at 3 a side can never reach 0.05/11", "rule": "any-row",
         "alpha": 0.05 / ROWS},
        {"name": "majority of rows COSTS: needs most rows fully parted, blind at 3 a side", "rule": "majority"},
        {"name": "mean delta > 0: a coin flip under noise", "rule": "mean-delta"}]


def world(seed: int, effect: float) -> list[tuple[list[float], list[float]]]:
    """ROWS questions, each with its own base price; the piece multiplies the WITH side by (1 + effect)."""
    rng = random.Random(seed)
    out = []
    for _ in range(ROWS):
        base = rng.uniform(0.2, 1.5)
        noisy = lambda: base * math.exp(rng.gauss(0, NOISE))  # noqa: E731
        out.append(([noisy() * (1 + effect) for _ in range(RUNS)], [noisy() for _ in range(RUNS)]))
    return out


def any_row(strata: list) -> str:
    """retireGHM's rule: rent()'s verdict per row, the piece listed when any row is COSTS."""
    for whole, without in strata:
        saves, costs, deals = bench.dealt_chance([(whole, without)])
        if deals >= 1 / bench.ODDS_ONE and costs <= bench.ODDS_ONE:
            return "COSTS"
    return "QUIET"


def pooled(strata: list) -> str:
    """odds()'s rule for one piece: every row a stratum of one exact test, two-sided at ODDS_RATE."""
    saves, costs, _ = bench.dealt_chance(strata)
    return "COSTS" if min(1.0, 2 * min(saves, costs)) <= bench.ODDS_RATE and costs < saves else "QUIET"


def real_rows() -> list[str]:
    """Both rules on the bench's own record: per piece, how many rows retire's rule crowns and what odds() calls."""
    pieces: dict = {}
    for _, pairs in bench.rent_sides():
        for arm, whole, without in pairs:
            name = arm.partition("@")[0]
            if "(whole preset" not in name:
                pieces.setdefault(name, []).append(([bench.all_cost(r) for r in whole], [bench.all_cost(r) for r in without]))
    called = {line.split("|")[1].strip(): line.split("|")[-2].strip() for line in bench.odds() if line.startswith("| ")
              and "~" not in line.split("|")[1]}
    out = []
    for name, strata in sorted(pieces.items()):
        piece = " + ".join(name.split("~")[1:])
        testable = sum(math.comb(len(a) + len(b), len(a)) >= 20 for a, b in strata)
        crowned = sum(any_row([s]) == "COSTS" for s in strata)
        if crowned:
            chance = 1 - (1 - bench.ODDS_ONE) ** testable
            out.append(f"  {name:<34} retire: COSTS on {crowned} of {testable} testable rows (noise alone: {chance:.0%}) | "
                       f"odds(): {called.get(piece, 'not called')}")
    return out or ["  no piece is crowned by retire's rule"]


def forge() -> tuple[list[str], str]:
    lines, log = [], KillLog()
    for config in ({"rule": "any-row", "alpha": 0.05 / ROWS}, {"rule": "pooled", "alpha": bench.ODDS_RATE}):
        hit = burned(config, BURN)
        lines.append(f"burned check {config['rule']}: " + (f"REFUSED ({hit})" if hit else "LEGAL"))
    fired = {name: armed(lambda rule=rule: rule(world(7, 0.25)), "COSTS") for name, rule in (("any-row", any_row), ("pooled", pooled))}
    lines.append(f"armed tripwire (+25% planted on {ROWS} questions, {RUNS} runs a side): " +
                 ", ".join(f"{n} {'FIRED' if f else 'VOID'}" for n, f in fired.items()))
    meters = {name: noise_crowning(lambda seed, rule=rule: rule(world(1000 + seed, 0.0)), "COSTS", trials=trials)
              for name, rule, trials in (("any-row", any_row, 200), ("pooled", pooled, 120))}
    lines += [f"{name:<8} {meter.line()}" for name, meter in meters.items()]
    lines.append(f"expected for any-row by arithmetic: 1 - 0.95**{ROWS} = {1 - 0.95 ** ROWS:.3f}")
    verdict = log.judge("retire reads odds() instead of rent()", tripwire_fired=all(fired.values()),
                        real=meters["any-row"].status == "BREACHED" and meters["pooled"].status == "CALIBRATED",
                        power=1.0, known=False, net_positive=True,
                        footprint="retireGHM's COSTS list against odds()'s calls on usage.txt (below)")
    lines += ["", "kill log:"] + ["  " + line for line in log.lines()]
    return lines, verdict


def selftest() -> int:
    lines, verdict = forge()
    ok = verdict == "SURVIVOR_TO_FORWARD_TEST" and any("any-row" in l and "BREACHED" in l for l in lines) \
        and any("pooled" in l and "CALIBRATED" in l for l in lines)
    print("\n".join(lines))
    print("SELFTEST PASS" if ok else "SELFTEST FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    found, _ = forge()
    print("\n".join(found + ["", "the bench's own record (usage.txt):"] + real_rows()))
