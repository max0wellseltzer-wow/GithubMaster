"""panorama - stitch adjacent windows into one wide view and score each seam (backs the panorama skill).

Series: cut into windows of `w` bars (default n/4, min 3), then at every boundary compare the step across the join
with the steps inside the windows (robust z = |join step - median step| / (1.4826 * MAD)) and the shift in window
means; a seam is a join that steps like nothing inside. Text: chunks are paragraphs (blank line or '---'), or pairs
of sentences if there is only one paragraph; a seam is a join whose neighbours share few content words, scored as
1 - Jaccard overlap, flagged when no content word carries across.

    python panorama.py --selftest
    python panorama.py <series.csv|notes.md> [--opt w=6 --opt z=3] [--json]
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, STOP, diff, load_subject, mad, mean, median, report, run_cli, sentences, view, words  # noqa: E402

NAME = "panorama"
KINDS = {"series", "text"}


def _series(x, w, zcut):
    w = int(w) if w else max(3, len(x) // 4)
    starts = list(range(0, len(x), w))
    if len(starts) < 2 or len(x) - starts[-1] < 2:
        starts = starts[:-1] if len(starts) > 2 else starts
    if len(starts) < 2:
        raise ValueError(f"need >= 2 windows of {w} bars")
    joins = starts[1:]
    inner = [d for i, d in enumerate(diff(x)) if i + 1 not in joins]
    m, s = median(inner), 1.4826 * mad(inner) or 1e-12
    wins = [x[a:b] for a, b in zip(starts, joins + [len(x)])]
    f, seams = [], []
    for k, j in enumerate(joins):
        step = x[j] - x[j - 1]
        z = abs(step - m) / s
        shift = mean(wins[k + 1]) - mean(wins[k])
        if z >= zcut:
            seams.append(j)
        f.append({"what": f"join at bar {j}: step {step:+.4g} is {z:.1f} robust z vs inner steps, window mean shifts "
                          f"{shift:+.4g} ({'SEAM' if z >= zcut else 'smooth'})", "at": j, "z": round(z, 3)})
    f.sort(key=lambda d: -d["z"])
    return f, (f"{len(wins)} windows of {w} stitched: {len(seams)} of {len(joins)} joins are seams"
               + (f" (worst at bar {f[0]['at']}, z {f[0]['z']:.1f})" if f else "")), dict(w=w, joins=joins, seams=seams)


def _text(t):
    chunks = [c.strip() for c in re.split(r"\n\s*\n|\n\s*-{3,}\s*\n", t) if c.strip()]
    if len(chunks) < 2:
        s = sentences(t)
        chunks = [" ".join(s[i:i + 2]) for i in range(0, len(s), 2)]
    if len(chunks) < 2:
        raise ValueError("panorama needs >= 2 chunks (paragraphs or sentences)")
    bags = [{w for w in words(c) if w not in STOP and len(w) > 2} for c in chunks]
    f, seams = [], []
    for k in range(len(chunks) - 1):
        a, b = bags[k], bags[k + 1]
        jac = len(a & b) / max(1, len(a | b))
        if not a & b:
            seams.append(k + 1)
        f.append({"what": f"join {k}->{k + 1}: {1 - jac:.0%} seam, carried {sorted(a & b)[:5] or 'nothing'}; next opens "
                          f"'{chunks[k + 1][:50]}'", "at": k + 1, "seam": round(1 - jac, 4)})
    f.sort(key=lambda d: -d["seam"])
    return f, f"{len(chunks)} chunks stitched: {len(seams)} of {len(chunks) - 1} joins carry no content word across", dict(
        chunks=len(chunks), seams=seams)


def apply(subject, kind=None, w=None, z=3.0, **opts) -> dict:
    kd, val = load_subject(subject, kind)
    if kd == "series":
        f, s, st = _series(val, w, float(z))
    elif kd == "text":
        f, s, st = _text(val)
    else:
        raise ValueError(f"panorama reads a series or a text, not {kd}")
    return view(NAME, kd, f, s, **st)


def _selftest() -> bool:
    import random
    rnd = random.Random("panorama/selftest")
    ok = {}
    p = apply(PROBES["series"])
    ok["probe series: 4 windows of 6, joins at 6/12/18"] = p["stats"]["joins"] == [6, 12, 18]
    ok["probe series: the 105 -> 98.2 drop sits inside window 2, not on a join"] = 8 not in p["stats"]["joins"]
    walk, v = [], 100.0
    for i in range(40):
        v += rnd.gauss(0, 0.5) + (25.0 if i == 20 else 0.0)
        walk.append(v)
    pl = apply(walk, w=10)
    ok["planted splice at bar 20 is the only seam"] = pl["stats"]["seams"] == [20]
    sm = apply([100.0 + 0.3 * i + rnd.gauss(0, 0.2) for i in range(40)], w=10)
    ok["planted smooth trend has no seams"] = sm["stats"]["seams"] == []
    t = apply("The trend filter cut drawdown on crypto.\n\nThe trend filter also cut drawdown on equities.\n\n"
              "Lunch menu: soup and bread today.")
    ok["planted text: the off-topic paragraph is the one seam"] = t["stats"]["seams"] == [2]
    ok["probe text splits into sentence pairs and scores every join"] = len(apply(PROBES["text"])["findings"]) >= 2
    try:
        apply(PROBES["items"])
        ok["planted bad input (items) is refused"] = False
    except ValueError:
        ok["planted bad input (items) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
