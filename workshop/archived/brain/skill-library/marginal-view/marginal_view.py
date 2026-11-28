"""marginal_view - switch a series from levels to differences and compare the story (backs the marginal-view skill).

The lens tells the story twice. Levels give the net change, the peak and the trough, and the lag-1 autocorrelation of
the levels. Differences give the share of up steps, the median step, the biggest single step and the lag-1
autocorrelation of the steps. It then lists where the stories disagree. Direction: net up while most steps are down,
or the reverse. Event: the biggest step is far from the level's peak or trough. Concentration: one step is a large
share of the net. Persistence: the levels look persistent while the steps have no memory, which is a random walk
dressed as a trend.

    python marginal_view.py <series file|numbers> [--json]
    python marginal_view.py --selftest
"""
from __future__ import annotations

import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, corr, diff, load_subject, median, report, run_cli, view  # noqa: E402

KINDS = {"series"}


def apply(subject, kind=None, **opts) -> dict:
    k, x = load_subject(subject, kind)
    if k not in KINDS or len(x) < 4:
        raise ValueError(f"marginal-view needs a series of 4+ points, got {k}")
    d = diff(x)
    net = x[-1] - x[0]
    up = sum(v > 0 for v in d) / len(d)
    big = max(range(len(d)), key=lambda i: abs(d[i]))
    peak, trough = max(range(len(x)), key=lambda i: x[i]), min(range(len(x)), key=lambda i: x[i])
    ac_lvl, ac_dif = corr(x[:-1], x[1:]), corr(d[:-1], d[1:]) if len(d) >= 4 else 0.0
    f = [{"what": f"levels say: {'up' if net > 0 else 'down' if net < 0 else 'flat'} {net:+.4g} "
                  f"({x[0]:.4g} -> {x[-1]:.4g}), peak at {peak}, trough at {trough}, lag-1 autocorr {ac_lvl:+.2f}",
          "story": "levels"},
         {"what": f"changes say: {100 * up:.0f}% of steps up, median step {median(d):+.4g}, biggest step "
                  f"{d[big]:+.4g} at {big + 1}, lag-1 autocorr {ac_dif:+.2f}", "story": "changes"}]
    clashes = []
    if net * median(d) < 0 or (net > 0 and up < 0.5) or (net < 0 and up > 0.5):
        clashes.append(("direction", f"net move is {net:+.4g} but {100 * up:.0f}% of steps go up "
                                     f"(median {median(d):+.4g}) - a few big steps carry the level"))
    if min(abs(big + 1 - peak), abs(big + 1 - trough), abs(big - peak), abs(big - trough)) > 1:
        clashes.append(("event", f"the biggest step ({d[big]:+.4g} at {big + 1}) is not at the level's peak ({peak}) "
                                 f"or trough ({trough}) - the level chart's extremes hide the real event"))
    if net and abs(d[big]) / abs(net) >= 0.5:
        clashes.append(("concentration", f"one step equals {100 * abs(d[big]) / abs(net):.0f}% of the whole net move"))
    if ac_lvl > 0.8 and abs(ac_dif) < 0.2:
        clashes.append(("persistence", f"levels look persistent (autocorr {ac_lvl:+.2f}) but steps have no memory "
                                       f"({ac_dif:+.2f}) - trend look may be a random walk"))
    for tag, w in clashes:
        f.append({"what": f"DISAGREE {tag}: {w}", "story": "clash", "tag": tag})
    return view("marginal-view", k, f, f"levels and changes disagree on {len(clashes)} of 4 counts: "
                                      f"{', '.join(t for t, _ in clashes) or 'none'}",
                net=round(net, 6), up_share=round(up, 3), biggest_step=round(d[big], 6), biggest_at=big + 1,
                clashes=[t for t, _ in clashes])


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["series"])
    ok["probe: biggest step is the -6.8 drop into point 8"] = v["stats"]["biggest_at"] == 8 and abs(v["stats"]["biggest_step"] + 6.8) < 1e-9
    ok["probe: net change matches last minus first"] = abs(v["stats"]["net"] - (109.8 - 100.0)) < 1e-9
    p = apply([10, 9.9, 9.8, 9.7, 9.6, 15, 14.9, 14.8, 14.7])
    ok["planted: up overall while most steps fall -> direction clash"] = "direction" in p["stats"]["clashes"]
    ok["planted: one step carries the net -> concentration clash"] = "concentration" in p["stats"]["clashes"]
    q = apply([1, 2, 3, 4, 5, 6, 7, 8])
    ok["planted steady line has no direction or concentration clash"] = not {"direction", "concentration"} & set(q["stats"]["clashes"])
    ok["two stories always reported first"] = [f["story"] for f in v["findings"][:2]] == ["levels", "changes"]
    try:
        apply([1.0, 2.0])
        ok["planted bad input (2 points) is refused"] = False
    except ValueError:
        ok["planted bad input (2 points) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli("marginal-view", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
