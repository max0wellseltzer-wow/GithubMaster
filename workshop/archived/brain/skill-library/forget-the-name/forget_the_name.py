"""forget_the_name - replace proper nouns with placeholders and split the text's judgments into ones that carry their
own evidence and ones that rest only on a name (backs the forget-the-name skill). OBLITERATE lens.

Proper nouns: capitalised words not opening a sentence (or capitalised everywhere they occur), CamelCase, ACRONYMS.
Judgment: a sentence with an evaluative word. Evidence: a number or a because/since clause. Heuristic, English only.

    python forget_the_name.py --selftest
    python forget_the_name.py <note.md|text> [--json]
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]; sys.dont_write_bytecode = True; sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, STOP, load_subject, report, run_cli, sentences, view  # noqa: E402

NAME = "forget-the-name"
KINDS = {"text"}
EVAL = set("""good bad better worse best worst great poor wrong right reliable unreliable trust trusted trustworthy
fast slow strong weak safe risky solid excellent terrible awful amazing smart dumb accurate inaccurate always never
obviously clearly wants prefer recommend recommended reputable shady bullish bearish superior inferior""".split())
EVIDENCE = re.compile(r"\d|\b(because|since|measured|returned|shows?|showed)\b", re.I)
CAP = re.compile(r"\b[A-Z][A-Za-z]*[A-Za-z]\b")
COMMON = STOP | set("""costs cost somehow also however note data results result maybe yes now today tomorrow yesterday
next last first second finally overall still even never always every one two three use run see make""".split())


def proper_nouns(sents: list) -> list:
    lower_seen = {w.lower() for s in sents for w in re.findall(r"\b[a-z][a-z]+\b", s)}
    found = []
    for s in sents:
        for m in CAP.finditer(s):
            w = m.group(0)
            opening = m.start() == len(s) - len(s.lstrip("\"'([*#- "))
            camel = bool(re.search(r"[a-z][A-Z]|^[A-Z]{2,}$", w))
            if w.lower() in COMMON or w == "I":
                continue
            # mid-sentence capital, CamelCase/ACRONYM, or an opener whose lowercase form the text never uses
            if (camel or not opening or w.lower() not in lower_seen) and w not in found:
                found.append(w)
    return found


def apply(subject, kind=None, **opts) -> dict:
    kd, text = load_subject(subject, kind)
    if kd in ("series", "items", "table"):
        raise ValueError(f"forget-the-name reads text, not {kd}")
    kd, text = load_subject(subject, "text")
    if not str(text).strip():
        raise ValueError(f"forget-the-name reads text, not {kd}")
    sents = sentences(text)
    names = proper_nouns(sents)
    tag = {n: f"Entity-{chr(65 + i % 26)}{'' if i < 26 else i // 26}" for i, n in enumerate(names)}
    f, counts = [], {"name-driven": 0, "evidenced": 0, "unnamed": 0}
    for s in sents:
        ev = [w for w in re.findall(r"[a-z]+", s.lower()) if w in EVAL]
        if not ev:
            continue
        here = [n for n in names if re.search(r"\b" + re.escape(n) + r"\b", s)]
        anon = s
        for n in sorted(here, key=len, reverse=True):
            anon = re.sub(r"\b" + re.escape(n) + r"\b", tag[n], anon)
        cls = "unnamed" if not here else "evidenced" if EVIDENCE.search(s) else "name-driven"
        counts[cls] += 1
        f.append({"what": f"{cls}: {anon[:150]} [judgment: {', '.join(ev)}]", "class": cls, "names": here})
    judged = sum(counts.values())
    share = counts["name-driven"] / judged if judged else 0.0
    f.append({"what": "placeholders: " + (", ".join(f"{n}->{tag[n]}" for n in names) or "no proper nouns found")})
    return view(NAME, kd, f, f"{counts['name-driven']} of {judged} judgments rest on a name with no evidence; "
                f"{len(names)} proper nouns masked", name_driven_share=round(share, 4), names=names, **counts)


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["text"])
    ok["probe text: Max and TradingView are masked"] = "Max" in p["stats"]["names"] and "TradingView" in p["stats"]["names"]
    ok["probe text: 'Max wants it fast' is name-driven"] = any(
        x.get("class") == "name-driven" and "Entity-" in x["what"] and "fast" in x["what"] for x in p["findings"])
    q = apply("Goldman says the trade is great. The trade returned 12% so it is great. Bob is reliable because "
              "his last 40 calls were right.")
    ok["planted: Goldman verdict is name-driven"] = q["findings"][0]["class"] == "name-driven"
    ok["planted: the 12% verdict is unnamed evidence"] = q["findings"][1]["class"] == "unnamed"
    ok["planted: Bob's verdict carries its evidence"] = q["findings"][2]["class"] == "evidenced"
    ok["sentence-initial common word 'The' is not a proper noun"] = "The" not in q["stats"]["names"]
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
