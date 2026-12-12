"""view-saturation - track new findings per additional lens and stop when the yield curve flattens (backs view-saturation).

    python view_saturation.py --selftest
    python view_saturation.py <subject> [--opt lenses=a,b,c --opt n=15 --opt min_new=0.15 --opt patience=2 --opt seed=0] [--json]
Lenses run one by one (named, or a seeded shuffle of the pov family, keeping the first n that can read the subject).
A lens's finding units are the content tokens of its summary and findings (words of 3+ letters, numbers to 3
significant digits). Yield = units not seen from any earlier lens; novelty = yield / units. Saturation = the first
lens after which novelty stays below min_new for `patience` lenses in a row. Also the Heaps exponent of the curve
(slope of log vocabulary on log lenses; near 0 = flattening, near 1 = still finding new things).
"""
from __future__ import annotations

import importlib.util
import json
import math
import random
import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, STOP, load_subject, report, run_cli, slope, view  # noqa: E402

NAME = "view-saturation"


def units(v: dict) -> set:
    text = v.get("summary", "") + " " + " ".join(json.dumps(f, default=str) for f in v.get("findings", []))
    out = set()
    for t in re.findall(r"[a-z][a-z']{2,}|[-+]?\d+\.?\d*", text.lower()):
        if t[0].isalpha():
            if t not in STOP and t not in ("what",):
                out.add(t)
        else:
            x = float(t)
            out.add(f"{x:.3g}")
    return out


def family(skip=("pov-core", NAME)):
    for d in sorted(SK.iterdir()):
        if d.is_dir() and d.name not in skip:
            for py in d.glob("*.py"):
                src = py.read_text(encoding="utf-8", errors="replace")
                if "pov_core" in src and "def apply(" in src and "transcript" not in src.lower():
                    yield d.name, py


def _lenses(lenses, seed):
    if lenses and not isinstance(lenses, str):
        return ((getattr(fn, "__name__", f"lens{i}"), fn) for i, fn in enumerate(lenses))
    fam = dict(family())
    names = [x.strip() for x in lenses.split(",")] if lenses else random.Random(f"{NAME}/{seed}").sample(sorted(fam), len(fam))

    def load(nm):
        spec = importlib.util.spec_from_file_location("pov_lens_" + nm.replace("-", "_"), fam[nm])
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod.apply
    return ((nm, load(nm)) for nm in names if nm in fam)


def apply(subject, kind=None, lenses=None, n=15, min_new=0.15, patience=2, seed=0, **opts) -> dict:
    k, _ = load_subject(subject, kind)
    seen, rows, sat, low_run = set(), [], None, 0
    for nm, fn in _lenses(lenses, seed):
        if len(rows) >= int(n):
            break
        try:
            u = units(fn(subject, kind=kind))
        except Exception:  # a lens that cannot read this subject adds nothing and is skipped
            continue
        if not u:
            continue
        new = u - seen
        seen |= u
        nov = len(new) / len(u)
        rows.append({"what": f"lens {len(rows) + 1} {nm}: +{len(new)} new of {len(u)} (novelty {nov:.0%}), total {len(seen)}",
                     "lens": nm, "new": len(new), "novelty": round(nov, 4), "total": len(seen)})
        low_run = low_run + 1 if nov < float(min_new) else 0
        if sat is None and low_run >= int(patience):
            sat = len(rows) - int(patience)
    if len(rows) < 2:
        raise ValueError(f"view-saturation needs 2+ lenses that can read this {k} subject")
    heaps = slope([math.log(r["total"]) for r in rows], [math.log(i + 1) for i in range(len(rows))])
    summ = (f"saturated after {sat} lens(es) ({rows[sat - 1]['lens']}); later lenses add < {float(min_new):.0%} new" if sat
            else f"not saturated after {len(rows)} lenses; Heaps exponent {heaps:.2f} - keep cycling") + f"; {len(seen)} distinct units"
    return view(NAME, k, rows, summ, saturated_at=sat, heaps=round(heaps, 4), lenses_run=len(rows), units=len(seen))


def _selftest() -> bool:
    ok = {}
    rng = random.Random("view-saturation/selftest")
    vocab = [f"w{chr(97 + i)}{chr(97 + j)}" for i in range(26) for j in range(26)]

    def mk(name, toks):
        def fn(s, kind=None):
            return {"summary": " ".join(toks), "findings": []}
        fn.__name__ = name
        return fn
    same = [mk("first", vocab[:40])] + [mk(f"echo{i}", vocab[:40]) for i in range(4)]
    s = apply(PROBES["series"], lenses=same)
    ok["planted echoes: saturation right after the first lens"] = s["stats"]["saturated_at"] == 1
    fresh = [mk(f"new{i}", vocab[i * 40:(i + 1) * 40]) for i in range(6)]
    f = apply(PROBES["series"], lenses=fresh)
    ok["planted all-new lenses: never saturates, Heaps exponent ~1"] = f["stats"]["saturated_at"] is None and f["stats"]["heaps"] > 0.95
    mixed = [mk(f"m{i}", rng.sample(vocab[:60], 30)) for i in range(8)]
    m = apply(PROBES["series"], lenses=mixed)
    ok["planted 60-word pool: novelty falls and the curve saturates"] = m["stats"]["saturated_at"] is not None and m["stats"]["units"] <= 60
    ok["units: numbers rounded to 3 significant digits, stop words dropped"] = units({"summary": "the move was 3.14159 and 3.1416"}) == {"move", "3.14"}
    real = apply(PROBES["series"], lenses="pinhole,prism,foreshortening,dutch-angle")
    ok["probe series through four real family lenses: 4 runs, curve recorded"] = real["stats"]["lenses_run"] == 4 and real["stats"]["units"] > 20
    try:
        apply(PROBES["series"], lenses=[mk("only", vocab[:5])])
        ok["planted bad input (a single lens) is refused"] = False
    except ValueError:
        ok["planted bad input (a single lens) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
