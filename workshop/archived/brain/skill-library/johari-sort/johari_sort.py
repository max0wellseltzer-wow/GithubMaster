"""johari_sort - sort what a subject claims to know into the four Johari panes (backs the johari-sort skill).
EPISTEMIC lens of the point-of-view family.

Two axes. STATED CONFIDENCE: for text, a sentence is confident when it is declarative with no hedge (maybe, might,
probably, unclear, ?) or carries a booster (obviously, always, never, will, definitely); for items, a numeric
confidence column. VERIFIED EVIDENCE: for text, a number, a source or a measurement word (data, measured, test,
log, backtest, from); for items, a numeric evidence column. Items use --opt conf=<col> --opt evid=<col> (defaults:
columns named confidence / evidence, else the first two numeric columns) split at 0.5 when the values lie in 0..1,
else at the column median.
    known-known       confident AND evidenced
    known-unknown     hedged AND unevidenced     - the gaps the subject admits
    unknown-known     hedged BUT evidenced       - it knows more than it claims
    unknown-unknown   confident BUT unevidenced  - blind spots: confidence outruns evidence
A plain statement of absence ("there is NO known edge", "no X found", "found no Y") is a NULL result, not a boast:
its confidence follows its evidence, so it lands in known-known when a measurement backs it, else known-unknown.
Heuristic cue words; "evidenced" means a marker is present, not that the evidence is good.

    python johari_sort.py --selftest
    python johari_sort.py <file|text> [--opt conf=col --opt evid=col] [--json]
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]; sys.dont_write_bytecode = True; sys.path.insert(0, str(SK / "pov-core"))
from pov_core import (PROBES, label_of, load_subject, median, numbers_with_units, numeric_columns, report,  # noqa: E402
                      run_cli, sentences, view, words)

NAME = "johari-sort"
KINDS = {"text", "plan", "items", "table"}
HEDGE = r"\b(maybe|might|perhaps|probably|possibly|unclear|unknown|not sure|seems?|could|somehow|guess)\b|\?"
BOOST = r"\b(obviously|always|never|will|definitely|certainly|clearly|guaranteed|must)\b"
EVID = r"\b(data|measured|test|tests|log|logs|backtest|from|source|sample|receipt|record)\b|[\w-]+\.(py|csv|json|md)\b"
# A plain statement of absence reports a NULL result, not a confident positive claim - even when shouted ("There is NO
# known edge."). Its confidence follows its evidence: measured absence is known-known, bare absence is known-unknown.
ABSENCE = (r"\b(there (is|are|was|were|'s) no|there (is|are|was|were)n't any|no \w+(?: \w+)? (was |were )?"
           r"(found|seen|detected|observed|survived?)|(found|saw|detected|observed) no|none (found|seen|survived?)|"
           r"nothing (found|survived?|works)|not (yet )?found|no known)\b")
PANES = {(True, True): "known-known", (False, False): "known-unknown", (False, True): "unknown-known",
         (True, False): "unknown-unknown"}


def axes_text(s: str):
    low = s.lower()
    evid = bool(numbers_with_units(s)) or bool(re.search(EVID, low))
    if re.search(ABSENCE, low):
        return evid, evid
    conf = bool(re.search(BOOST, low)) or not re.search(HEDGE, low)
    return conf, evid


def split_at(xs):
    return 0.5 if all(0 <= x <= 1 for x in xs) else median(xs)


def apply(subject, kind=None, conf=None, evid=None, **opts) -> dict:
    kd, val = load_subject(subject, kind)
    if kd not in KINDS:
        raise ValueError(f"johari-sort reads claims (text) or items, not {kd}")
    rows = []
    if kd in ("items", "table"):
        cols = numeric_columns(val)
        named = {c.lower(): c for c in cols}
        c = conf or named.get("confidence") or (cols[0] if len(cols) >= 2 else None)
        e = evid or named.get("evidence") or next((x for x in cols if x != c), None)
        if c not in cols or e not in cols:
            raise ValueError(f"need two numeric columns for confidence and evidence, have {cols}")
        tc, te = split_at([it[c] for it in val]), split_at([it[e] for it in val])
        for i, it in enumerate(val):
            rows.append((label_of(it, i), it[c] >= tc, it[e] >= te))
        axis = f"{c} >= {tc:g} / {e} >= {te:g}"
    else:
        for s in (val if kd == "plan" else sentences(val)):
            if len(words(s)) >= 3:
                rows.append((s, *axes_text(s)))
        axis = "hedge/booster words / number-source-measurement markers"
    if not rows:
        raise ValueError("nothing to sort")
    panes = {p: [] for p in PANES.values()}
    for name, cf, ev in rows:
        panes[PANES[(bool(cf), bool(ev))]].append(name)
    f = [{"what": f"{p} ({len(xs)}): " + " | ".join(x[:50] for x in xs[:4]), "pane": p, "count": len(xs)}
         for p, xs in panes.items() if xs]
    uu = len(panes["unknown-unknown"])
    return view(NAME, kd, f, f"{len(rows)} claims on [{axis}]: " + ", ".join(f"{p} {len(x)}" for p, x in panes.items())
                + f"; blind-spot share {uu / len(rows):.0%}", counts={p: len(x) for p, x in panes.items()},
                blind_spots=panes["unknown-unknown"][:10])


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["text"])
    ok["probe text: 'Max wants it fast' is a blind spot, the TradingView data sentence is known-known"] = (
        "Max wants it fast." in p["stats"]["blind_spots"] and p["stats"]["counts"]["known-known"] >= 1)
    ok["probe text: 'Costs are small, maybe 5 bps' is unknown-known (hedged, has a number)"] = (
        axes_text("Costs are small, maybe 5 bps.") == (False, True))
    it = apply(PROBES["items"], conf="sharpe", evid="turnover")
    ok["probe items with sharpe/turnover axes: all 5 strategies sorted"] = sum(it["stats"]["counts"].values()) == 5
    planted = [{"name": "trend works", "confidence": 0.9, "evidence": 0.8},
               {"name": "costs unknown", "confidence": 0.2, "evidence": 0.1},
               {"name": "pm calibrated", "confidence": 0.3, "evidence": 0.9},
               {"name": "launch next week", "confidence": 0.95, "evidence": 0.05}]
    q = apply(planted)
    ok["planted items: one claim in each pane"] = all(v == 1 for v in q["stats"]["counts"].values())
    ok["planted items: 'launch next week' is the blind spot"] = q["stats"]["blind_spots"] == ["launch next week"]
    t = apply("We will obviously win. Maybe the data from the log helps? We might be wrong here.")
    ok["planted text: the bare boast is unknown-unknown, the hedge with no marker is known-unknown"] = (
        t["stats"]["counts"]["unknown-unknown"] == 1 and t["stats"]["counts"]["known-unknown"] == 1
        and t["stats"]["counts"]["unknown-known"] == 1)
    n = apply("There is NO known edge. No edge was found in the 2024 backtest. We will obviously win.")
    ok["planted absence: a bold 'There is NO known edge.' is a known-unknown, a measured null is known-known"] = (
        n["stats"]["counts"] == {"known-known": 1, "known-unknown": 1, "unknown-known": 0, "unknown-unknown": 1}
        and n["stats"]["blind_spots"] == ["We will obviously win."])
    for label, bad in (("series", lambda: apply(PROBES["series"])),
                       ("one numeric column", lambda: apply([{"name": "a", "x": 1.0}, {"name": "b", "x": 2.0}]))):
        try:
            bad()
            ok[f"planted bad input ({label}) is refused"] = False
        except ValueError:
            ok[f"planted bad input ({label}) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
