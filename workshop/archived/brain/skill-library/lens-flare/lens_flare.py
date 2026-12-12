"""lens_flare - find the one dazzling number or superlative that washes out the rest of a text (backs lens-flare).

Glare per sentence = 1.5 per superlative or absolute (best, record, never, always, guaranteed, huge, ...-est)
+ 1 per exclamation mark + for each number 1, or 2.5 when it sits within about 30 characters of a performance word
(Sharpe, return, profit, win, grew, CAGR, accuracy, gain) or carries a %/x unit. Dates, month-day stamps and years
are blanked first: they are bookkeeping, not dazzle. The FLARE is the single element with the
most glare and its sentence's share of all glare. CAVEAT sentences (maybe, but, revises, fails, cost, risk, unless,
except, however, only, small) are the ones the flare washes out; they are listed with their own glare, which is
usually near zero.

    python lens_flare.py <file|text> [--json]
    python lens_flare.py --selftest
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, load_subject, report, run_cli, sentences, view  # noqa: E402

KINDS = {"text", "plan"}
SUPER = re.compile(r"\b(best|worst|record|never|always|guaranteed|huge|massive|incredible|perfect|unbeatable|"
                   r"all-time|obviously|every|only ever|\w{3,}est)\b", re.I)
NOTSUP = {"test", "latest", "rest", "interest", "est", "honest", "request", "suggest", "forest", "harvest", "manifest", "modest"}
PERF = re.compile(r"\b(sharpe|return|returns|profit|win|wins|grew|growth|cagr|accuracy|gain|gains|beat|edge)\b", re.I)
NUM = re.compile(r"[-+]?\d[\d,]*\.?\d*\s*(%|x\b)?")
DATE = re.compile(r"\b\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2})?)?\b|\b\d{1,2}-\d{1,2}\b|\b(?:19|20)\d{2}\b")
CAVEAT = re.compile(r"\b(maybe|but|revises?|fails?|cost|costs|risk|unless|except|however|only|small|somehow|if)\b", re.I)


def _glare(s):
    parts = []
    for m in SUPER.finditer(s):
        if m.group(0).lower() not in NOTSUP:
            parts.append((m.group(0), 1.5))
    t = DATE.sub(lambda m: " " * len(m.group(0)), s)          # dates and years are not dazzling numbers
    for m in NUM.finditer(t):
        near = PERF.search(t[max(0, m.start() - 30):m.end() + 30])
        parts.append((m.group(0).strip(), 2.5 if (near or m.group(1)) else 1.0))
    parts += [("!", 1.0)] * s.count("!")
    return parts


def apply(subject, kind=None, **opts) -> dict:
    k, val = load_subject(subject, kind)
    if k not in KINDS:
        raise ValueError(f"lens-flare reads text, not {k}")
    sents = sentences(". ".join(val) if k == "plan" else val)
    if not sents:
        raise ValueError("empty text")
    g = [_glare(s) for s in sents]
    tot = [sum(w for _, w in p) for p in g]
    T = sum(tot)
    if T == 0:
        return view("lens-flare", k, [], f"no glare in {len(sents)} sentences - nothing dazzles", share=0.0)
    top = max(range(len(sents)), key=lambda i: tot[i])
    el = max(g[top], key=lambda p: p[1])
    findings = [{"what": f"FLARE '{el[0]}' in: {sents[top][:110]} - {tot[top] / T:.0%} of all glare "
                         f"({', '.join(e for e, _ in g[top])})", "element": el[0], "share": round(tot[top] / T, 3),
                 "sentence": sents[top]}]
    washed = [i for i, s in enumerate(sents) if i != top and CAVEAT.search(s)]
    for i in sorted(washed, key=lambda i: tot[i]):
        findings.append({"what": f"washed out (glare {tot[i]:.1f}, caveat '{CAVEAT.search(sents[i]).group(0)}'): {sents[i][:110]}",
                         "caveat": sents[i], "glare": tot[i]})
    return view("lens-flare", k, findings, f"'{el[0]}' flares with {tot[top] / T:.0%} of the glare and washes out "
                f"{len(washed)} caveat sentence(s)", share=round(tot[top] / T, 3), washed=len(washed))


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["text"])
    ok["probe: the flare sits in the Sharpe-3.4 / never-lost sentence"] = "Sharpe was 3.4" in v["findings"][0]["sentence"]
    cav = " ".join(f["caveat"] for f in v["findings"][1:])
    ok["probe: the revises-bars and maybe-5-bps caveats are washed out"] = "revises" in cav and "maybe 5 bps" in cav
    p = apply("Revenue grew 900%! Margins fell slightly. Churn rose, but only a bit.")
    ok["planted: the 900% growth flares with over 60% of the glare"] = p["findings"][0]["element"].startswith("900") and p["stats"]["share"] > 0.6
    ok["planted: a flat text has no flare"] = apply("The cache is rebuilt nightly. Then the job runs.")["stats"]["share"] == 0.0
    ok["superlative filter keeps 'best' and drops 'test'; dates carry no glare"] = (
        [e for e, _ in _glare("the best test")] == ["best"] and _glare("Landed 2026-10-16 after the 10-15 run in 2025") == [])
    try:
        apply(PROBES["series"])
        ok["planted bad input (a series) is refused"] = False
    except ValueError:
        ok["planted bad input (a series) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli("lens-flare", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
