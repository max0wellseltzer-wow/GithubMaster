"""random_lens - draw view lenses from the family at random with a seed, run them on one subject and keep the most
surprising finding of each: the finding whose word trigrams are least present in the subject itself (backs the
random-lens skill). PLURAL lens of the point-of-view family.

Seeded with random.Random("random-lens/<seed>"): the same seed draws the same lenses. Lenses that cannot read the
subject are skipped and the next draw is taken. Meta lenses (this one, lens-carousel) are never drawn.

    python random_lens.py --selftest
    python random_lens.py <subject> [--opt seed=7 --opt n=2] [--json]
"""
from __future__ import annotations

import json
import random
import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]; sys.dont_write_bytecode = True; sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, STOP, load_subject, report, run_cli, view  # noqa: E402

NAME = "random-lens"
KINDS = {"text", "series", "table", "code", "plan", "items"}
META = {"lens-carousel", "random-lens"}


def _tri(s: str) -> set:
    t = [w for w in re.findall(r"[a-z0-9.]+", s.lower()) if w not in STOP]
    return {" ".join(t[i:i + 3]) for i in range(max(0, len(t) - 2))} or set(t)


def novelty(finding: str, subject_tris: set) -> float:
    tri = _tri(finding)
    return len(tri - subject_tris) / max(1, len(tri))


def apply(subject, kind=None, seed=0, n=2, _mods=None, **opts) -> dict:
    if getattr(sys, "_pov_meta_depth", 0):
        raise ValueError("random-lens cannot run inside another meta lens")
    kd, value = load_subject(subject, kind)
    if _mods is not None:
        pool = dict(_mods)
    else:
        from ratify import members
        pool = {k: p for k, p in members(SK).items() if k not in META}
    names = sorted(pool)
    random.Random(f"{NAME}/{seed}").shuffle(names)
    subj_tris = _tri(value if isinstance(value, str) else json.dumps(value, default=str))
    drawn, f, tries = [], [], 0
    sys._pov_meta_depth = 1
    try:
        for name in names:
            if len(drawn) >= int(n):
                break
            tries += 1
            mod = pool[name]
            try:
                if not hasattr(mod, "apply"):
                    from ratify import _load
                    mod = _load(name, mod)
                if getattr(mod, "KINDS", None) is not None and kd not in mod.KINDS:
                    continue
                v = mod.apply(subject, kind=kd)
            except Exception:          # a lens that cannot read this subject is skipped
                continue
            whats = [x.get("what", "") for x in v.get("findings", []) if isinstance(x, dict)]
            if not whats:
                continue
            best = max(whats, key=lambda w: (novelty(w, subj_tris), len(w)))
            nv = novelty(best, subj_tris)
            drawn.append(name)
            f.append({"what": f"draw {len(drawn)} ({tries} tried): {name} -> {best[:150]}", "lens": name,
                      "novelty": round(nv, 3)})
    finally:
        sys._pov_meta_depth = 0
    if not drawn:
        raise ValueError(f"no lens in the family could read this {kd} subject")
    return view(NAME, kd, f, f"seed {seed} drew {', '.join(drawn)} from {len(pool)} lenses; most surprising finding "
                f"novelty {max(x['novelty'] for x in f):.2f}", seed=seed, drawn=drawn, tries=tries)


def _selftest() -> bool:
    from types import SimpleNamespace as NS

    from pov_core import view as mk
    ok = {}
    p = apply(PROBES["text"], seed=1)
    ok["probe text with the live family: two lenses drawn"] = len(p["stats"]["drawn"]) == 2
    ok["probe text: same seed, same draw"] = apply(PROBES["text"], seed=1)["stats"]["drawn"] == p["stats"]["drawn"]
    ok["different seeds can draw different lenses"] = len({tuple(apply(PROBES["text"], seed=s)["stats"]["drawn"])
                                                           for s in range(4)}) > 1
    subj = "the nightly job failed again and the cache is stale"
    mixed = lambda s, kind=None: mk("m", "text", [{"what": "the nightly job failed again and the cache"},  # noqa: E731
                                                   {"what": "feed vendor revises closed bars silently"}], "x")
    mods = {f"lens-{i}": NS(apply=mixed, KINDS={"text"}) for i in range(3)}
    mods["series-only"] = NS(apply=mixed, KINDS={"series"})
    q = apply(subj, seed=5, n=3, _mods=mods)
    ok["planted: the echo finding loses, the novel one is kept"] = all("revises closed bars" in x["what"] for x in q["findings"])
    ok["planted: a lens that cannot read text is never drawn"] = "series-only" not in q["stats"]["drawn"]
    ok["novelty of an exact echo is 0"] = novelty(subj, _tri(subj)) == 0
    try:
        apply(subj, _mods={"s": NS(apply=mixed, KINDS={"series"})})
        ok["planted bad input (no lens reads the subject) is refused"] = False
    except ValueError:
        ok["planted bad input (no lens reads the subject) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
