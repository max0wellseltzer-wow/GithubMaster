"""wald: is the coin fair (heads 0.5) or bent (heads 0.6)? Decide with about 5% wrong either way.
All at once: fix the number of flips up front, flip them all, then decide. One at a time: flip once, ask "am I
sure yet?", stop the moment the answer is yes (Wald's sequential test, 1945). What is counted: flips."""
from __future__ import annotations

import math
import random
from statistics import NormalDist

KIND = "experiment (statistics)"
DIAL = "stride"
BET = ("One flip at a time, stopping when sure, needs about half the flips of fixing the number up front, at the "
       "same error rates. Some slow decisions will take longer than the fixed number.")
MEANS = ("Take one look, ask whether you are sure enough yet, and stop the moment you are. Sure enough is a set "
         "chance of being wrong, not certainty; and when the truth sits between the two answers, expect to go on "
         "past the fixed plan often.")

FAIR, BENT, WRONG = 0.5, 0.6, 0.05


def model(quick: bool = False) -> dict:
    z = NormalDist().inv_cdf(1 - WRONG)
    spread = math.sqrt(FAIR * (1 - FAIR)) + math.sqrt(BENT * (1 - BENT))
    fixed = math.ceil((z * spread / (BENT - FAIR)) ** 2)               # the flips a fixed test needs
    cut = fixed * FAIR + z * math.sqrt(fixed * FAIR * (1 - FAIR))      # heads at or over this: call it bent
    sure_bent, sure_fair = math.log((1 - WRONG) / WRONG), math.log(WRONG / (1 - WRONG))
    heads, tails = math.log(BENT / FAIR), math.log((1 - BENT) / (1 - FAIR))
    rng, runs, wrong, over, longest, decisions = random.Random(2), ([], []), [0, 0], 0, 0, 0

    def slow(truth: float, rng: random.Random) -> tuple[int, bool]:
        """(flips used, called bent) for one decision taken a flip at a time."""
        belief, flips = 0.0, 0
        while sure_fair < belief < sure_bent:
            belief += heads if rng.random() < truth else tails
            flips += 1
        return flips, belief >= sure_bent

    for _ in range(6 if quick else 12):
        used_slow = 0
        for trial in range(100):
            truth = BENT if trial % 2 else FAIR
            wrong[0] += (sum(rng.random() < truth for _ in range(fixed)) >= cut) != (truth == BENT)
            flips, called_bent = slow(truth, rng)
            wrong[1] += called_bent != (truth == BENT)
            used_slow, over, longest, decisions = used_slow + flips, over + (flips > fixed), max(longest, flips), decisions + 1
        runs[0].append(fixed)
        runs[1].append(used_slow / 100)
    between = [slow((FAIR + BENT) / 2, rng)[0] for _ in range(200 if quick else 1200)]       # a coin neither test was built for
    return {"urgent": fixed, "gentle": sum(runs[1]) / len(runs[1]), "runs": runs, "unit": "flips per decision",
            "price": f"wrong {wrong[1] / decisions:.1%} of the time, against {wrong[0] / decisions:.1%} for the fixed number, over "
                     f"{decisions} decisions: both are set to about 5%, and the gap is within the noise of that many",
            "edge": f"{over / decisions:.0%} of the slow decisions took longer than the fixed {fixed} flips; the longest took "
                    f"{longest}. With a coin halfway between (heads {(FAIR + BENT) / 2}), the slow way averaged "
                    f"{sum(between) / len(between):.0f} flips and {sum(flips > fixed for flips in between) / len(between):.0%} "
                    f"of its decisions ran past the fixed {fixed}"}
