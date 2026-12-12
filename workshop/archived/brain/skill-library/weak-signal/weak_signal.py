"""weak-signal - rare terms whose rate is rising in the recent window versus the baseline (backs weak-signal).

    python weak_signal.py --selftest
    python weak_signal.py <log|notes file|text> [--opt recent=0.3] [--opt max_total=6] [--json]
Units are lines (or sentences for a one-paragraph text), in order. The last `recent` share is the recent window, the
rest the baseline. For each content word: smoothed rate ratio ((r+0.5)/Nr)/((b+0.5)/Nb) per token, and a Poisson
excess z = (r - E)/sqrt(E) with E = (r+b)*Nr/(Nr+Nb). A WEAK SIGNAL is rare overall (total <= max_total), appears at
least min_recent times recently and has ratio >= 2. Loud terms (frequent everywhere) are left out on purpose.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, STOP, load_subject, report, run_cli, sentences, view, words  # noqa: E402

NAME = "weak-signal"


def _units(subject, kind):
    k, val = load_subject(subject, kind or (None if isinstance(subject, (list, tuple)) else "text"))
    if k == "plan":
        return list(val)
    if k != "text":
        raise ValueError(f"{NAME} reads ordered text or log lines, not {k}")
    lines = [ln for ln in val.splitlines() if ln.strip()]
    return lines if len(lines) >= 4 else sentences(val)


def apply(subject, kind=None, recent: float = 0.3, max_total: float = 6, min_recent: float = 2, **opts) -> dict:
    units = _units(subject, kind)
    if len(units) < 3:
        raise ValueError(f"{NAME} needs at least 3 ordered units (lines or sentences)")
    if not 0 < recent < 1:
        raise ValueError("recent must be a share between 0 and 1")
    cut = max(1, min(len(units) - 1, round(len(units) * (1 - recent))))
    toks = [[w for w in words(u) if w not in STOP and len(w) > 2] for u in units]
    base = [w for t in toks[:cut] for w in t]
    rec = [w for t in toks[cut:] for w in t]
    nb, nr = max(1, len(base)), max(1, len(rec))
    cb, cr = {}, {}
    for w in base:
        cb[w] = cb.get(w, 0) + 1
    for w in rec:
        cr[w] = cr.get(w, 0) + 1
    f = []
    for w, r in cr.items():
        b = cb.get(w, 0)
        tot = r + b
        ratio = ((r + 0.5) / nr) / ((b + 0.5) / nb)
        e = tot * nr / (nr + nb)
        z = (r - e) / math.sqrt(e) if e > 0 else 0.0
        if tot <= max_total and r >= min_recent and ratio >= 2:
            first = next(i for i, t in enumerate(toks) if w in t)
            f.append({"what": f"'{w}': {b} in baseline -> {r} recently, rate x{ratio:.1f}, z {z:+.2f}, first seen unit {first}",
                      "term": w, "baseline": b, "recent": r, "ratio": round(ratio, 2), "z": round(z, 2), "first_unit": first})
    f.sort(key=lambda d: (-d["z"], d["term"]))
    loud = sorted(((c + cb.get(w, 0), w) for w, c in cr.items() if c + cb.get(w, 0) > max_total), reverse=True)[:3]
    return view(NAME, "text", f, f"{len(f)} weak signals rising in the last {len(units) - cut} of {len(units)} units"
                + (f"; loud terms left out: {', '.join(w for _, w in loud)}" if loud else ""),
                baseline_units=cut, recent_units=len(units) - cut, baseline_tokens=nb, recent_tokens=nr)


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["text"], kind="text")
    ok["probe: 7 sentences split into baseline 5 and recent 2"] = p["stats"]["baseline_units"] == 5 and p["stats"]["recent_units"] == 2
    ok["probe: no rare term repeats in a 2-sentence window, so no false signal"] = p["findings"] == []
    rng = __import__("random").Random(f"{NAME}/selftest")
    filler = ["screener cache rebuilt fine", "nightly job ran ok", "cache refresh done", "screener ranks posted"]
    log = [rng.choice(filler) for _ in range(30)]
    log += [rng.choice(filler) + (" vpn timeout" if i % 2 == 0 else "") for i in range(10)]
    q = apply(log, recent=0.25)
    terms = [d["term"] for d in q["findings"]]
    ok["planted rising rare term 'vpn' is found with ratio >= 2"] = "vpn" in terms and "timeout" in terms
    ok["loud filler terms are never reported as weak"] = not ({"screener", "cache", "nightly"} & set(terms))
    one = apply(log[:30] + ["the vpn blinked once"] + log[30:31] * 9, recent=0.25)
    ok["a single recent mention is below min_recent and not a signal"] = "vpn" not in [d["term"] for d in one["findings"]]
    try:
        apply(PROBES["series"])
        ok["planted bad input (series) is refused"] = False
    except ValueError:
        ok["planted bad input (series) is refused"] = True
    try:
        apply(log, recent=1.5)
        ok["recent share outside (0,1) is refused"] = False
    except ValueError:
        ok["recent share outside (0,1) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
