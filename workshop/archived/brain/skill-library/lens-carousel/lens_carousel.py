"""lens_carousel - run a fixed cycle of K sibling lenses on one subject and diff their outputs pairwise: each lens's
unique share (findings no other lens in the cycle said), the overlap of every pair and the most redundant pair
(backs the lens-carousel skill). PLURAL lens of the point-of-view family.

The family is discovered like pov-core's ratify (tools that import pov_core and define apply). The cycle is fixed:
K start points spread evenly over the sorted family; from each, the next lens that can read the subject is taken.
--opt lenses=a,b,c names the cycle instead. Meta lenses (this one, random-lens) are never in a cycle.

    python lens_carousel.py --selftest
    python lens_carousel.py <subject> [--opt k=4 | --opt lenses=spotlight,squint] [--json]
"""
from __future__ import annotations

import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]; sys.dont_write_bytecode = True; sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, fingerprint, jaccard, load_subject, report, run_cli, view  # noqa: E402

NAME = "lens-carousel"
KINDS = {"text", "series", "table", "code", "plan", "items"}
META = {"lens-carousel", "random-lens"}


def family() -> dict:
    from ratify import members
    return {n: p for n, p in members(SK).items() if n not in META}


def _run(name, path_or_mod, subject, kind):
    if hasattr(path_or_mod, "apply"):
        mod = path_or_mod
    else:
        from ratify import _load
        mod = _load(name, path_or_mod)
    kinds = getattr(mod, "KINDS", None)
    if kinds is not None and kind not in kinds:
        return None
    v = mod.apply(subject, kind=kind)
    return v if isinstance(v, dict) and v.get("findings") else None


def apply(subject, kind=None, k=4, lenses=None, _mods=None, **opts) -> dict:
    if getattr(sys, "_pov_meta_depth", 0):
        raise ValueError("lens-carousel cannot run inside another meta lens")
    kd, _ = load_subject(subject, kind)
    pool = dict(_mods) if _mods is not None else family()
    names = sorted(pool)
    want = [x.strip() for x in str(lenses).split(",")] if lenses else None
    if want and any(w not in pool for w in want):
        raise ValueError(f"unknown lens in {want}")
    k = len(want) if want else int(k)
    if k < 2:
        raise ValueError("a carousel needs at least 2 lenses")
    views, tried = {}, set()
    sys._pov_meta_depth = 1
    try:
        starts = want or [names[(i * len(names)) // k] for i in range(k)]
        for s in starts:
            i = names.index(s)
            for j in range(len(names)):
                n = names[(i + j) % len(names)]
                if n in tried or n in views:
                    continue
                tried.add(n)
                try:
                    v = _run(n, pool[n], subject, kd)
                except Exception:          # a sibling that cannot read this subject is skipped, not fatal
                    v = None
                if v:
                    views[n] = v
                    break
                if want:
                    break
    finally:
        sys._pov_meta_depth = 0
    if len(views) < 2:
        raise ValueError(f"fewer than 2 lenses could read this {kd} subject")
    fps = {n: fingerprint(v) for n, v in views.items()}
    f, uniq = [], {}
    for n in views:
        others = set().union(*(fps[m] for m in views if m != n))
        uniq[n] = len(fps[n] - others) / max(1, len(fps[n]))
        f.append({"what": f"{n}: {uniq[n]:.0%} unique of {len(views[n]['findings'])} findings | {views[n]['summary'][:110]}",
                  "lens": n, "unique": round(uniq[n], 3)})
    pairs = sorted(((jaccard(fps[a], fps[b]), a, b) for i, a in enumerate(views) for b in list(views)[i + 1:]), reverse=True)
    for j, a, b in pairs:
        f.append({"what": f"overlap {a} ~ {b}: {j:.2f}", "pair": [a, b], "overlap": round(j, 3)})
    j, a, b = pairs[0]
    return view(NAME, kd, f, f"carousel of {len(views)} lenses on one {kd}: most redundant pair {a} ~ {b} ({j:.2f}); "
                f"most original {max(uniq, key=uniq.get)}", cycle=list(views), unique=uniq,
                most_redundant=[a, b, round(j, 3)])


def _selftest() -> bool:
    from types import SimpleNamespace as NS

    from pov_core import view as mk
    ok = {}
    p = apply(PROBES["text"], k=3)
    ok["probe text with the live family: 2-3 lenses ran and every pair is diffed"] = (
        2 <= len(p["stats"]["cycle"]) <= 3 and sum("pair" in x for x in p["findings"]) == len(p["stats"]["cycle"]) * (len(p["stats"]["cycle"]) - 1) // 2)
    ok["probe text: the cycle is fixed (same run, same lenses)"] = apply(PROBES["text"], k=3)["stats"]["cycle"] == p["stats"]["cycle"]
    echo = lambda s, kind=None: mk("t", "text", [{"what": "alpha beta gamma delta epsilon zeta"}], "same story told")  # noqa: E731
    other = lambda s, kind=None: mk("o", "text", [{"what": "drawdown never recovered after the crash"}], "different")  # noqa: E731
    mods = {"a-twin": NS(apply=echo, KINDS={"text"}), "b-twin": NS(apply=echo, KINDS={"text"}),
            "c-other": NS(apply=other, KINDS={"text"}), "d-series": NS(apply=echo, KINDS={"series"})}
    q = apply("some text here", k=3, _mods=mods)
    ok["planted twins: a-twin ~ b-twin is the most redundant pair at 1.0"] = q["stats"]["most_redundant"] == ["a-twin", "b-twin", 1.0]
    ok["planted: c-other is 100% unique, twins 0%"] = q["stats"]["unique"] == {"a-twin": 0.0, "b-twin": 0.0, "c-other": 1.0}
    ok["planted: a series-only lens is skipped for text"] = "d-series" not in q["stats"]["cycle"]
    for label, bad in (("unknown lens", lambda: apply("x y z", lenses="nope,a-twin", _mods=mods)),
                       ("one lens", lambda: apply("x y z", k=1, _mods=mods))):
        try:
            bad()
            ok[f"planted bad input ({label}) is refused"] = False
        except ValueError:
            ok[f"planted bad input ({label}) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
