"""seed_disperse - route an artifact to the landing site(s) where it will actually take (part of the triage skill).

Reproduction here is seed dispersal: a plant does not drop every seed at its feet - it uses a vector (wind,
animal, water, ballistic) to reach sites where the seed can germinate, and a seed on barren ground is wasted.
For outputs that means: score candidate destinations by suitability for THIS artifact and route it to the best
one (or scatter to the top N), and if no site is suitable, do NOT disperse (a seed with nowhere to take is held,
not dumped). Pure stdlib.

    from seed_disperse import disperse
    python seed_disperse.py --selftest   # 6/6; with no suitable site, nothing is dispersed (held, not dumped)
"""
from __future__ import annotations

import sys


def disperse(seed, sites: list, suitability, top: int = 1) -> dict:
    """Route `seed` to the `top` most-suitable sites with a positive suitability score. suitability(seed, site)
    -> number (<=0 means barren ground, never a landing site). Returns where it landed and the best score; if
    nothing scores positive, dispersed is False."""
    scored = sorted(((suitability(seed, s), s) for s in sites), key=lambda t: -t[0])
    viable = [(sc, s) for sc, s in scored if sc > 0]
    landed = [s for _, s in viable[:top]]
    return {"landed": landed, "dispersed": bool(landed),
            "best_score": viable[0][0] if viable else 0, "considered": len(sites)}


def _selftest() -> bool:
    ok = {}
    sites = ["prod", "staging", "archive", "trash"]
    # a "ready" artifact is most suitable for prod, least for trash
    suit = {"prod": 9, "staging": 5, "archive": 2, "trash": -1}
    r = disperse("ready-build", sites, lambda seed, s: suit[s], top=1)
    ok["routes to the single best site"] = (r["landed"] == ["prod"] and r["dispersed"])
    ok["reports the best score"] = (r["best_score"] == 9)
    r2 = disperse("ready-build", sites, lambda seed, s: suit[s], top=2)
    ok["scatter to top-N keeps order"] = (r2["landed"] == ["prod", "staging"])
    ok["a barren (<=0) site is never a landing site"] = ("trash" not in r2["landed"])
    # nowhere suitable -> held, not dumped
    r3 = disperse("x", sites, lambda seed, s: -1, top=3)
    ok["no suitable site -> NOT dispersed (held)"] = (r3["dispersed"] is False and r3["landed"] == [])
    ok["deterministic"] = (disperse("ready-build", sites, lambda seed, s: suit[s], top=1) == r)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("seed_disperse is a library: from seed_disperse import disperse")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
