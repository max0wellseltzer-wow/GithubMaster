"""halving: 27 options, each pays off with its own hidden chance. Find a good one with a fixed number of pulls.
Even spread: every option gets the same pulls, then pick. Halving: a few pulls to all, keep the best third, give
those more, and again (successive halving). What is counted: regret, how far the pick is from the best option."""
from __future__ import annotations

import random

KIND = "experiment (where effort goes)"
DIAL = "concentration"
BET = ("At the same 243 pulls, a little to every option and more only to the survivors picks a better option than "
       "one even spread. Giving every option the full 81 pulls picks best of all and costs 9 times as much.")
MEANS = "Give every idea a little thought first; concentrate only on the ones that survive."

OPTIONS, ROUNDS = 27, (3, 9, 27)       # pulls each survivor gets in each round; a third survive each round


def pick(chances: list, rng: random.Random, plan: tuple) -> tuple[int, int]:
    """(the option picked, pulls spent). `plan` is the pulls per survivor in each round; one round is an even spread."""
    wins, alive, spent = [0] * len(chances), list(range(len(chances))), 0
    for pulls in plan:
        for option in alive:
            wins[option] += sum(rng.random() < chances[option] for _ in range(pulls))
        spent += pulls * len(alive)
        alive = sorted(alive, key=lambda option: -wins[option])[:max(1, len(alive) // 3)]
    return alive[0], spent


def model(quick: bool = False) -> dict:
    rng = random.Random(3)
    plans = {"even spread, 9 pulls each": (9,), "halving, 3 then 9 then 27": ROUNDS, "all in, 81 pulls each": (81,),
             "even spread, 21 pulls each": (21,)}
    regret, spent = {name: [] for name in plans}, {}
    for _ in range(6 if quick else 12):
        lost = dict.fromkeys(plans, 0.0)
        for _ in range(40):
            chances = [rng.uniform(0.2, 0.8) for _ in range(OPTIONS)]
            for name, plan in plans.items():
                chosen, spent[name] = pick(chances, rng, plan)
                lost[name] += max(chances) - chances[chosen]
        for name in plans:
            regret[name].append(1000 * lost[name] / 40)
    even, halved, all_in, wider = (sum(regret[name]) / len(regret[name]) for name in plans)
    return {"urgent": even, "gentle": halved, "paired": True, "runs": (regret["even spread, 9 pulls each"], regret["halving, 3 then 9 then 27"]),
            "unit": "regret x1000 at the same 243 pulls", "price": "the pulls are the same, the waiting is not: three rounds in turn, each waiting on the last, against one "
                     "batch that can all go at once",
            "edge": f"what is counted is how far the pick fell short, not what was used: both used 243 pulls. An even spread "
                    f"of 21 pulls each (567 pulls, 2.3 times the spend) has regret {wider:.1f}; all in (2187 pulls, 9 times "
                    f"the spend) has regret {all_in:.1f}",
            "rows": [(f"{name} ({spent[name]} pulls)", f"regret {sum(regret[name]) / len(regret[name]):.1f}") for name in plans]}
