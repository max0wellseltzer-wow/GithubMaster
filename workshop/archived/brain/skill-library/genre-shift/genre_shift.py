"""genre_shift - render a text into a genre template (incident report, lab notebook, recipe), fill each slot by cue
words and list the empty slots and the sentences that fit nowhere; also name the genre the text fits best (backs the
genre-shift skill). VANTAGE lens of the point-of-view family. Cue patterns are heuristic.

    python genre_shift.py --selftest
    python genre_shift.py <note.md|text> [--opt genre=incident|lab|recipe] [--json]
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]; sys.dont_write_bytecode = True; sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, load_subject, report, run_cli, sentences, view  # noqa: E402

NAME = "genre-shift"
KINDS = {"text", "plan"}
GENRES = {
    "incident": [("root cause", r"\b(because|due to|caused|came from|root cause|since|revis\w*)\b"),
                 ("impact", r"\b(lost|fail\w*|down|outage|error\w*|broke\w*|users?|missed|\d+(?:\.\d+)?\s*(?:%|bps|h|min))\b"),
                 ("timeline", r"\b(yesterday|today|tonight|last|next|week|at \d|\d{1,2}(?:am|pm)|monday|tuesday|"
                              r"wednesday|thursday|friday|again|then|after|before|when)\b"),
                 ("action items", r"\b(will|should|must|stop|fix|need to|todo|going to)\b"),
                 ("lessons", r"\b(learn\w*|lesson|should have|next time|better|always|never)\b")],
    "lab": [("hypothesis", r"\b(if|expect\w*|predict\w*|hypothes\w*|we think|assum\w*)\b"),
            ("method", r"\b(ran|run|used|data|sample\w*|backtest\w*|test\w*|measur\w*|from)\b"),
            ("result", r"(\d|\b(sharpe|returned|result\w*|found|showed?)\b)"),
            ("conclusion", r"\b(therefore|so|thus|conclud\w*|launch|adopt|reject\w*|because)\b"),
            ("caveats", r"\b(but|however|maybe|might|revis\w*|risk\w*|small|limit\w*|somehow)\b")],
    "recipe": [("ingredients", r"\b(data|bars|input\w*|needs?|from|uses?|cache)\b"),
               ("steps", r"^(?:download|rebuild|run|score|land|tell|add|mix|fetch|build|write|open)\b|\b(then|first|next)\b"),
               ("serving", r"\b(result\w*|output|report|tell|serve|ship|launch)\b"),
               ("warnings", r"\b(if|fail\w*|stop|never|careful|warning|don't|avoid)\b")],
}


def fill(sents: list, genre: str) -> tuple:
    slots = {name: [] for name, _ in GENRES[genre]}
    misfit = []
    for s in sents:
        hit = [n for n, rx in GENRES[genre] if re.search(rx, s, re.I)]
        for n in hit:
            slots[n].append(s)
        if not hit:
            misfit.append(s)
    return slots, misfit


def fit_score(sents: list, genre: str) -> float:
    slots, misfit = fill(sents, genre)
    return round((1 - len(misfit) / len(sents) + sum(bool(v) for v in slots.values()) / len(slots)) / 2, 4)


def apply(subject, kind=None, genre="incident", **opts) -> dict:
    kd, value = load_subject(subject, kind)
    if kd not in KINDS:
        raise ValueError(f"genre-shift reads text or a plan, not {kd}")
    if genre not in GENRES:
        raise ValueError(f"unknown genre {genre!r}; choose from {sorted(GENRES)}")
    sents = list(value) if kd == "plan" else sentences(str(value))
    if not sents:
        raise ValueError("no sentences")
    slots, misfit = fill(sents, genre)
    f = []
    for name, got in slots.items():
        f.append({"what": f"{genre}/{name}: " + (" | ".join(x[:70] for x in got) if got else "EMPTY - the text never says this"),
                  "slot": name, "filled": len(got)})
    for s in misfit:
        f.append({"what": f"fits no {genre} slot: {s[:120]}", "misfit": s})
    scores = {g: fit_score(sents, g) for g in GENRES}
    best = max(scores, key=lambda g: (scores[g], g == genre))
    empty = [n for n, v in slots.items() if not v]
    return view(NAME, kd, f, f"as {'an' if genre[0] in 'aeiou' else 'a'} {genre}, {len(empty)} of {len(slots)} slots empty ({', '.join(empty) or 'none'}), "
                f"{len(misfit)} sentences fit nowhere; best-fitting genre {best}", genre=genre, empty=empty,
                misfits=len(misfit), fit=scores, best=best)


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["text"])
    ok["probe text: as an incident, the TradingView sentence is root cause"] = any(
        x.get("slot") == "root cause" and "TradingView" in x["what"] for x in p["findings"])
    ok["probe text: fit scores for all three genres"] = sorted(p["stats"]["fit"]) == ["incident", "lab", "recipe"]
    pl = apply(PROBES["plan"], genre="recipe")
    ok["probe plan as a recipe: steps slot is filled"] = any(x.get("slot") == "steps" and x["filled"] >= 3 for x in pl["findings"])
    q = apply("We expect momentum to persist. We ran a backtest on 20 years of data. Sharpe was 0.9. "
              "Therefore we adopt it, but costs might bite.", genre="lab")
    ok["planted lab note: no empty slot"] = q["stats"]["empty"] == []
    r = apply("The cat sat on the mat.", genre="incident")
    ok["planted off-genre sentence fits nowhere and all incident slots are empty"] = (
        r["stats"]["misfits"] == 1 and len(r["stats"]["empty"]) == 5)
    ok["planted lab note fits lab best"] = q["stats"]["best"] == "lab"
    try:
        apply(PROBES["text"], genre="sonnet")
        ok["planted bad input (unknown genre) is refused"] = False
    except ValueError:
        ok["planted bad input (unknown genre) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
