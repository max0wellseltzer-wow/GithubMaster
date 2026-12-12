"""pinhole - look through many tiny seeded random windows and measure how stable the impression is (backs pinhole).

    python pinhole.py --selftest
    python pinhole.py <file|series|text> [--opt peeks=40 --opt width=0.125 --opt seed=0] [--json]
Series: impression of a peek = sign of its net move; whole verdict = sign of the full net move.
Text: impression of a peek (one sentence) = whether it names the text's top keyword, and which top-3 keyword it names first.
"""
from __future__ import annotations

import random
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, keywords, load_subject, mean, report, run_cli, sd, sentences, view, words  # noqa: E402

NAME = "pinhole"


def _series(x, peeks, width, rng):
    n = len(x)
    if n < 6:
        raise ValueError("pinhole needs at least 6 points")
    w = max(2, int(n * width))
    whole = (x[-1] > x[0]) - (x[-1] < x[0])
    moves = []
    for _ in range(peeks):
        i = rng.randrange(0, n - w + 1)
        moves.append(x[i + w - 1] - x[i])
    agree = sum(((m > 0) - (m < 0)) == whole for m in moves) / peeks
    f = [{"what": f"{peeks} peeks of {w} bars: {agree:.0%} agree with the whole series' {'up' if whole > 0 else 'down' if whole < 0 else 'flat'} verdict"},
         {"what": f"peek net move mean {mean(moves):+.4g}, spread (sd) {sd(moves):.4g}, worst {min(moves):+.4g}, best {max(moves):+.4g}"},
         {"what": f"a single peek misleads {1 - agree:.0%} of the time"}]
    return view(NAME, "series", f, f"pinhole stability {agree:.0%} over {peeks} peeks of {w}/{n} bars",
                stability=round(agree, 4), width=w, peeks=peeks)


def _text(text, peeks, rng):
    sents = sentences(text)
    if len(sents) < 3:
        raise ValueError("pinhole needs a text of 3+ sentences")
    top = [w for w, _ in keywords(text, 3)]
    if not top:
        raise ValueError("pinhole found no content words")
    seen, first = 0, {}
    for _ in range(peeks):
        ws = words(rng.choice(sents))
        seen += top[0] in ws
        hit = next((t for t in top if t in ws), "(none)")
        first[hit] = first.get(hit, 0) + 1
    stab = seen / peeks
    f = [{"what": f"{peeks} one-sentence peeks: {stab:.0%} show the main theme '{top[0]}'"}]
    f += [{"what": f"peeks that see '{t}' first: {c / peeks:.0%}"} for t, c in sorted(first.items(), key=lambda kv: -kv[1])]
    return view(NAME, "text", f, f"pinhole stability {stab:.0%}: a random sentence {'usually' if stab >= 0.5 else 'rarely'} "
                f"shows the theme '{top[0]}'", stability=round(stab, 4), peeks=peeks, theme=top[0])


def apply(subject, kind=None, peeks=40, width=0.125, seed=0, **opts) -> dict:
    k, v = load_subject(subject, kind)
    if k == "plan":
        k, v = "text", ". ".join(v)
    if k not in ("series", "text"):
        raise ValueError(f"pinhole reads a series or text, not {k}")
    peeks = int(peeks)
    if peeks < 5:
        raise ValueError("pinhole needs at least 5 peeks")
    rng = random.Random(f"pinhole/{seed}")
    return _series(v, peeks, float(width), rng) if k == "series" else _text(v, peeks, rng)


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["series"])
    ok["probe series: stability in (0, 1] and peek width 3"] = 0 < p["stats"]["stability"] <= 1 and p["stats"]["width"] == 3
    ok["same seed gives the same view"] = apply(PROBES["series"]) == p
    ok["planted straight ramp: every peek agrees (100%)"] = apply([float(i) for i in range(50)])["stats"]["stability"] == 1.0
    rng = random.Random("pinhole/selftest")
    walk = [0.0]
    for _ in range(199):
        walk.append(walk[-1] + rng.gauss(0, 1))
    ok["planted random walk: peeks disagree far more often than on a ramp"] = apply(walk)["stats"]["stability"] < 0.85
    t = apply("Cache cache cache. Cache is rebuilt. Cache is slow. The weather is nice. Cache again.")
    ok["planted text: theme 'cache' seen in about 4 of 5 peeks"] = t["stats"]["theme"] == "cache" and 0.6 <= t["stats"]["stability"] <= 0.95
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
