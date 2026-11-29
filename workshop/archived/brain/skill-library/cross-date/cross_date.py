"""cross_date.py - date an undated stretch of a series against a dated master, as dendrochronologists date a beam.

A beam's ring widths are slid along a master chronology; the offset where the wiggles line up gives each ring its
year. Here the "beam" is a run of values with lost or untrusted timestamps (an export, a pasted column, a log
without dates) and the master is a dated series of the same quantity. Steps:
  1. both become first differences (or log returns with --log), so level shifts and units do not matter;
  2. every offset is scored by Pearson correlation of the segment's differences with the master's;
  3. best offset, the runner-up outside +-guard steps, the margin between them;
  4. a null: the segment's differences shuffled --null times, the best correlation of each shuffle over ALL
     offsets; p = (1 + shuffles that matched or beat the real best) / (1 + shuffles).
Verdict DATED (p <= --alpha and margin >= --min-margin), AMBIGUOUS (significant but a second offset is as good:
repeating pattern) or UNDATED.

    python cross_date.py MASTER.csv SEGMENT.txt [--time-col time --value-col close] [--seg-col close] [--log]
                         [--null 200] [--seed 3] [--alpha 0.01] [--min-margin 0.1] [--guard 5]
    python cross_date.py --selftest
MASTER: CSV with a time column and a value column. SEGMENT: one number per line, or a CSV with --seg-col.
Exit 0 DATED, 1 AMBIGUOUS / UNDATED, 2 bad input.
"""
from __future__ import annotations

import argparse
import csv
import math
import random
import sys
from pathlib import Path


def diffs(xs, log=False):
    if log:
        if min(xs) <= 0:
            raise ValueError("--log needs positive values")
        return [math.log(b / a) for a, b in zip(xs, xs[1:])]
    return [b - a for a, b in zip(xs, xs[1:])]


def corr(a, b):
    n = len(a)
    ma, mb = sum(a) / n, sum(b) / n
    sab = saa = sbb = 0.0
    for x, y in zip(a, b):
        dx, dy = x - ma, y - mb
        sab += dx * dy
        saa += dx * dx
        sbb += dy * dy
    return sab / math.sqrt(saa * sbb) if saa > 0 and sbb > 0 else 0.0


def scan(master_d, seg_d):
    L = len(seg_d)
    return [corr(seg_d, master_d[o:o + L]) for o in range(len(master_d) - L + 1)]


def cross_date(master, segment, log=False, null=200, seed=3, guard=5, alpha=0.01, min_margin=0.1):
    """Pure core. master, segment: value lists. Offsets are indices into master (segment[0] <-> master[offset])."""
    if 1.0 / (1 + null) > alpha:
        raise ValueError(f"{null} shuffles cannot reach p <= {alpha}; use --null >= {math.ceil(1 / alpha) - 1}")
    md, sd = diffs(master, log), diffs(segment, log)
    if len(sd) < 3 or len(sd) > len(md):
        raise ValueError(f"segment of {len(segment)} values cannot be placed in a master of {len(master)}")
    scores = scan(md, sd)
    best = max(range(len(scores)), key=lambda o: scores[o])
    others = [scores[o] for o in range(len(scores)) if abs(o - best) > guard]
    runner = max(others) if others else -1.0
    rng = random.Random(seed)
    beat = 0
    for _ in range(null):
        sh = sd[:]
        rng.shuffle(sh)
        if max(scan(md, sh)) >= scores[best]:
            beat += 1
    p = (1 + beat) / (1 + null)
    margin = scores[best] - runner
    verdict = ("DATED" if margin >= min_margin else "AMBIGUOUS") if p <= alpha else "UNDATED"
    return {"offset": best, "r": scores[best], "runner_up_r": runner, "margin": margin, "p": p, "verdict": verdict}


