"""machine_eye - read a text the way a parser or tokenizer does: word and approximate sub-word token counts, where a
naive sentence splitter disagrees with a careful one, pronouns with more than one candidate antecedent, quantifiers a
literal reader takes as universal, time words with no clock to anchor them, and bare numbers with no unit (backs the
machine-eye skill). The sub-word count is an estimate (about 4 characters a token), not a real tokenizer.

    python machine_eye.py <file|text> [--json]
    python machine_eye.py --selftest
"""
from __future__ import annotations

import math
import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]; sys.dont_write_bytecode = True; sys.path.insert(0, str(SK / "pov-core"))
from pov_core import (PROBES, STOP, load_subject, numbers_with_units, report, run_cli, sentences, view,  # noqa: E402
                      words)

KINDS = {"text"}
PRONOUN = {"it", "they", "them", "this", "these", "those", "its", "their"}
UNIVERSAL = {"always", "never", "all", "every", "none", "everyone", "nothing", "nobody", "any", "everything", "only"}
RELTIME = re.compile(r"\b(next (?:week|month|year|time)|tomorrow|yesterday|soon|recent(?:ly)?|later|now|today|"
                     r"last (?:week|month|year|time)|again)\b", re.I)
ABBREV = {"etc", "e.g", "i.e", "vs", "mr", "dr", "approx", "fig", "no", "u.s", "inc", "st"}


def _nounish(w: str) -> bool:
    """Crude antecedent filter: content word, not an adverb, past verb, quantifier or time word."""
    return (w not in STOP and len(w) > 3 and not w.endswith(("ly", "ed")) and w not in UNIVERSAL
            and w not in {"next", "last", "want", "wants", "says", "lost", "better", "worse", "week", "fast"})


def subword_tokens(text: str) -> int:
    n = 0
    for tok in re.findall(r"[A-Za-z]+|\d+|[^\sA-Za-z\d]", text):
        n += math.ceil(len(tok) / 4) if tok[0].isalpha() else (math.ceil(len(tok) / 3) if tok[0].isdigit() else 1)
    return n


def apply(subject, kind=None, **opts) -> dict:
    kind, text = load_subject(subject, kind)
    if kind not in KINDS:
        raise ValueError(f"machine-eye reads text, not {kind}")
    if not text.strip():
        raise ValueError("empty text")
    sents = sentences(text)
    naive = [s for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s]
    f = []
    for frag in naive:          # fragments a naive splitter would cut at an abbreviation
        last = re.findall(r"([A-Za-z.]+)\.$", frag)
        if last and last[-1].lower().rstrip(".") in ABBREV:
            f.append({"what": f"AMBIGUOUS PERIOD at '{last[-1]}.': abbreviation or sentence end, a parser must guess "
                              f"- '{frag[-40:]}'", "type": "split"})
    prev_nouns = []
    for i, s in enumerate(sents, 1):
        ws = words(s)
        for j, w in enumerate(ws):
            if w in PRONOUN:
                cands = list(dict.fromkeys(prev_nouns + [x for x in ws[:j] if _nounish(x)]))
                if len(cands) >= 2:
                    f.append({"what": f"AMBIGUOUS '{w}' in s{i}: {len(cands)} candidates, e.g. {cands[-4:]}",
                              "type": "pronoun", "candidates": cands[-4:]})
            if w in UNIVERSAL:
                f.append({"what": f"LITERAL '{w}' in s{i}: a machine reads this as a universal with zero exceptions",
                          "type": "universal"})
        for m in RELTIME.finditer(s):
            f.append({"what": f"UNANCHORED '{m.group(0)}' in s{i}: no date to resolve it against", "type": "time"})
        for v, unit, _ in numbers_with_units(s):
            if not unit:
                f.append({"what": f"BARE NUMBER {v:g} in s{i}: no unit, a parser cannot tell what it measures",
                          "type": "number"})
        prev_nouns = [x for x in ws if _nounish(x)][-4:]
    counts = {}
    for x in f:
        counts[x["type"]] = counts.get(x["type"], 0) + 1
    wt, st = len(words(text)), subword_tokens(text)
    summary = (f"{wt} words ~ {st} sub-word tokens ({st / max(1, wt):.2f}/word); careful split {len(sents)} vs naive "
               f"{len(naive)} sentences; " + ", ".join(f"{n} {k}" for k, n in sorted(counts.items())))
    return view("machine-eye", kind, f, summary, words=wt, subword_tokens=st, sentences=len(sents),
                naive_sentences=len(naive), **{k + "_flags": n for k, n in counts.items()})


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["text"])
    ok["probe text: 'never', 'always' read as universals"] = sum(f["type"] == "universal" for f in v["findings"]) >= 2
    ok["probe text: 'next week' and 'again' are unanchored"] = {"next week", "again"} <= {
        re.findall(r"'(.+?)'", f["what"])[0] for f in v["findings"] if f["type"] == "time"}
    ok["probe text: naive splitter is fooled by 'etc.'"] = any(f["type"] == "split" and "etc" in f["what"]
                                                               for f in v["findings"])
    amb = apply("The cache feeds the screener. It failed.")
    ok["planted pronoun 'It' after two nouns is AMBIGUOUS"] = any(f["type"] == "pronoun" for f in amb["findings"])
    clear = apply("The cache failed. Restart nothing.")
    ok["planted text without pronouns has no pronoun flag"] = not any(f["type"] == "pronoun" for f in clear["findings"])
    ok["sub-word estimate: 'aaaaaaaa 1234' is 2 + 2 tokens"] = subword_tokens("aaaaaaaa 1234") == 4
    ok["planted bare number is flagged, a number with a unit is not"] = (
        any(f["type"] == "number" for f in apply("Set it to 42.")["findings"])
        and not any(f["type"] == "number" for f in apply("Wait 42 days.")["findings"]))
    try:
        apply(PROBES["series"])
        ok["planted bad input (a series) is refused"] = False
    except ValueError:
        ok["planted bad input (a series) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli("machine-eye", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
