"""stride: walking downhill to the bottom of a valley that is 100 times steeper one way than another (gradient
descent). The stride is the speed of thought here: how far each step goes. Past a limit set by the steepest
side, every step overshoots further and the walk never arrives. Two kinds of ground: clean, where each step sees
the true slope, and noisy, where each step sees the slope plus an error.
What is counted: steps until the height stays under the goal."""
from __future__ import annotations

import random
from collections import deque

KIND = "experiment (step size)"
DIAL = "stride"
BET = ("On noisy ground a stride at 0.3 of the limit arrives and a stride at 0.9 never does. On clean ground the "
       "0.9 stride arrives about three times sooner. Starting long and shortening the stride does well on both.")
MEANS = ("How far a step may leap depends on how noisy the ground is: stride long while far off and sure, shorten "
         "it near the answer or when each step's evidence is shaky.")

STEEP = (1.0, 3.0, 10.0, 30.0, 60.0, 100.0)      # how steep each direction is
LIMIT = 2 / max(STEEP)                           # a stride over this overshoots further every step
GOAL, WINDOW, NEVER, SHORTEN = 0.02, 50, 5000, 150


def arrive(share: float, noise: float, rng: random.Random, shortening: bool = False) -> int:
    """Steps until the mean height of the last WINDOW steps is under GOAL; NEVER when it does not happen.
    `share` is the stride as a share of LIMIT; with `shortening` it halves every SHORTEN steps."""
    at, recent, held = [1.0] * len(STEEP), deque(maxlen=WINDOW), 0.0
    for step in range(1, NEVER + 1):
        stride = share * LIMIT * (0.5 ** (step // SHORTEN) if shortening else 1)
        at = [x - stride * (steep * x + (rng.gauss(0, noise) if noise else 0)) for x, steep in zip(at, STEEP)]
        height = 0.5 * sum(steep * x * x for x, steep in zip(at, STEEP))
        if height > 1e12:
            return NEVER
        if len(recent) == WINDOW:
            held -= recent[0]
        recent.append(height)
        held += height
        if len(recent) == WINDOW and held / WINDOW <= GOAL:
            return step
    return NEVER


def model(quick: bool = False) -> dict:
    rng, seeds = random.Random(8), 4 if quick else 12
    noisy = {share: [arrive(share, 1.0, rng) for _ in range(seeds)] for share in (0.1, 0.3, 0.5, 0.9, 1.01)}
    easing = [arrive(0.9, 1.0, rng, shortening=True) for _ in range(seeds)]
    clean = {share: arrive(share, 0.0, rng) for share in (0.1, 0.3, 0.9, 1.01)}
    said = lambda steps: "never" if steps >= NEVER else f"{steps:.0f}"
    mean = lambda runs: sum(runs) / len(runs)
    rows = [(f"noisy ground, stride {share} of the limit", said(mean(runs))) for share, runs in noisy.items()]
    rows += [("noisy ground, stride 0.9 halving every 150 steps", said(mean(easing))),
             ("clean ground, stride 0.9 halving every 150 steps", said(arrive(0.9, 0.0, rng, shortening=True)))]
    rows += [(f"clean ground, stride {share} of the limit", said(steps)) for share, steps in clean.items()]
    return {"urgent": mean(noisy[0.9]), "gentle": mean(noisy[0.3]), "runs": (noisy[0.9], noisy[0.3]),
            "unit": f"steps to arrive on noisy ground ({NEVER} = never)", "rows": rows,
            "price": "nothing on noisy ground; on clean ground the short stride is the slow one",
            "edge": f"on clean ground the long stride wins: {said(clean[0.9])} steps against {said(clean[0.3])}; "
                    f"and shorter is not always better on noisy ground either: 0.1 takes {said(mean(noisy[0.1]))}"}
