"""rear-view-mirror - judge from only the last N events, then check the whole record (backs rear-view-mirror).

    python rear_view_mirror.py --selftest
    python rear_view_mirror.py <file|series> [--json] [--opt n=5] [--opt on=levels|changes]
The series is read as events: its changes when it is a level series (all positive and wandering), else as given
(returns, P&L per trade). For each window N in a ladder (3, 5, 8, 13, 21, ... below the full length) the verdict is
direction (sign of the mean), win rate (share > 0) and volatility (sd). Each is compared with the full-history
verdict: a FLIP is a direction change, a win rate on the other side of 50%, or a volatility ratio outside
0.67-1.5. The view names the windows that mislead and the shortest N from which every longer window agrees.
"""
from __future__ import annotations

import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, diff, load_subject, mean, report, run_cli, sd, view  # noqa: E402

NAME = "rear-view-mirror"


def verdict(e: list) -> dict:
    m = mean(e)
    return {"dir": "up" if m > 0 else "down" if m < 0 else "flat", "mean": m,
            "win": sum(v > 0 for v in e) / len(e), "vol": sd(e)}


def apply(subject, kind=None, **opts) -> dict:
    k, x = load_subject(subject, kind or ("series" if isinstance(subject, (list, tuple)) else None))
    if k != "series":
        raise ValueError(f"{NAME} reads a series, not {k}")
    on = str(opts.get("on", "auto"))
    if on == "changes" or (on == "auto" and min(x) > 0 and sd(diff(x)) < 0.6 * sd(x)):
        ev, on = diff(x), "changes"
    else:
        ev, on = list(x), "values"
    if len(ev) < 6:
        raise ValueError(f"{NAME} needs >= 6 events, got {len(ev)}")
    full = verdict(ev)
    ladder, a, b = [], 3, 5
    while a < len(ev):
        ladder.append(a)
        a, b = b, a + b
    if "n" in opts:
        ladder = sorted(set(ladder) | {int(opts["n"])})
    f, flips = [], []
    for n in ladder:
        v = verdict(ev[-n:])
        why = []
        if v["dir"] != full["dir"]:
            why.append(f"direction {v['dir']} vs {full['dir']}")
        if (v["win"] - 0.5) * (full["win"] - 0.5) < 0:
            why.append(f"win rate {v['win']:.0%} vs {full['win']:.0%}")
        ratio = v["vol"] / full["vol"] if full["vol"] else 1.0
        if not 0.67 <= ratio <= 1.5:
            why.append(f"volatility x{ratio:.2f}")
        if why:
            flips.append(n)
        f.append({"what": f"last {n:>3}: {v['dir']:4s} mean {v['mean']:+.3g}, win {v['win']:.0%}, vol x{ratio:.2f} -> "
                          + ("FLIPS: " + "; ".join(why) if why else "agrees"), "n": n, "flip": bool(why),
                  "why": why, "mean": round(v["mean"], 6), "win": round(v["win"], 4)})
    settle = next((n for n in ladder if all(m not in flips for m in ladder if m >= n)), None)
    f.append({"what": f"full {len(ev)}: {full['dir']} mean {full['mean']:+.3g}, win {full['win']:.0%}, vol {full['vol']:.3g}"})
    return view(NAME, "series", f, f"{len(flips)}/{len(ladder)} rear-view windows mislead {flips}; "
                f"trust the mirror from N={settle} on" if settle else f"every window up to {ladder[-1]} misleads",
                on=on, flips=flips, settle_n=settle, full_dir=full["dir"])


def _selftest() -> bool:
    import random
    ok = {}
    p = apply(PROBES["series"])
    ok["probe: price levels are read as changes and the full verdict is up"] = p["stats"]["on"] == "changes" and p["stats"]["full_dir"] == "up"
    ok["probe: ladder windows 3, 5, 8, 13, 21 are judged"] = [d["n"] for d in p["findings"] if "n" in d] == [3, 5, 8, 13, 21]
    rng = random.Random("rear-view-mirror/selftest")
    ev = [abs(rng.gauss(1, 0.3)) for _ in range(60)] + [-1.0, -1.2, -0.8, -1.1, -0.9]
    q = apply(ev, on="values")
    ok["planted: 60 up events then 5 down - last 3 and last 5 flip direction"] = {3, 5} <= set(q["stats"]["flips"]) and \
        "direction down vs up" in q["findings"][0]["what"]
    ok["planted: long windows agree, so the mirror settles at some N > 5"] = q["stats"]["settle_n"] and q["stats"]["settle_n"] > 5
    calm = apply([1.0, -1.0] * 20, on="values")
    ok["alternating +1/-1 series: no window is flagged for volatility"] = all(
        "volatility" not in w for d in calm["findings"] for w in d.get("why", []))
    ok["--opt n adds a custom window"] = 7 in [d["n"] for d in apply(ev, on="values", n=7)["findings"] if "n" in d]
    for bad in ([1.0, 2.0, 3.0], PROBES["text"]):
        try:
            apply(bad)
            ok[f"planted bad input ({type(bad).__name__}) is refused"] = False
        except ValueError:
            ok[f"planted bad input ({type(bad).__name__}) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
