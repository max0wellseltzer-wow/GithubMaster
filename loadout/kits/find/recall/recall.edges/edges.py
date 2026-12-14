"""Order a packed bundle so the best passages sit first and last, the single best at both ends. Card 028.

    python .claude/hooks/edges.py <question> [--budget 1500] [--ranked] [file ...]     pack.py's bundle, edge-ordered
    python edges.py --selftest

Core only: front end over recall.pack (pack.py: ranking, repeats, budget); this adds the order. Ranks 1, 3, 5 ...
go in at the front, ranks ..., 6, 4, 2 at the back, so rank 1 is first, rank 2 is last but one, and rank 1 is
repeated as the last passage (one passage repeated is the cost; its tokens are taken from the budget first, so the
bundle still fits). One passage alone is not repeated. Why: card 028, bred from S6 (a model attends to the ends of
its context best) and child edgecus. Cost every session: 0 at start; one passage repeated when used. Measured: not
measured. The floor (no worse than best-first on the frozen questions) is not run; if it ties, the card says to cut
this piece and record the tie.
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOADOUT = next((p for p in HERE.parents if p.name == "loadout"), None)
if LOADOUT:
    sys.path.append(str(LOADOUT))
    import settings_merge
sys.path[:0] = [str(HERE)] + ([str(settings_merge.find_piece("recall.pack"))] if LOADOUT else [])
import pack  # noqa: E402


def edge_order(best_first: list) -> list:
    """Rank 1 first and last, rank 2 at the end before it, the least in the middle."""
    if len(best_first) < 2:
        return list(best_first)
    front, back = best_first[0::2], best_first[1::2]
    return front + back[::-1] + [best_first[0]]


def layout(found: list, budget: int) -> list:
    chosen = pack.select(found, budget)
    if len(chosen) > 1 and sum(pack.cost(c) for c in chosen) + pack.cost(chosen[0]) > budget:
        chosen = pack.select(found, budget - pack.cost(pack.select(found, budget)[0]))
    return edge_order(chosen)


def selftest() -> int:
    bad = []
    got = edge_order(["a", "b", "c", "d", "e"])
    bad += [f"order wrong: {got}"] * (got != ["a", "c", "e", "d", "b", "a"])
    bad += ["a single passage was repeated"] * (edge_order(["a"]) != ["a"])
    bad += ["empty not empty"] * (edge_order([]) != [])
    docs = [f"cache reads token note {n} " + "filler " * 120 for n in range(6)]
    out = layout(docs, 600)
    bad += ["best not at both ends"] * (len(out) > 1 and out[0] != out[-1])
    bad += ["repeat broke the budget"] * (sum(pack.cost(o) for o in out) > 600)
    bad += ["no passage kept"] * (not out)
    for item in bad:
        print("  " + item)
    print("EDGES FAILED" if bad else "EDGES OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else sys.exit(pack.run(sys.argv[1:], layout))
