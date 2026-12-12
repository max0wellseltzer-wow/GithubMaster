"""spotlight - rank items by one attribute, show the lit top-k, measure the mass left in the dark (backs spotlight).

    python spotlight.py --selftest
    python spotlight.py <items.json|table.csv> [--opt attr=sharpe --opt k=2] [--json]
"""
from __future__ import annotations

import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, load_subject, report, run_cli, view  # noqa: E402

NAME = "spotlight"


def _num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def apply(subject, kind=None, attr=None, k=None, **opts) -> dict:
    kd, rows = load_subject(subject, kind)
    if kd not in ("items", "table") or not rows:
        raise ValueError(f"spotlight reads items or a table, not {kd}")
    numeric = [c for c in rows[0] if all(_num(r.get(c)) for r in rows)]
    attr = attr or (numeric[0] if numeric else None)
    if attr not in numeric:
        raise ValueError(f"attribute {attr!r} is not numeric in every row (numeric: {numeric})")
    label = next((c for c in rows[0] if not _num(rows[0][c])), None)
    name = (lambda r: str(r[label])) if label else (lambda r: f"row{rows.index(r)}")
    k = int(k) if k else max(1, round(len(rows) * 0.2 + 0.49))
    ranked = sorted(rows, key=lambda r: -r[attr])
    lit, dark = ranked[:k], ranked[k:]
    tot = sum(abs(r[attr]) for r in rows) or 1.0
    dark_mass = sum(abs(r[attr]) for r in dark) / tot
    f = [{"what": f"lit #{i + 1} {name(r)} {attr}={r[attr]:g}", "zone": "lit"} for i, r in enumerate(lit)]
    f.append({"what": f"dark: {len(dark)} of {len(rows)} items hold {dark_mass:.0%} of total |{attr}| "
                      f"({', '.join(name(r) for r in dark)})", "zone": "dark"})
    hidden = []
    for c in numeric:
        if c == attr:
            continue
        for side, pick in (("max", max), ("min", min)):
            best = pick(rows, key=lambda r: r[c])
            if best in dark:
                hidden.append(f"{side} {c}")
                f.append({"what": f"in the dark: {name(best)} holds the {side} {c} ({best[c]:g})", "zone": "hidden"})
    return view(NAME, kd, f, f"spotlight on {attr} top {k}: {dark_mass:.0%} of the mass and {len(hidden)} other-attribute "
                f"extremes sit in the dark", attr=attr, k=k, dark_mass=round(dark_mass, 4), hidden=hidden,
                lit=[name(r) for r in lit])


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["items"], attr="sharpe", k=2)
    ok["probe: lit = trend, momentum"] = p["stats"]["lit"] == ["trend", "momentum"]
    ok["probe: dark mass = 1.3/3.3"] = abs(p["stats"]["dark_mass"] - round(1.3 / 3.3, 4)) < 1e-9
    ok["probe: pm-calibration's min drawdown and reversion's max turnover are in the dark"] = (
        "min drawdown" in p["stats"]["hidden"] and "max turnover" in p["stats"]["hidden"])
    heavy = [{"name": f"s{i}", "pnl": v} for i, v in enumerate([50.0] + [1.0] * 50)]
    h = apply(heavy, attr="pnl", k=1)
    ok["planted long tail: one star lit, 50% of the mass still in the dark"] = abs(h["stats"]["dark_mass"] - 0.5) < 1e-9
    ok["default attr is the first numeric column and k is 20% rounded up"] = (
        apply(PROBES["items"])["stats"]["attr"] == "sharpe" and apply(PROBES["items"])["stats"]["k"] == 1)
    try:
        apply(PROBES["items"], attr="name")
        ok["planted bad input (non-numeric attribute) is refused"] = False
    except ValueError:
        ok["planted bad input (non-numeric attribute) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
