"""polarity_flip - flip every evaluative word in a text to its antonym and report the valence balance before and
after, the sentences that flip and the ones that carry no valence (backs the polarity-flip skill). DISTORT lens.

A fixed antonym lexicon of valenced pairs (good/bad, always/never, won/lost, ...) plus direction pairs that flip
without valence (rise/fall, more/less, small/large). Case is kept. Lexicon-bound: words outside it do not flip.

    python polarity_flip.py --selftest
    python polarity_flip.py <note.md|text> [--json]
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]; sys.dont_write_bytecode = True; sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, load_subject, report, run_cli, sentences, view  # noqa: E402

NAME = "polarity-flip"
KINDS = {"text"}
VALENCED = [("good", "bad"), ("better", "worse"), ("best", "worst"), ("fast", "slow"), ("right", "wrong"),
            ("always", "never"), ("safe", "risky"), ("strong", "weak"), ("win", "lose"), ("wins", "loses"),
            ("won", "lost"), ("gain", "loss"), ("gains", "losses"), ("success", "failure"), ("succeeds", "fails"),
            ("succeed", "fail"), ("works", "breaks"), ("easy", "hard"), ("obviously", "doubtfully"),
            ("clearly", "unclearly"), ("certain", "uncertain"), ("sure", "unsure"), ("reliable", "unreliable"),
            ("robust", "fragile"), ("clean", "dirty"), ("correct", "incorrect"), ("valid", "invalid"),
            ("profitable", "unprofitable"), ("bullish", "bearish"), ("love", "hate"), ("happy", "unhappy"),
            ("great", "terrible"), ("excellent", "awful"), ("healthy", "broken"), ("stable", "unstable"),
            ("cheap", "expensive"), ("smart", "foolish"), ("useful", "useless"), ("fixed", "broke")]
NEUTRAL = [("rise", "fall"), ("rose", "fell"), ("up", "down"), ("more", "less"), ("small", "large"),
           ("new", "old"), ("early", "late"), ("increase", "decrease"), ("above", "below"), ("high", "low"),
           ("first", "last"), ("big", "small")]
FLIP, VAL = {}, {}
for a, b in VALENCED:
    FLIP.setdefault(a, b), FLIP.setdefault(b, a)
    VAL[a], VAL[b] = 1, -1
for a, b in NEUTRAL:
    FLIP.setdefault(a, b), FLIP.setdefault(b, a)
WORD = re.compile(r"[A-Za-z]+")


def _case(src: str, dst: str) -> str:
    return dst.upper() if src.isupper() and len(src) > 1 else dst.capitalize() if src[0].isupper() else dst


def flip(sent: str) -> tuple:
    hits = []

    def sub(m):
        w = m.group(0)
        t = FLIP.get(w.lower())
        if t is None:
            return w
        hits.append((w.lower(), t))
        return _case(w, t)
    return WORD.sub(sub, sent), hits


def apply(subject, kind=None, **opts) -> dict:
    kd, text = load_subject(subject, kind)
    if kd in ("series", "items", "table"):
        raise ValueError(f"polarity-flip reads text, not {kd}")
    kd, text = load_subject(subject, "text")
    sents = sentences(text)
    if not sents:
        raise ValueError("no sentences")
    f, before, flat = [], 0, []
    for s in sents:
        out, hits = flip(s)
        v = sum(VAL.get(a, 0) for a, _ in hits)
        before += v
        if hits:
            f.append({"what": f"valence {v:+d}->{-v:+d}: {out[:150]}", "flips": [f"{a}->{b}" for a, b in hits],
                      "valence": v})
        else:
            flat.append(s)
    for s in flat:
        f.append({"what": f"no valence, flip-invariant: {s[:120]}"})
    nflip = sum(len(x.get("flips", [])) for x in f)
    return view(NAME, kd, f, f"{nflip} words flipped in {len(sents) - len(flat)} of {len(sents)} sentences; valence "
                f"{before:+d} becomes {-before:+d}", valence_before=before, valence_after=-before, flipped_words=nflip,
                invariant_sentences=len(flat))


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["text"])
    ok["probe text: 'never lost' becomes 'always won'"] = any("always won" in x["what"] for x in p["findings"])
    ok["probe text: 'Max wants it fast' flips to slow"] = any("Max wants it slow" in x["what"] for x in p["findings"])
    q = apply("The results were good and fast. The job ran at 9pm.")
    ok["planted: valence +2 becomes -2"] = q["stats"]["valence_before"] == 2 and q["stats"]["valence_after"] == -2
    ok["planted: the factual sentence is flip-invariant"] = q["stats"]["invariant_sentences"] == 1
    ok["case is preserved (Good -> Bad, GOOD -> BAD)"] = flip("Good GOOD good")[0] == "Bad BAD bad"
    ok["neutral pairs flip with zero valence"] = apply("Prices rose.")["stats"]["valence_before"] == 0 and "fell" in (
        apply("Prices rose.")["findings"][0]["what"])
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
