"""depth-of-field - sort every sentence into in-focus, foreground and background against the ask (backs depth-of-field).

    python depth_of_field.py --selftest
    python depth_of_field.py <file|text> [--opt "ask=how fast is the cache rebuild"] [--json]
The ask defaults to the first sentence (or first line) of the text.
"""
from __future__ import annotations

import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, STOP, load_subject, report, run_cli, sentences, view, words  # noqa: E402

NAME = "depth-of-field"


def _stems(text: str) -> set:
    return {w[:5] for w in words(text) if w not in STOP and len(w) > 2}


def apply(subject, kind=None, ask=None, **opts) -> dict:
    k, text = load_subject(subject, kind or (None if isinstance(subject, (list, tuple)) else "text"))
    if k == "plan":
        text = "\n\n".join(text)
    elif k != "text":
        raise ValueError(f"depth-of-field reads text, not {k}")
    sents = sentences(text)
    if not ask:
        if len(sents) < 2:
            raise ValueError("depth-of-field needs an ask (opt ask=...) or a text of 2+ sentences")
        ask, sents = sents[0], sents[1:]
    target = _stems(str(ask))
    if not target:
        raise ValueError("the ask has no content words to focus on")
    planes = {"in-focus": [], "foreground": [], "background": []}
    f = []
    for i, s in enumerate(sents):
        shared = sorted(_stems(s) & target)
        frac = len(shared) / len(target)
        plane = "in-focus" if len(shared) >= 2 or frac >= 0.5 else "foreground" if shared else "background"
        planes[plane].append(i)
        f.append({"what": f"{plane:10s} ({len(shared)} shared: {', '.join(shared) or '-'}) {s[:110]}",
                  "plane": plane, "index": i})
    nw = {p: sum(len(words(sents[i])) for i in idx) for p, idx in planes.items()}
    tot = max(1, sum(nw.values()))
    order = {"in-focus": 0, "foreground": 1, "background": 2}
    f.sort(key=lambda d: (order[d["plane"]], d["index"]))
    share = nw["in-focus"] / tot
    return view(NAME, "text", f, f"ask '{str(ask)[:60]}': {share:.0%} of words in focus, "
                f"{nw['background'] / tot:.0%} in the background", counts={p: len(v) for p, v in planes.items()},
                in_focus_share=round(share, 3), ask=str(ask))


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["text"], kind="text")
    ok["probe: ask defaults to the first sentence and every other sentence is placed"] = (
        p["stats"]["ask"].startswith("We will") and sum(p["stats"]["counts"].values()) == len(p["findings"]))
    ok["probe: the TradingView data sentence is background to the launch ask"] = any(
        f["plane"] == "background" and "TradingView" in f["what"] for f in p["findings"])
    planted = ("How long does the cache rebuild take? The cache rebuild took 15 hours last night. "
               "The rebuild ran in the nightly window. Football scores were great this weekend.")
    q = apply(planted)
    ok["planted: the direct answer is in focus"] = q["findings"][0]["plane"] == "in-focus" and "15 hours" in q["findings"][0]["what"]
    ok["planted: the football line is background"] = q["findings"][-1]["plane"] == "background" and "Football" in q["findings"][-1]["what"]
    o = apply(PROBES["text"], kind="text", ask="what are the costs in bps")
    ok["explicit ask moves the focus to the costs sentence"] = "Costs" in o["findings"][0]["what"] and o["findings"][0]["plane"] != "background"
    try:
        apply(PROBES["series"])
        ok["planted bad input (series) is refused"] = False
    except ValueError:
        ok["planted bad input (series) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
