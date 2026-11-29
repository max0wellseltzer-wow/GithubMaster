"""microscope - expand the single densest sentence (or most extreme bar) into its parts (backs the microscope skill).

    python microscope.py --selftest
    python microscope.py <file|text> [--kind text|series] [--json]
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import (PROBES, STOP, diff, load_subject, mean, numbers_with_units, report, run_cli, sd,  # noqa: E402
                      sentences, view, words)

NAME = "microscope"
KINDS = {"text", "series"}
QUAL = set("obviously never always maybe somehow probably clearly just only small big huge fast slow all none "
           "every certainly likely roughly about approximately".split())
CAUSAL = re.compile(r"\b(because|since|so that|so|therefore|thus|hence|if|then|unless|due to|which means|leads to)\b", re.I)
CLAUSE = re.compile(r",\s*|;\s*|\s+\b(?=because\b|since\b|and\b|but\b|which\b|if\b|unless\b|so\b)", re.I)


def _density(s: str) -> float:
    w = words(s)
    content = [x for x in w if x not in STOP and len(x) > 2]
    return (2 * len(numbers_with_units(s)) + 2 * len(CAUSAL.findall(s)) + 1.5 * sum(x in QUAL for x in w)
            + len(content) / 4)


def _text(text: str):
    sents = sentences(text)
    if not sents:
        raise ValueError("microscope needs at least one sentence")
    scored = sorted(((round(_density(s), 2), i, s) for i, s in enumerate(sents)), key=lambda t: (-t[0], t[1]))
    d, i, s = scored[0]
    parts = [c.strip() for c in CLAUSE.split(s) if c and c.strip()]
    f = [{"what": f"sub-claim {k + 1}: {p}", "part": "clause"} for k, p in enumerate(parts)]
    f += [{"what": f"number {v:g}{(' ' + u) if u else ''} - needs a source and a denominator", "part": "number"}
          for v, u, _ in numbers_with_units(s)]
    f += [{"what": f"qualifier '{q}' - tightens or loosens the claim", "part": "qualifier"}
          for q in dict.fromkeys(x for x in words(s) if x in QUAL)]
    f += [{"what": f"causal link '{m.lower()}' - asserts one part produces another", "part": "causal"}
          for m in dict.fromkeys(CAUSAL.findall(s))]
    return view(NAME, "text", f, f"densest sentence #{i + 1} of {len(sents)} (density {d}) split into {len(parts)} parts",
                sentence=s, index=i, density=d, runner_up=scored[1][0] if len(scored) > 1 else None)


def _series(x: list):
    if len(x) < 3:
        raise ValueError("microscope needs a series of at least 3 points")
    dx = diff(x)
    m, s = mean(dx), sd(dx) or 1.0
    j = max(range(len(dx)), key=lambda k: abs(dx[k] - m))
    bar = j + 1
    rank = sorted((abs(v) for v in dx), reverse=True).index(abs(dx[j])) + 1
    after = x[bar + 1:bar + 4]
    back = (x[bar - 1] - after[-1]) / dx[j] if after and dx[j] else 0.0
    f = [{"what": f"bar {bar}: {x[bar - 1]:g} -> {x[bar]:g} (change {dx[j]:+.4g}, {dx[j] / x[bar - 1] * 100 if x[bar - 1] else 0:+.2f}%)"},
         {"what": f"size: z {(dx[j] - m) / s:+.2f} vs the series' own moves, rank 1 of {len(dx)} by |move|" if rank == 1
          else f"size: z {(dx[j] - m) / s:+.2f}, rank {rank}"},
         {"what": f"before: {', '.join(f'{v:g}' for v in x[max(0, bar - 3):bar])}"},
         {"what": f"after: {', '.join(f'{v:g}' for v in after) or 'none (last bar)'}"},
         {"what": f"reverted {max(0.0, min(1.0, 1 - back)) * 100:.0f}% of the move within 3 bars" if after
          else "no bars after it to judge reversion"}]
    return view(NAME, "series", f, f"most extreme bar is #{bar} of {len(x)} (move {dx[j]:+.4g}, z {(dx[j] - m) / s:+.2f})",
                bar=bar, move=dx[j], z=round((dx[j] - m) / s, 3))


def apply(subject, kind=None, **opts) -> dict:
    k, v = load_subject(subject, kind)
    if k not in KINDS:
        raise ValueError(f"microscope reads {sorted(KINDS)}, not {k}")
    return _text(v) if k == "text" else _series(v)


def _selftest() -> bool:
    ok = {}
    t = apply(PROBES["text"], kind="text")
    ok["probe text: densest sentence is the Sharpe 3.4 / never-lost claim"] = "3.4" in t["stats"]["sentence"]
    ok["probe text: parts include the number, a qualifier and the causal 'because'"] = (
        {"number", "qualifier", "causal", "clause"} <= {f["part"] for f in t["findings"]})
    s = apply(PROBES["series"])
    ok["probe series: most extreme bar is #8 (105.0 -> 98.2)"] = s["stats"]["bar"] == 8 and s["stats"]["move"] < 0
    planted = "The sky is blue. Revenue rose 40% to $12 m because churn fell 3 bps, so margins will obviously double. Fine."
    p = apply(planted, kind="text")
    ok["planted: the loaded sentence wins and yields >= 3 numbers"] = (
        p["stats"]["index"] == 1 and sum(f["part"] == "number" for f in p["findings"]) >= 3)
    sp = apply([10.0] * 10 + [30.0] + [10.0] * 5)
    ok["planted spike at bar 10 is found and seen to fully revert"] = (
        sp["stats"]["bar"] == 10 and "reverted 100%" in sp["findings"][4]["what"])
    try:
        apply(PROBES["code"], kind="code")
        ok["planted bad input (code kind) is refused"] = False
    except ValueError:
        ok["planted bad input (code kind) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
