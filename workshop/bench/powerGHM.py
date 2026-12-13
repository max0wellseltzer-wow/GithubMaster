"""power - how many questions a proof needs before it is paid for.

    python -B workshop/bench/powerGHM.py                      # the table for five plausible differences
    python -B workshop/bench/powerGHM.py --usd 0.05           # the same, with the price of one session
    python -B workshop/bench/powerGHM.py --selftest

Given a guessed share of RIGHT for arm A and for arm B (say 90% and 75%), it asks how many questions the sheet
needs for benchGHM's paired test to call a WIN at its ALPHA with 80% chance. It uses the test as the bench runs it:
one run a question and an arm, a question parts the arms when their answers differ, and the exact sign test over
the parted questions (`benchGHM.sign_test`, and `benchGHM.ALPHA`). Found by simulation with a fixed seed (27), so
the table is the same on every run. Each row is the smallest question count (searched by bisection) at which the
simulated share of WIN verdicts reaches 80%.

Two models of how the questions differ, because the real sheet is one of them or in between (no sheet has been run
against a pair of arms yet, so the parted share is not known):
  - independent: each question is answered right by A with probability a and by B with probability b, on its own.
    Here 30% of the questions part the arms (22.5% A alone, 7.5% B alone), and 75% of those favour A.
  - shared difficulty (sigma 1): a question has its own difficulty, which both arms feel (a logit-normal shift added
    to each arm's logit). Both arms keep their guessed shares. Fewer questions part the arms (about 27%), and those
    that do favour A more often (about 78%), so this model needs FEWER questions. The model is not a bound either way.
The measured parted share of a real pair (the `--paired` counts of usage.txt) replaces the guess: it is the number to
trust once it exists.

The cost is the number of questions times two runs (one an arm), times the price of a session (--usd, given from a
measured run, such as the calibration's haiku row). Simulation only: no sessions, no tokens.

A case worked by hand (checked by the selftest): ten parted questions, nine for A and one for B. The one-sided tail is
(C(10,9)+C(10,10))/2^10 = 11/1024; doubled it is 0.0215, under ALPHA, so 9-1 is a WIN. Eight for A and two for B:
(C(10,8)+C(10,9)+C(10,10))/2^10 = 56/1024, doubled 0.109, not under ALPHA: a TIE.
"""
import argparse
import math
import random
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from benchGHM import ALPHA, sign_test  # noqa: E402

PLAUSIBLE = ((0.90, 0.75), (0.90, 0.80), (0.85, 0.75), (0.80, 0.70), (0.90, 0.85))
POWER = 0.80
SEED = 27


def logit(p: float) -> float:
    return math.log(p / (1 - p))


def sigmoid(x: float) -> float:
    return 1 / (1 + math.exp(-x))


def shift_for(share: float, sigma: float, grid: list) -> float:
    """The intercept c so that the mean over the difficulty grid of sigmoid(c + e) equals `share`."""
    if sigma == 0:
        return logit(share)
    low, high = -10.0, 10.0
    for _ in range(80):
        mid = (low + high) / 2
        if statistics.fmean(sigmoid(mid + e) for e in grid) < share:
            low = mid
        else:
            high = mid
    return (low + high) / 2


def wins_win(n: int, rng: random.Random, sigma: float, ca: float, cb: float) -> bool:
    """One sheet of n questions: does the sign test call it a WIN for A?"""
    wins = losses = 0
    for _ in range(n):
        e = rng.gauss(0, sigma) if sigma else 0.0
        right_a = rng.random() < sigmoid(ca + e)
        right_b = rng.random() < sigmoid(cb + e)
        if right_a != right_b:
            if right_a:
                wins += 1
            else:
                losses += 1
    return wins > losses and sign_test(wins, losses) < ALPHA


