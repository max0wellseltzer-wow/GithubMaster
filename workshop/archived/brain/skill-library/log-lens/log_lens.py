"""log_lens - view values on a log scale to separate multiplicative from additive change (backs the log-lens skill).

Additive change means fixed-size steps, so the raw step size does not depend on the level. Multiplicative change
means percent-like steps, so the log step size does not depend on the level. The lens measures corr(|step|, level)
on both scales; the scale whose step sizes are level-free names the process. A straight-line fit on each scale (R^2)
backs it up. The verdict is honest about range: below max/min = 1.5 the two scales look alike and the lens says
INDISTINGUISHABLE. It also lists the top moves by absolute size and by percent size, which disagree on a long climb.

    python log_lens.py <positive series> [--json]
    python log_lens.py --selftest
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, corr, diff, load_subject, report, run_cli, view  # noqa: E402

KINDS = {"series"}


def r2_line(y):
    t = list(range(len(y)))
    r = corr(t, y)
    return r * r


def apply(subject, kind=None, top=3, **opts) -> dict:
    k, x = load_subject(subject, kind)
    if k not in KINDS or len(x) < 6:
        raise ValueError(f"log-lens needs a series of 6+ points, got {k}")
    if min(x) <= 0:
        raise ValueError("log scale needs strictly positive values")
    lx = [math.log(v) for v in x]
    d, ld = diff(x), diff(lx)
    c_raw, c_log = corr([abs(v) for v in d], x[:-1]), corr([abs(v) for v in ld], x[:-1])
    r2_raw, r2_log = r2_line(x), r2_line(lx)
    ratio = max(x) / min(x)
    if ratio < 1.5:
        verdict = "INDISTINGUISHABLE"
    elif abs(c_log) + 0.2 < abs(c_raw):
        verdict = "MULTIPLICATIVE"
    elif abs(c_raw) + 0.2 < abs(c_log):
        verdict = "ADDITIVE"
    else:
        verdict = "MIXED"
    n = int(top)
    abs_top = sorted(range(len(d)), key=lambda i: -abs(d[i]))[:n]
    pct_top = sorted(range(len(d)), key=lambda i: -abs(ld[i]))[:n]
    f = [{"what": f"range max/min = {ratio:.3g}; |step| vs level: raw corr {c_raw:+.2f}, log corr {c_log:+.2f}",
          "c_raw": round(c_raw, 3), "c_log": round(c_log, 3)},
         {"what": f"straight-line fit R^2: raw {r2_raw:.3f}, log {r2_log:.3f} "
                  f"({'log' if r2_log > r2_raw else 'raw'} scale is straighter)", "r2_raw": round(r2_raw, 4),
          "r2_log": round(r2_log, 4)},
         {"what": f"top {n} moves by size: steps {[i + 1 for i in abs_top]}; by percent: steps {[i + 1 for i in pct_top]}"
                  + ("" if set(abs_top) == set(pct_top) else " - the two scales rank the big moves differently"),
          "abs_top": [i + 1 for i in abs_top], "pct_top": [i + 1 for i in pct_top]}]
    return view("log-lens", k, f, f"{verdict} change (range x{ratio:.3g}); total log change {lx[-1] - lx[0]:+.3f} "
                                  f"= {100 * (math.exp(lx[-1] - lx[0]) - 1):+.1f}%", verdict=verdict, ratio=round(ratio, 4))


def _selftest() -> bool:
    import random
    ok = {}
    v = apply(PROBES["series"])
    ok["probe: range 1.13x is too narrow to tell (INDISTINGUISHABLE)"] = v["stats"]["verdict"] == "INDISTINGUISHABLE"
    ok["probe: biggest move by size and by percent is the drop at step 8"] = (
        v["findings"][2]["abs_top"][0] == 8 and v["findings"][2]["pct_top"][0] == 8)
    rng = random.Random("log-lens/selftest")
    geo, add = [1.0], [1.0]
    for _ in range(100):
        geo.append(geo[-1] * (1.05 + rng.gauss(0, 0.03)))
        add.append(add[-1] + 1.0 + rng.gauss(0, 0.4))
    ok["planted geometric growth reads MULTIPLICATIVE"] = apply(geo)["stats"]["verdict"] == "MULTIPLICATIVE"
    ok["planted fixed-step growth reads ADDITIVE"] = apply(add)["stats"]["verdict"] == "ADDITIVE"
    ok["planted geometric growth is straighter on the log scale"] = (
        apply(geo)["findings"][1]["r2_log"] > apply(geo)["findings"][1]["r2_raw"])
    for bad, name in (([1, 2, 0, 3, 4, 5], "a zero"), (PROBES["text"], "text")):
        try:
            apply(bad)
            ok[f"planted bad input ({name}) is refused"] = False
        except ValueError:
            ok[f"planted bad input ({name}) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli("log-lens", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
