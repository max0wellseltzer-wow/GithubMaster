"""order_of_magnitude - round every number to its power of ten and list distinctions that vanish
(backs the order-of-magnitude skill).

Each number is snapped to the nearest power of ten in log space: log10(3.4) = 0.53 rounds to 10^1, while
log10(2.9) = 0.46 rounds to 10^0, so the class line sits at sqrt(10) = 3.16. Signs are kept and zero stays zero. Two numbers that differed and now share a class are a VANISHED
distinction. Two in different classes are a SURVIVING one. Text uses every number in it, a series uses its values,
and items use each numeric column, where the question is whether the column's ranking survives the coarse view.

    python order_of_magnitude.py <file|text|series|items.json> [--json]
    python order_of_magnitude.py --selftest
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, load_subject, numbers_with_units, report, run_cli, view  # noqa: E402

KINDS = {"text", "series", "items", "table"}


def oom(v: float) -> int | None:
    """Exponent of the nearest power of ten in log space (None for zero)."""
    return None if v == 0 else round(math.log10(abs(v)))


def klass(v: float) -> str:
    e = oom(v)
    return "0" if e is None else ("-" if v < 0 else "") + f"1e{e}"


def collapse(vals: list, labels: list) -> dict:
    classes = {}
    for v, lab in zip(vals, labels):
        classes.setdefault(klass(v), []).append((v, lab))
    distinct = sorted(set(vals))
    pairs = [(a, b) for i, a in enumerate(distinct) for b in distinct[i + 1:]]
    lost = [(a, b) for a, b in pairs if klass(a) == klass(b)]
    return {"classes": classes, "pairs": len(pairs), "lost": lost}


def apply(subject, kind=None, **opts) -> dict:
    k, val = load_subject(subject, kind)
    if k not in KINDS:
        raise ValueError(f"order-of-magnitude reads text, a series or items, not {k}")
    groups = {}
    if k == "text":
        nums = numbers_with_units(val)
        groups["text"] = ([v for v, _, _ in nums], [f"{v:g}{u}" for v, u, _ in nums])
    elif k == "series":
        groups["series"] = (list(val), [f"#{i}" for i in range(len(val))])
    else:
        num = [c for c in val[0] if all(isinstance(r.get(c), (int, float)) and not isinstance(r.get(c), bool) for r in val)]
        key = next((c for c in val[0] if c not in num), None)
        labels = [str(r[key]) if key else f"#{i}" for i, r in enumerate(val)]
        for c in num:
            groups[c] = ([r[c] for r in val], labels)
    if not any(len(set(v)) >= 2 for v, _ in groups.values()):
        raise ValueError("need at least two different numbers")
    findings, tot_pairs, tot_lost = [], 0, 0
    for g, (vals, labels) in groups.items():
        c = collapse(vals, labels)
        tot_pairs += c["pairs"]
        tot_lost += len(c["lost"])
        for cl, members in sorted(c["classes"].items(), key=lambda kv: -len(kv[1])):
            if len({v for v, _ in members}) > 1:
                findings.append({"what": f"{g} {cl}: {', '.join(lab for _, lab in members[:8])} become one "
                                         f"(raw {min(v for v, _ in members):g} to {max(v for v, _ in members):g})",
                                 "group": g, "class": cl, "members": len(members)})
        if len(c["classes"]) > 1:
            findings.append({"what": f"{g}: survives as {len(c['classes'])} magnitude classes "
                                     f"({', '.join(sorted(c['classes'], key=lambda s: (s.startswith('-'), s)))})",
                             "group": g, "classes": len(c["classes"])})
        else:
            findings.append({"what": f"{g}: everything collapses into one class - no distinction survives at this scale",
                             "group": g, "classes": 1})
    frac = tot_lost / tot_pairs if tot_pairs else 0.0
    return view("order-of-magnitude", k, findings, f"{tot_lost} of {tot_pairs} distinctions ({100 * frac:.0f}%) vanish "
                                                  f"at power-of-ten resolution", lost=tot_lost, pairs=tot_pairs)


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["series"])
    ok["probe series: every point is ~1e2, all distinctions vanish"] = v["stats"]["lost"] == v["stats"]["pairs"] > 0
    t = apply(PROBES["text"])
    ok["probe text: 3.4 and 5 share 1e1 (log10 0.53, 0.70)"] = any(f.get("class") == "1e1" for f in t["findings"])
    ok["klass helper: 2.9 -> 1e0, 3.4 -> 1e1, -0.04 -> -1e-1, 0 -> 0"] = (
        klass(2.9) == "1e0" and klass(3.4) == "1e1" and klass(-0.04) == "-1e-1" and klass(0) == "0")
    p = apply([1.0, 1.2, 100.0, 120.0, 0.0])
    ok["planted: 1 vs 1.2 and 100 vs 120 vanish, the 3 classes survive"] = (
        p["stats"]["lost"] == 2 and any(f.get("classes") == 3 for f in p["findings"]))
    it = apply(PROBES["items"])
    ok["probe items: drawdown 0.05-0.30 collapse into 1e-1, 0.35 (log10 -0.46) alone in 1e0"] = any(
        f.get("group") == "drawdown" and f.get("class") == "1e-1" and f.get("members") == 4 for f in it["findings"]) and any(
        f.get("group") == "drawdown" and f.get("classes") == 2 for f in it["findings"])
    try:
        apply([5.0, 5.0, 5.0])
        ok["planted bad input (all equal numbers) is refused"] = False
    except ValueError:
        ok["planted bad input (all equal numbers) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli("order-of-magnitude", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