def power(n: int, a: float, b: float, sigma: float, trials: int, seed: int = SEED) -> tuple[float, float]:
    """(share of WIN verdicts, mean questions parted) for a sheet of n questions, `trials` sheets."""
    rng = random.Random(seed)
    grid = [statistics.NormalDist().inv_cdf((k + 0.5) / 200) for k in range(200)]
    ca, cb = shift_for(a, sigma, grid), shift_for(b, sigma, grid)
    hits = 0
    parted = 0.0
    for _ in range(trials):
        hits += wins_win(n, rng, sigma, ca, cb)
    # the mean of parted questions, from the same model, without the test
    rng2 = random.Random(seed + 1)
    for _ in range(trials):
        for _ in range(n):
            e = rng2.gauss(0, sigma) if sigma else 0.0
            parted += (rng2.random() < sigmoid(ca + e)) != (rng2.random() < sigmoid(cb + e))
    return hits / trials, parted / trials


def needed(a: float, b: float, sigma: float, trials: int) -> tuple[int, float, float]:
    """The smallest question count at which the simulated WIN share reaches POWER (bisection, fixed seed):
    (questions, the share it reached, the mean questions parted)."""
    low, high = 6, 8
    while power(high, a, b, sigma, trials)[0] < POWER:
        low, high = high, high * 2
        if high > 4000:
            return -1, 0.0, 0.0
    while high - low > 1:
        mid = (low + high) // 2
        if power(mid, a, b, sigma, trials)[0] >= POWER:
            high = mid
        else:
            low = mid
    share, parted = power(high, a, b, sigma, trials)
    return high, share, parted


def table(trials: int, usd: float | None) -> list[str]:
    lines = [f"ALPHA {ALPHA}, power {POWER:.0%}, {trials} simulated sheets a row, seed {SEED}. Runs are one a question and an arm.",
             "A right | B right | difference | questions (independent) | parted | sessions | questions (shared difficulty) | parted | sessions"
             + (" | USD (independent) | USD (shared)" if usd is not None else "")]
    for a, b in PLAUSIBLE:
        n1, _, p1 = needed(a, b, 0.0, trials)
        n2, _, p2 = needed(a, b, 1.0, trials)
        row = (f"{a:.0%} | {b:.0%} | {100 * (a - b):.0f} points | {n1} | {p1:.0f} | {2 * n1} | {n2} | {p2:.0f} | {2 * n2}")
        if usd is not None:
            row += f" | {2 * n1 * usd:.2f} | {2 * n2 * usd:.2f}"
        lines.append(row)
    return lines


def selftest() -> bool:
    """The sign test against values worked by hand; the hand-worked case; the power search on one row, checked by
    simulation against its own WIN share; the table has the five rows."""
    hand = (abs(sign_test(9, 1) - 22 / 1024) < 1e-12 and abs(sign_test(8, 2) - 112 / 1024) < 1e-12
            and abs(sign_test(6, 0) - 1 / 32) < 1e-12 and sign_test(5, 0) >= ALPHA)
    share, _ = power(200, 0.9, 0.75, 0.0, 400)
    search, got, _ = needed(0.9, 0.75, 0.0, 400)
    rows = table(20, 0.05)      # only its rows are checked here; 200 trials a row took 66 s on Max's Windows PC (2026-12-12)
    ok = (hand and search > 0 and got >= POWER and power(search - 1, 0.9, 0.75, 0.0, 400)[0] < POWER + 0.05
          and share > 0.5 and len(rows) == 2 + len(PLAUSIBLE))
    print(f"ok   the sign test by hand: 9-1 p=22/1024, 8-2 p=112/1024, 6-0 p=1/32, 5-0 never a WIN -> {hand}")
    print(f"{'ok  ' if len(rows) == 2 + len(PLAUSIBLE) else 'FAIL'} the table: {len(rows) - 2} rows")
    print(f"{'ok  ' if ok else 'FAIL'} 90% against 75%: {search} questions reach {got:.2f} (one fewer is under {POWER + 0.05:.0%})")
    return ok


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--usd", type=float, default=None, help="the price of one session, for the cost columns")
    ap.add_argument("--trials", type=int, default=1500)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return 0 if selftest() else 1
    print("\n".join(table(a.trials, a.usd)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
