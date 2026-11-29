"""zoom-ladder - one series at power-of-two resolutions; which features appear or vanish per level (backs zoom-ladder).

    python zoom_ladder.py --selftest
    python zoom_ladder.py <file|series> [--opt dd=0.05] [--json]
"""
from __future__ import annotations

import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, diff, load_subject, median, report, run_cli, view  # noqa: E402

NAME = "zoom-ladder"


def _blocks(x: list, b: int) -> list:
    return [sum(x[i:i + b]) / len(x[i:i + b]) for i in range(0, len(x) - b + 1, b)]


def _features(y: list, dd: float) -> set:
    d = diff(y)
    out = {"trend up" if y[-1] > y[0] else "trend down" if y[-1] < y[0] else "trend flat"}
    rev = sum(1 for a, b in zip(d, d[1:]) if a * b < 0)
    if rev:
        out.add("reversals")
    if rev >= max(2, len(d) // 3):
        out.add("choppy")
    peak, mdd = y[0], 0.0
    for v in y:
        peak = max(peak, v)
        mdd = max(mdd, (peak - v) / peak if peak else 0.0)
    if mdd >= dd:
        out.add(f"drawdown >= {dd:.0%}")
    ad = [abs(v) for v in d]
    if len(ad) >= 4 and max(ad) > 4 * (median(ad) or 1e-12):
        out.add("spike")
    q = lambda i: 1 + 4 * i // len(y)  # noqa: E731
    out.add(f"high in quarter {q(y.index(max(y)))}")
    out.add(f"low in quarter {q(y.index(min(y)))}")
    return out


def apply(subject, kind=None, dd=0.05, **opts) -> dict:
    k, x = load_subject(subject, kind)
    if k != "series":
        raise ValueError(f"zoom-ladder reads a series, not {k}")
    if len(x) < 4:
        raise ValueError("zoom-ladder needs at least 4 points")
    levels, b = [], 1
    while len(x) // b >= 4:
        levels.append((b, _features(_blocks(x, b), float(dd))))
        b *= 2
    f, prev = [], None
    for b, feats in levels:
        if prev is None:
            f.append({"what": f"x{b} (raw, {len(x)} pts): " + "; ".join(sorted(feats)), "level": b})
        else:
            gone, new = sorted(prev - feats), sorted(feats - prev)
            f.append({"what": f"x{b} ({len(x) // b} pts): vanish [{', '.join(gone) or '-'}] appear [{', '.join(new) or '-'}]",
                      "level": b, "vanish": gone, "appear": new})
        prev = feats
    every = set.intersection(*(s for _, s in levels))
    only_fine = sorted(levels[0][1] - levels[-1][1])
    return view(NAME, "series", f, f"{len(levels)} levels; holds at every scale: {', '.join(sorted(every)) or 'nothing'}; "
                f"seen raw but gone at x{levels[-1][0]}: {', '.join(only_fine) or 'nothing'}",
                levels=[b for b, _ in levels], every=sorted(every), raw_only=only_fine)


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["series"])
    ok["probe: ladder x1 x2 x4 (24 points)"] = p["stats"]["levels"] == [1, 2, 4]
    ok["probe: 'trend up' survives every scale"] = "trend up" in p["stats"]["every"]
    ok["probe: the 7% dip drawdown is seen raw"] = "drawdown >= 5%" in p["findings"][0]["what"]
    ramp = [100.0 + i for i in range(32)]
    ramp[13] = 140.0
    r = apply(ramp)
    ok["planted one-bar spike shows raw and vanishes when coarsened"] = (
        "spike" in r["stats"]["raw_only"] and "spike" not in r["stats"]["every"])
    saw = [100.0 + (i % 2) * 3 for i in range(32)]
    s = apply(saw)
    ok["planted sawtooth: 'choppy' at x1 is gone by x2"] = "choppy" in s["findings"][1]["vanish"]
    try:
        apply(PROBES["text"])
        ok["planted bad input (text) is refused"] = False
    except ValueError:
        ok["planted bad input (text) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
