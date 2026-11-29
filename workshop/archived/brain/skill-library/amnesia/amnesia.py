"""amnesia - strip the reader's prior context and test whether a text stands alone (backs the amnesia skill).

A reader with amnesia has only this text. The lens flags what such a reader cannot resolve:
  pronoun     a sentence-initial it/this/that/these/those/they/he/she in the FIRST sentence (nothing earlier to point at),
              or a they/them with no named people anywhere in the text (an unnamed crowd)
  unnamed     "they say", "people say", "it is said", "everyone knows" - a source the reader cannot look up
  back-ref    again, as before, as discussed, previously, the above, earlier, last time, as usual, the old, the same, still
  id          a code like D161, #41, C1-C10, W6 or R1 that the text never explains (no "(", "=" or "is" after it)
  definite    "the X" at the first mention of X - the writer assumes the reader already knows which X (weight 0.25)
Stand-alone score = 1 - (strong flags + 0.25 x definite flags) / sentences, floored at 0. The amnesiac version
replaces every strong flag with [?] so the gaps are visible.

    python amnesia.py <file|text> [--json]
    python amnesia.py --selftest
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, STOP, load_subject, report, run_cli, sentences, view  # noqa: E402

KINDS = {"text"}
PRON = re.compile(r"^(it|this|that|these|those|they|he|she)\b", re.I)
CROWD = re.compile(r"\b(they|them)\b", re.I)
UNNAMED = re.compile(r"\b(they say|people say|it is said|everyone knows|some say)\b", re.I)
BACK = re.compile(r"\b(again|as before|as discussed|previously|the above|earlier|last time|as usual|the old|the same|still)\b", re.I)
ID = re.compile(r"(?<![\w#])(#\d+|[A-Z]{1,3}\d{1,4}(?:-[A-Z]{0,3}\d{1,4})?)\b")
DEF = re.compile(r"\bthe\s+(?:\w+\s+)?([a-z]{3,})\b", re.I)
NAMES = re.compile(r"\b(?:Max|[A-Z][a-z]+ [A-Z][a-z]+|team|people|traders|users)\b")


def apply(subject, kind=None, **opts) -> dict:
    k, text = load_subject(subject, kind)
    if k not in KINDS:
        raise ValueError(f"amnesia reads text, not {k}")
    sents = sentences(text)
    if not sents:
        raise ValueError("empty text")
    has_people = bool(NAMES.search(text))
    findings, strong, weak, seen, amnesiac = [], 0, 0, set(), []
    for i, s in enumerate(sents):
        flags = []
        if i == 0 and PRON.match(s):
            flags.append(("pronoun", PRON.match(s).group(0)))
        elif UNNAMED.search(s):
            flags.append(("unnamed", UNNAMED.search(s).group(0)))
        elif CROWD.search(s) and not (has_people and i > 0):
            flags.append(("pronoun", CROWD.search(s).group(0)))
        flags += [("back-ref", m.group(0)) for m in BACK.finditer(s)]
        for m in ID.finditer(s):
            if not re.search(re.escape(m.group(0)) + r"\s*(\(|=|:|is\b|means\b)", text):
                flags.append(("id", m.group(0)))
        defs = []
        for m in DEF.finditer(s):
            noun = m.group(1).lower()
            if noun not in STOP and noun not in seen and not re.search(r"\b(?:a|an)\s+(?:\w+\s+)?" + noun + r"\b", " ".join(sents[:i + 1]), re.I):
                defs.append(m.group(0))
        seen |= {w.lower() for w in re.findall(r"[A-Za-z]{3,}", s)}
        strong += len(flags)
        weak += len(defs)
        out = s
        for _, tok in flags:
            out = re.sub(r"\b" + re.escape(tok) + r"(?!\w)", "[?]", out, count=1)
        amnesiac.append(out)
        for kind_, tok in flags:
            findings.append({"what": f"{kind_:<9} '{tok}' in: {s[:100]}", "flag": kind_, "token": tok})
        for d in defs:
            findings.append({"what": f"definite  '{d}' assumes the reader knows which one", "flag": "definite", "token": d})
    score = max(0.0, 1 - (strong + 0.25 * weak) / len(sents))
    findings.append({"what": "amnesiac version: " + " ".join(amnesiac)[:300], "amnesiac": " ".join(amnesiac)})
    return view("amnesia", k, findings, f"stand-alone score {score:.2f}: {strong} unresolvable references and "
                f"{weak} assumed definites in {len(sents)} sentences", score=round(score, 3), strong=strong, definite=weak)


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["text"])
    toks = {(f["flag"], f["token"].lower()) for f in v["findings"] if "flag" in f}
    ok["probe: 'again' and 'the old' are back-references"] = ("back-ref", "again") in toks and ("back-ref", "the old") in toks
    ok["probe: 'the new screener' is an assumed definite"] = any(f == "definite" and "screener" in t for f, t in toks)
    ok["probe: 'They say' is an unnamed source; score below 1"] = ("unnamed", "they say") in toks and v["stats"]["score"] < 1
    p = apply("It broke after D161 as discussed.")
    ok["planted: pronoun, unexplained id and back-ref all flagged"] = {f["flag"] for f in p["findings"] if "flag" in f} >= {"pronoun", "id", "back-ref"}
    ok["planted: the amnesiac version hides them as [?]"] = p["findings"][-1]["amnesiac"].count("[?]") == 3
    ok["planted: a self-contained text scores 1.0"] = apply("A cache stores bars. The cache is rebuilt nightly.")["stats"]["score"] == 1.0
    try:
        apply(PROBES["series"])
        ok["planted bad input (a series) is refused"] = False
    except ValueError:
        ok["planted bad input (a series) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli("amnesia", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
