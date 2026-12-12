"""rack-focus - re-read the same text with focus pulled from subject A to subject B (backs the rack-focus skill).

    python rack_focus.py --selftest
    python rack_focus.py <file|text> [--opt a=trend --opt b=reversion] [--json]
A and B default to the text's two most frequent content words.
"""
from __future__ import annotations

import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, STOP, keywords, load_subject, report, run_cli, sentences, view, words  # noqa: E402

NAME = "rack-focus"


def _hit(term: str, s: str) -> bool:
    stem = term.lower()[:5]
    return any(w.startswith(stem) for w in words(s))


def _attrs(sents: list, a: str, b: str) -> set:
    skip = {a.lower()[:5], b.lower()[:5]}
    return {w for s in sents for w in words(s) if w not in STOP and len(w) > 2 and w[:5] not in skip}


def apply(subject, kind=None, a=None, b=None, **opts) -> dict:
    k, text = load_subject(subject, kind or (None if isinstance(subject, (list, tuple)) else "text"))
    if k == "plan":
        text = "\n\n".join(text)
    elif k != "text":
        raise ValueError(f"rack-focus reads text, not {k}")
    sents = sentences(text)
    if not a or not b:
        top = [w for w, _ in keywords(text, 2)]
        if len(top) < 2:
            raise ValueError("rack-focus needs two subjects (opt a=, b=) or a text with 2+ content words")
        a, b = a or top[0], b or (top[1] if top[0] != a else top[0])
    a, b = str(a), str(b)
    if a.lower()[:5] == b.lower()[:5]:
        raise ValueError("rack-focus needs two different subjects")
    sa = [s for s in sents if _hit(a, s)]
    sb = [s for s in sents if _hit(b, s)]
    both = [s for s in sa if s in sb]
    ta, tb = _attrs(sa, a, b), _attrs(sb, a, b)
    f = [{"what": f"stays in frame (names both): {s[:110]}", "shift": "stays"} for s in both]
    f += [{"what": f"drops out when focus moves to {b}: {s[:110]}", "shift": "drops"} for s in sa if s not in both]
    f += [{"what": f"comes into focus with {b}: {s[:110]}", "shift": "appears"} for s in sb if s not in both]
    f.append({"what": f"said only of {a}: {', '.join(sorted(ta - tb)[:10]) or '-'}", "shift": "attrs-a"})
    f.append({"what": f"said only of {b}: {', '.join(sorted(tb - ta)[:10]) or '-'}", "shift": "attrs-b"})
    f.append({"what": f"said of both: {', '.join(sorted(ta & tb)[:10]) or '-'}", "shift": "attrs-both"})
    lop = "balanced" if len(sa) == len(sb) else (a if len(sa) > len(sb) else b) + " gets more sentences"
    return view(NAME, "text", f, f"rack {a} -> {b}: {len(sa)} vs {len(sb)} sentences, {len(both)} shared; {lop}",
                a=a, b=b, n_a=len(sa), n_b=len(sb), n_both=len(both),
                only_a=sorted(ta - tb), only_b=sorted(tb - ta))


def _selftest() -> bool:
    ok = {}
    planted = ("Trend is robust across regimes. Trend has low turnover. Reversion is cost-killed. "
               "Both trend and reversion use daily bars. Reversion needs tight spreads.")
    r = apply(planted, a="trend", b="reversion")
    ok["planted: 3 trend, 3 reversion, 1 shared sentence"] = (r["stats"]["n_a"], r["stats"]["n_b"], r["stats"]["n_both"]) == (3, 3, 1)
    ok["planted: 'turnover' said only of trend, 'spreads' only of reversion"] = (
        "turnover" in r["stats"]["only_a"] and "spreads" in r["stats"]["only_b"])
    ok["planted: the cost-killed sentence comes into focus with reversion"] = any(
        f["shift"] == "appears" and "cost-killed" in f["what"] for f in r["findings"])
    p = apply(PROBES["text"], kind="text", a="screener", b="data")
    ok["probe: screener sentence drops, TradingView sentence appears"] = (
        any(f["shift"] == "drops" and "screener" in f["what"] for f in p["findings"])
        and any(f["shift"] == "appears" and "TradingView" in f["what"] for f in p["findings"]))
    d = apply(planted)
    ok["defaults pick the two top keywords"] = {d["stats"]["a"], d["stats"]["b"]} == {"trend", "reversion"}
    try:
        apply(planted, a="trend", b="Trends")
        ok["planted bad input (A == B) is refused"] = False
    except ValueError:
        ok["planted bad input (A == B) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
