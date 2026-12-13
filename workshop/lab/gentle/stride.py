"""stride: walking downhill to the bottom of a valley that is 100 times steeper one way than another (gradient
descent). The stride is the speed of thought here: how far each step goes. Past a limit set by the steepest
side, every step overshoots further and the walk never arrives. Two kinds of ground: clean, where each step sees
the true slope, and noisy, where each step sees the slope plus an error.
What is counted: steps until the average height of 50 steps first dips under the goal.

A stride on noisy ground never comes to rest: it settles at a height set by the stride and the noise (`settles`).
The 0.9 stride loses here because the goal (0.02) is under the height it settles at (0.075), not because it
overshoots; with less noise or a looser goal it wins, as it does on clean ground."""
from __future__ import annotations

import random
from collections import deque

KIND = "experiment (step size)"
DIAL = "stride"
BET = ("On noisy ground a stride at 0.3 of the limit arrives and a stride at 0.9 never does. On clean ground the "
       "0.9 stride arrives about three times sooner. Starting long and shortening the stride does well on both.")
MEANS = ("How far a step may leap depends on how noisy the ground is and how close an answer is wanted: a long "
         "stride gets near fastest and then cannot get nearer. Shortening on the way works, but only on a "
         "schedule that fits the ground; a schedule that shortens too soon is slower than either fixed stride.")

STEEP = (1.0, 3.0, 10.0, 30.0, 60.0, 100.0)      # how steep each direction is
LIMIT = 2 / max(STEEP)                           # a stride over this overshoots further every step
GOAL, WINDOW, NEVER, SHORTEN = 0.02, 50, 5000, 150


def settles(share: float, noise: float) -> float:
    """The height a fixed stride comes to hover at on noisy ground (each direction's spread, summed)."""
    return sum(0.5 * share * LIMIT * noise ** 2 / (2 - share * LIMIT * steep) for steep in STEEP)


def arrive(share: float, noise: float, rng: random.Random, shorten: int = 0) -> int:
    """Steps until the mean height of the last WINDOW steps first dips under GOAL; NEVER when it does not happen.
    `share` is the stride as a share of LIMIT; with `shorten` it halves every that many steps."""
    at, recent, held = [1.0] * len(STEEP), deque(maxlen=WINDOW), 0.0
    for step in range(1, NEVER + 1):
        stride = share * LIMIT * (0.5 ** (step // shorten) if shorten else 1)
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
    easing = [arrive(0.9, 1.0, rng, shorten=SHORTEN) for _ in range(seeds)]
    clean = {share: arrive(share, 0.0, rng) for share in (0.1, 0.3, 0.9, 1.01)}
    said = lambda steps: "never" if steps >= NEVER else f"{steps:.0f}"
    mean = lambda runs: sum(runs) / len(runs)
    rows = [(f"noisy ground, stride {share} of the limit", said(mean(runs))) for share, runs in noisy.items()]
    rows += [("noisy ground, stride 0.9 halving every 150 steps", said(mean(easing))),
             ("clean ground, stride 0.9 halving every 150 steps (the fixed 0.9 again: it arrives before the first halving)",
              said(arrive(0.9, 0.0, rng, shorten=SHORTEN)))]
    rows += [(f"clean ground, stride {share} of the limit", said(steps)) for share, steps in clean.items()]
    sooner = mean([arrive(0.9, 1.0, rng, shorten=50) for _ in range(seeds)])
    calmer = {share: mean([arrive(share, 0.5, rng) for _ in range(seeds)]) for share in (0.3, 0.9)}
    rows += [("noisy ground, stride 0.9 halving every 50 steps", said(sooner)),
             ("clean ground, stride 0.9 halving every 50 steps", said(arrive(0.9, 0.0, rng, shorten=50)))]
    rows += [(f"half the noise, stride {share} of the limit", said(steps)) for share, steps in calmer.items()]
    rows += [(f"height a stride of {share} hovers at on noisy ground (goal {GOAL})", f"{settles(share, 1.0):.3f}") for share in (0.3, 0.5, 0.9)]
    return {"urgent": mean(noisy[0.9]), "gentle": mean(noisy[0.3]), "runs": (noisy[0.9], noisy[0.3]),
            "unit": f"steps to arrive on noisy ground ({NEVER} = never: a cap, so only the direction of the change is "
                    "measured, not its size)", "rows": rows,
            "price": f"on noisy ground {said(mean(noisy[0.3]))} steps against {said(mean(easing))} for starting long and halving "
                     f"every {SHORTEN} steps, and {said(mean(noisy[0.5]))} for a stride of 0.5: the gentle stride is not the "
                     "best one here. On clean ground it is the slow one",
            "edge": f"the 0.9 stride hovers at height {settles(0.9, 1.0):.3f}, above the goal of {GOAL}, so it never arrives. "
                    f"With half the noise it hovers under the goal and arrives first ({said(calmer[0.9])} steps against "
                    f"{said(calmer[0.3])}), as on clean ground ({said(clean[0.9])} against {said(clean[0.3])}; each count "
                    f"includes the {WINDOW}-step averaging). Shorter is not always better either: 0.1 takes "
                    f"{said(mean(noisy[0.1]))}, and halving every 50 steps takes {said(sooner)}"}
