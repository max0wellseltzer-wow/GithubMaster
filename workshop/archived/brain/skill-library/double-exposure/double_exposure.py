"""double_exposure - overlay two periods of one subject on one frame and light up what differs (backs double-exposure).

Series: cut at `split` (default the middle), rebase both periods to 100 at their own start so the shapes lie on top
of each other, report the positions where the two exposures part most, and a two-sample KS distance between their
step distributions (plus step mean / volatility for each). Text: cut at a line of '---' if there is one, otherwise
at the middle sentence; report the words only one exposure contains and the biggest frequency shifts.

    python double_exposure.py --selftest
    python double_exposure.py <series.csv|note.md> [--opt split=12] [--json]
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, STOP, diff, load_subject, mean, report, run_cli, sd, sentences, view, words  # noqa: E402

NAME = "double-exposure"
KINDS = {"series", "text"}


def ks(a, b):
    """Two-sample Kolmogorov-Smirnov distance (max gap between empirical CDFs)."""
    pts = sorted(set(a) | set(b))
    return max(abs(sum(v <= p for v in a) / len(a) - sum(v <= p for v in b) / len(b)) for p in pts)


def _series(x, split):
    split = int(split) if split else len(x) // 2
    a, b = x[:split], x[split:]
    if min(len(a), len(b)) < 3:
        raise ValueError("each exposure needs >= 3 points")
    if a[0] == 0 or b[0] == 0:
        raise ValueError("cannot rebase a period that starts at 0")
    ra, rb = [100 * v / a[0] for v in a], [100 * v / b[0] for v in b]
    n = min(len(ra), len(rb))
    gaps = sorted(range(n), key=lambda i: -abs(rb[i] - ra[i]))[:3]
    da, db = diff(a), diff(b)
    d = ks(da, db)
    f = [{"what": f"bar {i} of each period: first at {ra[i]:.1f}, second at {rb[i]:.1f} (gap {rb[i] - ra[i]:+.1f})",
          "pos": i, "gap": round(rb[i] - ra[i], 4)} for i in gaps]
    f.append({"what": f"steps: first mean {mean(da):+.3g} vol {sd(da):.3g} | second mean {mean(db):+.3g} vol {sd(db):.3g}"})
    f.append({"what": f"end of overlay: first period finished at {ra[n - 1]:.1f}, second at {rb[n - 1]:.1f}"})
    return f, (f"two exposures of {len(a)} and {len(b)} bars: KS step distance {d:.2f}, widest gap {rb[gaps[0]] - ra[gaps[0]]:+.1f} "
               f"(rebased) at bar {gaps[0]}"), dict(split=split, ks=round(d, 4), widest_gap_at=gaps[0],
                                                     end_first=round(ra[n - 1], 4), end_second=round(rb[n - 1], 4))


def _counts(t):
    c = {}
    for w in words(t):
        if w not in STOP and len(w) > 2:
            c[w] = c.get(w, 0) + 1
    return c


def _text(t):
    parts = re.split(r"\n\s*-{3,}\s*\n", t, maxsplit=1)
    if len(parts) == 2:
        a, b, how = parts[0], parts[1], "the --- line"
    else:
        s = sentences(t)
        if len(s) < 2:
            raise ValueError("double-exposure needs two parts: a '---' line or >= 2 sentences")
        a, b, how = " ".join(s[:len(s) // 2]), " ".join(s[len(s) // 2:]), "the middle sentence"
    ca, cb = _counts(a), _counts(b)
    only_a, only_b = sorted(set(ca) - set(cb)), sorted(set(cb) - set(ca))
    shared = set(ca) & set(cb)
    ta, tb = sum(ca.values()) or 1, sum(cb.values()) or 1
    shift = sorted(shared, key=lambda w: -abs(cb[w] / tb - ca[w] / ta))[:3]
    jac = len(shared) / max(1, len(set(ca) | set(cb)))
    f = [{"what": f"only in the first exposure ({len(only_a)}): {', '.join(only_a[:12])}", "side": "first"},
         {"what": f"only in the second exposure ({len(only_b)}): {', '.join(only_b[:12])}", "side": "second"}]
    f += [{"what": f"shared '{w}' shifts {ca[w] / ta:.1%} -> {cb[w] / tb:.1%}", "word": w} for w in shift]
    return f, (f"cut at {how}: {len(shared)} shared words, {len(only_a)} vanish, {len(only_b)} appear "
               f"(overlap {jac:.0%})"), dict(only_first=only_a, only_second=only_b, overlap=round(jac, 4))


def apply(subject, kind=None, split=None, **opts) -> dict:
    kd, val = load_subject(subject, kind)
    if kd == "series":
        f, s, st = _series(val, split)
    elif kd == "text":
        f, s, st = _text(val)
    else:
        raise ValueError(f"double-exposure reads a series or a text, not {kd}")
    return view(NAME, kd, f, s, **st)


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["series"])
    ok["probe series: split 12, KS in [0,1], both rebased to 100 at bar 0"] = (
        p["stats"]["split"] == 12 and 0 <= p["stats"]["ks"] <= 1 and p["findings"][0]["pos"] != 0)
    t = apply(PROBES["text"])
    ok["probe text: words appear and vanish across the halves"] = t["stats"]["only_first"] and t["stats"]["only_second"]
    ok["ks of identical samples is 0, of disjoint samples is 1"] = ks([1, 2, 3], [1, 2, 3]) == 0 and ks([1, 2], [5, 6]) == 1
    same = apply([100.0, 101.0, 103.0, 102.0, 104.0] * 2)
    ok["planted repeat: two identical periods overlay with KS 0 and zero gap"] = same["stats"]["ks"] == 0 and same["findings"][0]["gap"] == 0
    up_down = [100.0 + i for i in range(10)] + [120.0 - i for i in range(10)]
    cw = apply(up_down)
    ok["planted up-then-down: KS step distance 1 and second ends below the first"] = (
        cw["stats"]["ks"] == 1 and cw["stats"]["end_second"] < cw["stats"]["end_first"])
    pl = apply("We tested the trend filter on crypto.\n---\nWe tested the trend filter on equities.")
    ok["planted '---' text: crypto vanishes, equities appears"] = (pl["stats"]["only_first"] == ["crypto"]
                                                                  and pl["stats"]["only_second"] == ["equities"])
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
