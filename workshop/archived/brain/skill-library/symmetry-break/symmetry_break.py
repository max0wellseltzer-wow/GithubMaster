"""symmetry_break - pick one option from a perfect tie, deterministically and without bias (backs symmetry-break).

Fascination: spontaneous symmetry breaking. A pencil balanced on its point is symmetric in every direction, yet
it must fall ONE way - the symmetry breaks and a definite outcome appears from a situation with no preferred
direction. Systems face the tie constantly: two equally-good candidates, a leader to elect among equals, a draw
to resolve. The wrong fixes are "pick the first" (biased) or "pick at random" (irreproducible). This breaks the
tie with a stable hash: definite, reproducible, and unbiased across seeds. Pure stdlib.

    from symmetry_break import break_tie
    python symmetry_break.py --selftest   # 6/6; deterministic per seed, every option reachable across seeds
"""
from __future__ import annotations

import hashlib
import sys


def break_tie(options, seed=0, key=None):
    """Deterministically select one of `options`. The choice is fixed for a given (options, seed) but spreads
    unbiasedly over options as the seed varies. `key` maps an option to a hashable identity (default: the option
    itself). Picks the option with the smallest hash of (seed, identity)."""
    if not options:
        raise ValueError("no options to choose from")

    def h(o):
        ident = str(key(o) if key else o)
        return hashlib.sha256(f"{seed}|{ident}".encode("utf-8")).hexdigest()
    return min(options, key=h)


def _selftest() -> bool:
    ok = {}
    opts = ["alice", "bob", "carol"]
    c0 = break_tie(opts, seed=0)
    ok["returns one of the options"] = (c0 in opts)
    ok["deterministic for a fixed seed"] = (break_tie(opts, seed=0) == c0)
    # order independence: shuffling the options doesn't change the winner
    ok["choice is independent of option order"] = (break_tie(["carol", "alice", "bob"], seed=0) == c0)
    # across many seeds, every option gets chosen (unbiased, no permanent favorite)
    chosen = {break_tie(opts, seed=s) for s in range(300)}
    ok["every option is reachable across seeds (unbiased)"] = (chosen == set(opts))
    # a single option returns it
    ok["a lone option is returned"] = (break_tie(["only"]) == "only")
    # key-based identity works (break a tie among dicts)
    recs = [{"id": "x"}, {"id": "y"}, {"id": "z"}]
    pick = break_tie(recs, seed=1, key=lambda r: r["id"])
    ok["key-based tie-breaking works on structured options"] = (pick in recs)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("symmetry_break is a library: from symmetry_break import break_tie")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
