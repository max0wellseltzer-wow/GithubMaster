"""bud - split a small autonomous child off a parent with a clean seam, and let it reattach (backs the bud skill).

Reproduction here is budding (hydra, yeast): a smaller, complete offshoot grows from the parent and detaches,
able to live on its own, with a defined point of attachment. For code that means spinning a minimal sub-tool
out of a bigger one: the bud declares exactly what it NEEDS from the parent (its seam) and what it OFFERS, and
it is only valid if it is autonomous (everything it needs is actually provided) and minimal (strictly smaller
than the parent). Later it can reattach, merging its new capability back. Pure stdlib.

    from bud import bud_off, reattach
    python bud.py --selftest    # 6/6; a bud that needs something the parent lacks is rejected
"""
from __future__ import annotations

import sys


def bud_off(parent_api: set, name: str, needs: set, offers: set) -> dict:
    """Spin a child off the parent. `needs` = names it consumes from the parent (its seam); `offers` = names
    it exposes. Autonomous iff needs are all provided by the parent; minimal iff it offers strictly less than
    the whole parent (a bud is smaller than its parent, not a clone)."""
    needs, offers, parent_api = set(needs), set(offers), set(parent_api)
    missing = needs - parent_api
    autonomous = not missing
    minimal = offers < parent_api            # strict subset
    return {"name": name, "needs": sorted(needs), "offers": sorted(offers), "seam": sorted(needs),
            "autonomous": autonomous, "missing": sorted(missing), "minimal": minimal,
            "viable": autonomous and minimal}


def reattach(parent_api: set, bud_offers: set) -> set:
    """The bud grows new capability while detached; reattaching merges its offers back into the parent."""
    return set(parent_api) | set(bud_offers)


def _selftest() -> bool:
    ok = {}
    parent = {"load", "score", "plot", "export", "cache"}
    good = bud_off(parent, "scorer", needs={"load", "cache"}, offers={"score"})
    ok["an autonomous, minimal bud is viable"] = good["viable"] is True
    ok["its seam is exactly what it needs"] = (good["seam"] == ["cache", "load"])
    # needs something the parent doesn't provide -> not autonomous
    orphan = bud_off(parent, "x", needs={"load", "gpu"}, offers={"score"})
    ok["a bud needing a missing capability is NOT autonomous"] = (orphan["autonomous"] is False
                                                                  and orphan["missing"] == ["gpu"])
    # offers the whole parent -> not minimal (that's a clone, not a bud)
    clone = bud_off(parent, "x", needs=set(), offers=set(parent))
    ok["a bud offering the WHOLE parent is not minimal"] = (clone["minimal"] is False and clone["viable"] is False)
    # reattach grows the parent
    grown = reattach(parent, set(good["offers"]) | {"newcap"})
    ok["reattach merges the bud's new capability back"] = ("newcap" in grown and parent < grown)
    ok["reattach does not mutate the original parent set"] = (parent == {"load", "score", "plot", "export", "cache"})
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("bud is a library: from bud import bud_off, reattach")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
