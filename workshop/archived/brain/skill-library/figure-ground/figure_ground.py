"""figure_ground - split each sentence into its grammatical subject (figure) and the rest (ground), count which words
are only ever ground, and swap: the most-mentioned ground word becomes the new figure (backs the figure-ground skill).
FOCUS lens of the point-of-view family.

Subject = the words before the first verb-like token of the main clause (a leading if/when/because clause is skipped).
Verb-like = auxiliaries, a list of common verbs, -ed forms. Heuristic, English only.

    python figure_ground.py --selftest
    python figure_ground.py <note.md|text> [--json]
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]; sys.dont_write_bytecode = True; sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, STOP, load_subject, report, run_cli, sentences, view, words  # noqa: E402

NAME = "figure-ground"
KINDS = {"text", "plan"}
AUX = set("is are was were be been being am has have had will would can could should may might must do does did "
          "shall".split())
VERBS = set("""say says said want wants wanted come comes came go goes went make makes made show shows need needs use
uses get gets take takes run runs ran fail fails revise revises drive drives cause causes lead leads led give gives
keep keeps lose loses lost win wins won rise rises rose fall falls fell beat beats stop stops seem seems look looks
feel feels think thinks know knows tell tells""".split())
SUB = re.compile(r"^\s*(if|when|while|because|since|although|though|after|before|once|unless)\b[^,]*,\s*", re.I)
PRON = {"we", "they", "it", "i", "you", "he", "she", "this", "that", "there"}
ADVERB = {"always", "never", "again", "maybe", "perhaps", "etc", "still", "even", "already", "soon", "often",
          "obviously", "clearly", "really", "somehow", "probably", "usually"}


def split(sent: str) -> tuple:
    main = SUB.sub("", sent)
    toks = words(main)
    cut = next((i for i, w in enumerate(toks) if i > 0 and (w in AUX or w in VERBS or (w.endswith("ed") and len(w) > 4))),
               None)
    if cut is None:
        return None, [], toks
    subj = toks[:cut]
    heads = [w for w in subj if w not in STOP and len(w) >= 3]
    figure = heads[-1] if heads else next((w for w in subj if w in PRON), subj[-1])
    lead = words(sent[:len(sent) - len(main)]) if main != sent else []
    ground = [w for w in lead + toks[cut:] if w not in STOP and len(w) >= 3 and w not in AUX and w not in VERBS
              and not w.endswith("ed") and w not in ADVERB]
    return figure, ground, toks


def apply(subject, kind=None, **opts) -> dict:
    kd, value = load_subject(subject, kind)
    if kd not in KINDS:
        raise ValueError(f"figure-ground reads text, not {kd}")
    sents = list(value) if kd == "plan" else sentences(str(value))
    fig, gnd, rows = {}, {}, []
    for s in sents:
        figure, ground, _ = split(s)
        if figure is None:
            continue
        fig[figure] = fig.get(figure, 0) + 1
        for g in ground:
            gnd[g] = gnd.get(g, 0) + 1
        rows.append((s, figure, ground))
    if not rows:
        raise ValueError("no sentence with a subject and a verb")
    only_ground = sorted((w for w in gnd if w not in fig), key=lambda w: (-gnd[w], w))
    f = []
    for s, figure, ground in rows:
        swap = max(ground, key=lambda w: (gnd[w], ground.index(w)), default=None)
        f.append({"what": f"figure '{figure}' | ground {', '.join(ground[:6]) or '-'}"
                          + (f" | swapped: '{swap}' takes the foreground" if swap else ""), "figure": figure})
    if only_ground:
        f.append({"what": "never the subject, only background: " + ", ".join(f"{w} x{gnd[w]}" for w in only_ground[:10])})
    new_fig = only_ground[0] if only_ground else None
    share = len(only_ground) / max(1, len(set(gnd) | set(fig)))
    return view(NAME, kd, f, f"{len(only_ground)} words are only ever ground ({share:.0%} of the vocabulary); swapped "
                f"figure '{new_fig}'", figures=fig, only_ground=only_ground, new_figure=new_fig)


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["text"])
    ok["probe text: data is a figure, tradingview is only ground"] = (
        "data" in p["stats"]["figures"] and "tradingview" in p["stats"]["only_ground"])
    ok["probe text: the if-clause is skipped, 'we' is the subject of 'we stop'"] = any(
        x.get("figure") == "we" and "nightly" in x["what"] for x in p["findings"])
    q = apply("The model beat the market. The model lost to the market in 2022. The market ignored the model. "
              "Liquidity fell when the market dropped.")
    ok["planted: market is figure once, liquidity figure once"] = q["stats"]["figures"].get("liquidity") == 1
    ok["planted: '2022' is not a word and 'beat' is not ground"] = "beat" not in q["stats"]["only_ground"]
    ok["split finds subject head before the verb"] = split("The old screener cache was rebuilt")[0] == "cache"
    ok["swapped figure is the top ground-only word"] = q["stats"]["new_figure"] == (q["stats"]["only_ground"] or [None])[0]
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
