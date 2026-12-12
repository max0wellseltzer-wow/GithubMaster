"""saccade-scan - a scanpath over a series: jump to the largest changes in order and dwell there (backs saccade-scan).

    python saccade_scan.py --selftest
    python saccade_scan.py <file|series> [--opt n=5 --opt dwell=2] [--json]
Fixations are chosen greedily by |change| with neighbours inside the dwell window suppressed (non-max suppression).
"""
from __future__ import annotations

import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, diff, load_subject, mean, report, run_cli, sd, view  # noqa: E402

NAME = "saccade-scan"


def apply(subject, kind=None, n=5, dwell=2, **opts) -> dict:
    k, x = load_subject(subject, kind)
    if k != "series":
        raise ValueError(f"saccade-scan reads a series, not {k}")
    if len(x) < 4:
        raise ValueError("saccade-scan needs at least 4 points")
    n, dwell = max(1, int(n)), max(0, int(dwell))
    d = diff(x)
    order = sorted(range(len(d)), key=lambda i: (-abs(d[i]), i))
    fix, blocked = [], set()
    for i in order:
        if len(fix) >= n:
            break
        if i in blocked:
            continue
        fix.append(i)
        blocked.update(range(i - dwell, i + dwell + 1))
    gvol = sd(d) or 1e-12
    total_var = sum(abs(v) for v in d) or 1e-12
    f, path, covered = [], 0, set()
    for step, i in enumerate(fix):
        bar = i + 1
        lo, hi = max(0, i - dwell), min(len(d), i + dwell + 1)
        win = d[lo:hi]
        covered.update(range(lo, hi))
        jump = abs(bar - (fix[step - 1] + 1)) if step else bar
        path += jump
        lvol = sd(win) if len(win) > 1 else abs(win[0])
        f.append({"what": f"fixation {step + 1}: bar {bar} (change {d[i]:+.4g}) after a {jump}-bar saccade; dwell "
                          f"[{lo + 1}..{hi}] net {sum(win):+.4g}, local vol {lvol / gvol:.1f}x global", "bar": bar})
    captured = sum(abs(d[i]) for i in covered) / total_var
    back = sum(1 for a, b in zip(fix, fix[1:]) if b < a)
    return view(NAME, "series", f, f"{len(fix)} fixations, path {path} bars ({back} regressive jumps); dwell windows cover "
                f"{len(covered) / len(d):.0%} of bars but {captured:.0%} of total movement",
                fixations=[i + 1 for i in fix], path=path, captured=round(captured, 4),
                coverage=round(len(covered) / len(d), 4), mean_step=mean(d))


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["series"])
    ok["probe: first fixation is the bar-8 drop"] = p["stats"]["fixations"][0] == 8
    ok["probe: fixations never sit inside each other's dwell window"] = all(
        abs(a - b) > 2 for i, a in enumerate(p["stats"]["fixations"]) for b in p["stats"]["fixations"][i + 1:])
    p2 = apply(PROBES["series"], n=2, dwell=1)
    ok["probe (2 fixations): dwell windows capture more movement than their share of bars"] = (
        p2["stats"]["captured"] > p2["stats"]["coverage"])
    flat = [100.0 + 0.1 * (i % 3) for i in range(40)]
    flat[10] += 5
    flat[30] -= 8
    q = apply(flat, n=2, dwell=1)
    ok["planted jumps: the scanpath lands on 30-31 first, then 10-11"] = q["stats"]["fixations"][0] in (30, 31) and q["stats"]["fixations"][1] in (10, 11)
    ok["planted jumps: the second jump is regressive (backwards)"] = "1 regressive" in q["summary"]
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
