"""confidence-contour - a certainty heat strip over a text, sentence by sentence (backs confidence-contour).

    python confidence_contour.py --selftest
    python confidence_contour.py <file|text> [--json]
Each sentence gets a certainty score from its booster and hedge words (weights -2..+2, summed, clipped), mapped to five
levels: doubtful, hedged, neutral, firm, certain. The strip draws one glyph per sentence (_ . - = #) and the lens
ranks the steepest level jumps between neighbouring sentences - where a text suddenly turns sure or unsure.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, load_subject, numbers_with_units, report, run_cli, sentences, view  # noqa: E402

NAME = "confidence-contour"
LEX = [  # (weight, regex)
    (2, r"\b(?:obviously|clearly|certainly|definitely|undoubtedly|guaranteed|proven|always|never|without doubt|of course|surely)\b"),
    (1, r"\b(?:will|must|shows?|confirms?|demonstrates?|known|sure|strongly|likely|consistently)\b"),
    (-1, r"\b(?:may|might|could|possibly|perhaps|probably|seems?|appears?|suggests?|roughly|about|around|approximately|somewhat)\b"),
    (-2, r"\b(?:maybe|somehow|unclear|unsure|not sure|guess|i think|hard to say|no idea|who knows|etc)\b"),
]
LEVELS = {-2: ("doubtful", "_"), -1: ("hedged", "."), 0: ("neutral", "-"), 1: ("firm", "="), 2: ("certain", "#")}


def score(sent: str) -> tuple:
    raw, cues = 0, []
    for w, pat in LEX:
        for m in re.finditer(pat, sent, re.I):
            raw += w
            cues.append(f"{m.group(0).lower()}({w:+d})")
    return raw, max(-2, min(2, raw)), cues


def apply(subject, kind=None, **opts) -> dict:
    k, text = load_subject(subject, kind or (None if isinstance(subject, (list, tuple)) else "text"))
    if k == "plan":
        text = ". ".join(text)
    elif k != "text":
        raise ValueError(f"{NAME} reads text, not {k}")
    sents = sentences(text)
    if not sents:
        raise ValueError(f"{NAME} needs non-empty text")
    rows = []
    for i, s in enumerate(sents):
        raw, lvl, cues = score(s)
        rows.append({"i": i, "raw": raw, "level": lvl, "label": LEVELS[lvl][0], "cues": cues,
                     "has_number": bool(numbers_with_units(s)), "sentence": s[:120]})
    strip = "".join(LEVELS[r["level"]][1] for r in rows)
    jumps = sorted(((rows[i + 1]["level"] - rows[i]["level"], i) for i in range(len(rows) - 1)),
                   key=lambda t: (-abs(t[0]), t[1]))
    f = [{"what": f"s{r['i']} {r['label']:8s} [{LEVELS[r['level']][1]}] {', '.join(r['cues']) or 'no cue'} | {r['sentence'][:80]}",
          **r} for r in rows]
    for d, i in jumps[:3]:
        if d:
            f.append({"what": f"jump s{i}->s{i + 1} {d:+d} levels ({rows[i]['label']} -> {rows[i + 1]['label']})",
                      "jump": d, "at": i})
    sure_bare = [r["i"] for r in rows if r["level"] == 2 and not r["has_number"]]
    for i in sure_bare:
        f.append({"what": f"s{i} is at the certain level with no number in it", "sure_without_number": i})
    peak = max(rows, key=lambda r: r["level"])
    mean_lvl = sum(r["level"] for r in rows) / len(rows)
    return view(NAME, "text", f, f"strip [{strip}] over {len(rows)} sentences; mean level {mean_lvl:+.2f}; "
                f"peak s{peak['i']} {peak['label']}; biggest jump {jumps[0][0]:+d}" if jumps else f"strip [{strip}]",
                strip=strip, mean_level=round(mean_lvl, 3), sure_without_number=sure_bare)


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["text"], kind="text")
    lv = [d["level"] for d in p["findings"] if "level" in d]
    ok["probe: sentence 0 (obviously, never) is certain, the 'maybe 5 bps' sentence is hedged or lower"] = (
        lv[0] == 2 and lv[3] <= -1)
    ok["probe: 'Somehow ... etc.' sentence is doubtful"] = lv[5] == -2
    ok["probe: strip has one glyph per sentence"] = len(p["stats"]["strip"]) == len(lv)
    q = apply("It might work. Perhaps it could. It is guaranteed and proven to work.")
    jumps = [d for d in q["findings"] if "jump" in d]
    ok["planted hedge-to-certain turn is the top jump (+4 at s1->s2)"] = jumps and jumps[0]["jump"] == 4 and jumps[0]["at"] == 1
    ok["clipping: five boosters still score level +2"] = score("obviously clearly certainly definitely surely")[1] == 2
    ok["certain sentence with a number is not flagged bare"] = apply("It is clearly 3.4 percent.")["stats"]["sure_without_number"] == []
    try:
        apply([1.0, 2.0, 3.0])
        ok["planted bad input (series) is refused"] = False
    except ValueError:
        ok["planted bad input (series) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
