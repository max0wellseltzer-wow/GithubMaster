"""generations - log BUILD/EXPLORE generations and catch monoculture and missing seeds (part of
the lace-cycle skill).

The fern rhythm as a small ledger: record each generation (BUILD or EXPLORE) with the seed it leaves for the
next one. The checker flags the two failures the skill warns about - MONOCULTURE (the same generation N times
in a row: endless building with nothing new, or endless exploring with nothing shipped) and a STERILE
generation (one that ended without naming a seed for the next) - and recommends which generation should come
next.

    from generations import check, recommend_next
    log = [{"kind": "BUILD", "seed": "explore: does it hold on 1h bars?"}, ...]
    check(log, max_run=2)    # -> {ok, monoculture, sterile}
    recommend_next(log)      # -> "EXPLORE" or "BUILD"
    python generations.py --selftest
"""
from __future__ import annotations

import sys

KINDS = {"BUILD", "EXPLORE"}


def check(log, max_run: int = 2) -> dict:
    """Flag runs of the same generation longer than `max_run` and any generation without a seed."""
    for g in log:
        if g.get("kind") not in KINDS:
            raise ValueError(f"generation kind must be BUILD or EXPLORE, got {g.get('kind')!r}")
    mono = []
    run_start = 0
    for i in range(1, len(log) + 1):
        if i == len(log) or log[i]["kind"] != log[run_start]["kind"]:
            length = i - run_start
            if length > max_run:
                mono.append({"kind": log[run_start]["kind"], "from": run_start, "length": length})
            run_start = i
    sterile = [i for i, g in enumerate(log) if not str(g.get("seed", "")).strip()]
    return {"ok": not mono and not sterile, "monoculture": mono, "sterile": sterile}


def recommend_next(log) -> str:
    """Alternate: after a BUILD, EXPLORE; after an EXPLORE, BUILD. An empty log starts by EXPLORING."""
    if not log:
        return "EXPLORE"
    return "EXPLORE" if log[-1]["kind"] == "BUILD" else "BUILD"


def _selftest() -> bool:
    ok = {}
    alt = [{"kind": "EXPLORE", "seed": "build the gate"}, {"kind": "BUILD", "seed": "explore 1h bars"},
           {"kind": "EXPLORE", "seed": "build hourly scorer"}]
    ok["an alternating, seeded log is healthy"] = check(alt)["ok"]
    mono = [{"kind": "BUILD", "seed": "x"}] * 4
    r = check(mono, max_run=2)
    ok["four BUILDs in a row is flagged as monoculture"] = (len(r["monoculture"]) == 1 and r["monoculture"][0]["length"] == 4)
    st = check([{"kind": "BUILD", "seed": "next"}, {"kind": "EXPLORE", "seed": ""}])
    ok["a generation with no seed is flagged sterile"] = (st["sterile"] == [1])
    ok["after a BUILD the next generation is EXPLORE"] = (recommend_next(alt[:2]) == "EXPLORE")
    ok["after an EXPLORE the next generation is BUILD"] = (recommend_next(alt) == "BUILD")
    bad = False
    try:
        check([{"kind": "NAP", "seed": "zz"}])
    except ValueError:
        bad = True
    ok["an unknown generation kind is rejected"] = bad
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
