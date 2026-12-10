"""sip: three pairs of one-line code strings. Each pair gives the same answer. One string takes everything in at
once; the other takes a sip at a time and stops when it has the answer. What is counted: items looked at."""
from __future__ import annotations

import random
from itertools import islice

KIND = "code strings"
DIAL = "width"
BET = ("Taking one item at a time and stopping at the answer looks at fewer than half the items the all-at-once "
       "string looks at, with the same answers. Where the answer is not there, both look at everything.")
MEANS = "Read the least that could answer the question, and stop reading when it is answered."

PAIRS = (       # what is asked, all at once, a sip at a time
    ("is it there", "any([look(x) == goal for x in xs])", "any(look(x) == goal for x in xs)"),
    ("the first ten", "[look(x) for x in xs][:10]", "list(islice(map(look, xs), 10))"),
    ("the first one over", "[x for x in xs if look(x) > goal][:1]", "list(islice((x for x in xs if look(x) > goal), 1))"),
)


def model(quick: bool = False) -> dict:
    rng, looked = random.Random(1), [0]

    def look(x):
        looked[0] += 1
        return x

    runs, by_pair = ([], []), {asked: [0, 0] for asked, _, _ in PAIRS}
    for _ in range(6 if quick else 12):
        totals = [0, 0]
        for _ in range(20):
            xs = [rng.randrange(10_000) for _ in range(1000)]
            goal = rng.choice(xs) if rng.random() < 0.8 else -1      # one time in five the thing is not there
            for asked, *strings in PAIRS:
                answers = []
                for side, code in enumerate(strings):
                    looked[0] = 0
                    answers.append(eval(code, {"look": look, "xs": xs, "goal": goal, "islice": islice}))
                    totals[side] += looked[0]
                    by_pair[asked][side] += looked[0]
                assert answers[0] == answers[1], (asked, answers)
        runs[0].append(totals[0])
        runs[1].append(totals[1])
    return {"urgent": sum(runs[0]) / len(runs[0]), "gentle": sum(runs[1]) / len(runs[1]), "runs": runs,
            "unit": "items looked at, per 60 questions", "price": "nothing: the answers are the same",
            "edge": "asking for something that is not there costs the same either way: both look at everything",
            "rows": [(f"{asked}: {strings[0]}  |  {strings[1]}", f"{by_pair[asked][0]} | {by_pair[asked][1]}")
                     for asked, *strings in PAIRS]}
