"""vantage_rotation - rotate one text or plan through six vantages (goal, assumption, alternative, opponent, next,
past), pull the lines the subject itself offers from each vantage, and name the vantages it leaves empty plus how
lopsided the view is (normalised entropy over the six) (backs the vantage-rotation skill). Marker words are a
heuristic: a line can face several vantages.

    python vantage_rotation.py <text|plan> [--kind text|plan] [--json]
    python vantage_rotation.py --selftest
"""
from __future__ import annotations

import math
import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]; sys.dont_write_bytecode = True; sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, load_subject, report, run_cli, sentences, view  # noqa: E402

KINDS = {"text", "plan"}
VANTAGES = {
    "goal": r"\b(want|wants|goal|aim|so that|in order to|target|deliver|tell|ship|launch|purpose)\b",
    "assumption": r"\b(because|since|if|assum\w*|obviously|given|clearly|surely|as long as|presum\w*)\b",
    "alternative": r"\b(or|instead|otherwise|maybe|alternativ\w*|else|option|could|either)\b",
    "opponent": r"\b(but|however|wrong|fail\w*|risk\w*|against|they say|crowd|critic\w*|lose|lost|stop|never|revis\w*)\b",
    "next": r"\b(next|then|tomorrow|will|soon|after|later|plan to|going to)\b",
    "past": r"\b(was|were|came|had|old|before|previous\w*|last|again|ago|re(?:build|run|start|do)\w*)\b",
}
QUESTION = {"goal": "what is this for?", "assumption": "what must be true?", "alternative": "what else could be done?",
            "opponent": "who or what pushes back?", "next": "what happens after?", "past": "what came before?"}


def apply(subject, kind=None, **opts) -> dict:
    kind, value = load_subject(subject, kind)
    if kind not in KINDS:
        raise ValueError(f"vantage-rotation reads text or a plan, not {kind}")
    units = value if kind == "plan" else sentences(value)
    if not units:
        raise ValueError("empty subject")
    hits = {v: [] for v in VANTAGES}
    for i, u in enumerate(units, 1):
        for v, pat in VANTAGES.items():
            if re.search(pat, u, re.I):
                hits[v].append(i)
    if kind == "plan" and len(units) > 1:     # a plan's last step is its goal, its first step its next move
        hits["goal"] = sorted(set(hits["goal"]) | {len(units)})
        hits["next"] = sorted(set(hits["next"]) | {1})
    f = []
    for v, idx in hits.items():
        shown = "; ".join(f"[{i}] {units[i - 1][:70]}" for i in idx[:3]) or "EMPTY - the subject never looks from here"
        f.append({"what": f"{v.upper()} ({QUESTION[v]}) {len(idx)} line(s): {shown}", "vantage": v, "lines": idx})
    total = sum(len(x) for x in hits.values())
    ent = -sum((len(x) / total) * math.log(len(x) / total) for x in hits.values() if x) / math.log(6) if total else 0.0
    empty = [v for v, x in hits.items() if not x]
    top = max(hits, key=lambda v: len(hits[v]))
    summary = (f"{6 - len(empty)}/6 vantages covered; blind from {empty or 'none'}; most lines face {top}; "
               f"balance {ent:.2f} (1 = even over all six)")
    return view("vantage-rotation", kind, f, summary, covered=6 - len(empty), empty=empty, dominant=top,
                balance=round(ent, 3))


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["text"])
    ok["probe text: six vantages reported, one finding each"] = [f["vantage"] for f in v["findings"]] == list(VANTAGES)
    ok["probe text: assumption vantage holds the 'because ... Sharpe' line"] = 1 in v["findings"][1]["lines"]
    ok["probe text: opponent vantage sees 'the crowd is always wrong'"] = 7 in v["findings"][3]["lines"]
    p = apply(PROBES["plan"])
    ok["probe plan: no alternative and no assumption vantage (blind spots named)"] = {
        "alternative", "assumption"} <= set(p["stats"]["empty"])
    one = apply("Ship it because it works.")
    ok["planted one-sided line covers goal and assumption only"] = set(VANTAGES) - set(one["stats"]["empty"]) == {
        "goal", "assumption"}
    even = apply("We want X. Because Y. Or Z. But risk W. Then V. It was U.")
    ok["planted six-vantage text is fully covered and balanced"] = even["stats"]["covered"] == 6 and even["stats"][
        "balance"] > 0.95
    try:
        apply(PROBES["items"])
        ok["planted bad input (items) is refused"] = False
    except ValueError:
        ok["planted bad input (items) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli("vantage-rotation", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