def load_master(path, time_col=None, value_col=None):
    with open(path, encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    if not rows:
        raise ValueError(f"{path}: empty")
    cols = list(rows[0])
    tc = time_col or next((c for c in cols if c.lower() in ("time", "date", "datetime", "timestamp", "ts")), cols[0])
    vc = value_col or next((c for c in cols if c.lower() in ("close", "value")), cols[-1])
    return [r[tc] for r in rows], [float(r[vc]) for r in rows]


def load_segment(path, col=None):
    text = Path(path).read_text(encoding="utf-8-sig")
    if col:
        return [float(r[col]) for r in csv.DictReader(text.splitlines()) if r.get(col, "").strip()]
    return [float(l) for l in text.splitlines() if l.strip() and not l.lstrip().startswith("#")]


def _selftest() -> int:
    import tempfile
    ok = True

    def check(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    rng = random.Random(42)
    master = [100.0]
    for _ in range(399):
        master.append(master[-1] + rng.gauss(0, 1))
    seg = [x * 2 + 50 + rng.gauss(0, 0.3) for x in master[173:173 + 40]]     # other units, a level shift, noise
    r = cross_date(master, seg, null=60, alpha=0.05)
    check("finds the true offset through scale, shift and noise", r["offset"] == 173)
    check("dated; p counts the real match itself (1/61)", r["verdict"] == "DATED" and r["p"] == 1 / 61)
    check("a segment at the very end of the master is reachable",
          cross_date(master, master[-40:], null=20, alpha=0.05)["offset"] == 360)
    smooth_noise = [rng.gauss(0, 1) for _ in range(410)]
    smooth = [0.0]
    for i in range(400):
        smooth.append(smooth[-1] + sum(smooth_noise[i:i + 6]))                 # autocorrelated steps
    sm = cross_date(smooth, smooth[200:260], null=20, alpha=0.05, guard=8)
    check("runner-up skips the +-guard neighbours of the best offset", sm["offset"] == 200 and sm["runner_up_r"] < 0.8)
    check("log differences are log ratios", diffs([1.0, 2.0, 4.0], log=True) == [math.log(2), math.log(2)])
    noise = [rng.gauss(0, 1) for _ in range(40)]
    u = cross_date(master, noise, null=60, alpha=0.05)
    check("pure noise is UNDATED", u["verdict"] == "UNDATED")
    period = [math.sin(i * 2 * math.pi / 20) for i in range(200)]
    a = cross_date(period, period[40:80], null=30, guard=3, alpha=0.05)
    check("a repeating pattern is AMBIGUOUS, not DATED", a["verdict"] == "AMBIGUOUS" and a["margin"] < 0.1)
    check("log returns are scale-free", cross_date([math.exp(x / 100) for x in master],
                                                   [3 * math.exp(x / 100) for x in master[50:90]],
                                                   log=True, null=20, alpha=0.05)["offset"] == 50)
    check("corr of identical is 1, of a flat series 0", abs(corr([1, 2, 4], [1, 2, 4]) - 1) < 1e-12
          and corr([1, 1, 1], [1, 2, 3]) == 0.0)
    check("seed makes p reproducible", cross_date(master, noise, null=20, seed=9, alpha=0.05)["p"]
          == cross_date(master, noise, null=20, seed=9, alpha=0.05)["p"])
    try:
        cross_date(master, seg, null=50, alpha=0.01)
        check("refuses a null too small to reach alpha", False)
    except ValueError as e:
        check("refuses a null too small to reach alpha", "cannot reach" in str(e))
    try:
        cross_date(master[:10], seg, null=20, alpha=0.05)
        check("refuses a segment longer than the master", False)
    except ValueError as e:
        check("refuses a segment longer than the master", "cannot be placed" in str(e))
    with tempfile.TemporaryDirectory() as td:
        m, s = Path(td) / "m.csv", Path(td) / "s.txt"
        m.write_bytes(("time,close\r\n" + "".join(f"2026-10-{1 + i // 24:02d}T{i % 24:02d}:00Z,{v}\r\n"
                                                 for i, v in enumerate(master[:120]))).encode())
        s.write_bytes(("# pasted\n" + "\n".join(str(v) for v in master[60:90])).encode())
        times, vals = load_master(m)
        check("loads CSV master and plain segment", len(vals) == 120 and len(load_segment(s)) == 30
              and times[60] == "2026-10-03T12:00Z")
        check("cli exit 0 and dated", main([str(m), str(s), "--null", "30", "--alpha", "0.05"]) == 0)
    print("SELFTEST", "OK" if ok else "FAILED")
    return 0 if ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("master", nargs="?")
    ap.add_argument("segment", nargs="?")
    ap.add_argument("--time-col")
    ap.add_argument("--value-col")
    ap.add_argument("--seg-col")
    ap.add_argument("--log", action="store_true")
    ap.add_argument("--null", type=int, default=200)
    ap.add_argument("--seed", type=int, default=3)
    ap.add_argument("--alpha", type=float, default=0.01)
    ap.add_argument("--min-margin", type=float, default=0.1)
    ap.add_argument("--guard", type=int, default=5)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return _selftest()
    if not (a.master and a.segment):
        ap.error("MASTER and SEGMENT required")
    try:
        times, vals = load_master(a.master, a.time_col, a.value_col)
        seg = load_segment(a.segment, a.seg_col)
        r = cross_date(vals, seg, a.log, a.null, a.seed, a.guard, a.alpha, a.min_margin)
    except (ValueError, OSError, KeyError) as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2
    o = r["offset"]
    print(f"{r['verdict']}: segment of {len(seg)} values starts at master row {o} ({times[o]}) and ends at "
          f"{times[o + len(seg) - 1]}")
    print(f"  r = {r['r']:.3f}, runner-up r = {r['runner_up_r']:.3f} (margin {r['margin']:.3f}), "
          f"p = {r['p']:.4f} from {a.null} shuffles")
    return 0 if r["verdict"] == "DATED" else 1


if __name__ == "__main__":
    sys.exit(main())
