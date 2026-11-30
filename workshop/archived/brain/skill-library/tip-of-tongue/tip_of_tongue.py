"""tip-of-tongue - find vague placeholders and list what each leaves unnamed (backs the tip-of-tongue skill).

Each placeholder family names the KIND of thing left unsaid: that thing / stuff -> an object, somehow -> a method,
somewhere -> a place, someone -> an actor, sometime / at some point -> a time, etc / and so on -> the rest of a list
(the items before it are shown as the pattern to continue), the usual / you know -> a shared assumption, kind of /
sort of -> a precise term, that one / the other one -> a referent, and "It ..." opening a sentence after one that
names 2+ candidate things -> an ambiguous antecedent. Candidate fillers are the content words of the same and the
previous sentence, ranked by how often the whole text uses them. Heuristic patterns.

    python tip_of_tongue.py prompt.md
    python tip_of_tongue.py --selftest
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import load_subject, view, run_cli, report, PROBES, sentences, words, STOP  # noqa: E402

KINDS = {"text", "plan"}
FAMILIES = [
    ("object", r"\b(?:th(?:at|is|e) thing(?:y|s)?|thingy|whatsit|whatchamacallit|stuff|something)\b"),
    ("method", r"\bsomehow\b"),
    ("place", r"\bsomewhere\b"),
    ("actor", r"\b(?:someone|somebody|some guy)\b"),
    ("time", r"\b(?:sometime|at some point|one day|eventually)\b"),
    ("rest of a list", r"\b(?:etc\.?|and so on|and so forth|or whatever|and the like|and stuff)"),
    ("shared assumption", r"\b(?:the usual|as usual|you know|obviously the)\b"),
    ("precise term", r"\b(?:kind of|sort of|-ish)\b"),
    ("referent", r"\b(?:that one|the other one|the one)\b"),
]
VAGUE = set("thing things thingy stuff something somehow somewhere someone somebody sometime etc usual kind sort".split())


def apply(subject, kind=None, **opts) -> dict:
    kind, value = load_subject(subject, kind)
    if kind not in KINDS:
        raise ValueError(f"tip-of-tongue reads {sorted(KINDS)}, not {kind}")
    sents = list(value) if kind == "plan" else sentences(value)
    allw = [w for s in sents for w in words(s)]
    if not allw:
        raise ValueError("no words to read")
    freq = {}
    for w in allw:
        if w not in STOP and w not in VAGUE and len(w) > 2:
            freq[w] = freq.get(w, 0) + 1
    content = lambda s: [w for w in dict.fromkeys(words(s)) if w in freq]
    f, by = [], {}
    for i, s in enumerate(sents):
        near = content(s) + (content(sents[i - 1]) if i else [])
        cands = sorted(dict.fromkeys(near), key=lambda w: -freq[w])[:4]
        for fam, rx in FAMILIES:
            for m in re.finditer(rx, s, re.I):
                extra = ""
                if fam == "rest of a list":
                    items = [x.strip() for x in re.split(r",|\band\b", s[:m.start()]) if x.strip()][-3:]
                    extra = f"; continue the pattern of: {' | '.join(items)}" if items else ""
                by[fam] = by.get(fam, 0) + 1
                f.append({"what": f"'{m.group(0)}' leaves {fam.upper()} unnamed in #{i + 1}: {s[:70]}  -> candidates: "
                                  f"{', '.join(cands) or 'none nearby'}{extra}", "placeholder": m.group(0).lower(),
                          "unnamed": fam, "sentence": i + 1, "candidates": cands})
        if i and re.match(r"\s*(?:It|This|That)\b(?!\s+(?:is|was)\s+(?:a|an|the)\b)", s):
            prev = [w for w in content(sents[i - 1])][:5]
            if len(prev) >= 2:
                by["antecedent"] = by.get("antecedent", 0) + 1
                f.append({"what": f"'{s.split()[0]}' in #{i + 1} could point at any of: {', '.join(prev)}",
                          "placeholder": s.split()[0].lower(), "unnamed": "antecedent", "sentence": i + 1, "candidates": prev})
    dens = 100 * len(f) / len(allw)
    summary = (f"{len(f)} unnamed referent(s) ({dens:.1f} per 100 words)"
               + (": " + ", ".join(f"{k} {v}" for k, v in sorted(by.items(), key=lambda kv: -kv[1])) if by else ""))
    return view("tip-of-tongue", kind, f, summary, unnamed=len(f), per_100_words=round(dens, 2), by_kind=by)


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["text"])
    ph = {x["placeholder"] for x in v["findings"]}
    ok["probe: 'Somehow' (method) and 'etc' (rest of a list) are found"] = {"somehow", "etc."} <= ph
    p = apply("Fix the cache, the screener and the forward record etc. Then send that thing to someone somewhere.")
    fams = [x["unnamed"] for x in p["findings"]]
    ok["planted: list / object / actor / place placeholders all found"] = sorted(fams) == ["actor", "object", "place", "rest of a list"]
    ok["planted: 'etc' shows the list pattern it continues"] = "forward record" in p["findings"][0]["what"]
    a = apply("The screener reads the cache and the ledger. It breaks every night.")
    ok["planted ambiguous 'It' after two candidates is flagged"] = a["findings"][-1]["unnamed"] == "antecedent"
    ok["candidates come from nearby key terms"] = "cache" in p["findings"][1]["candidates"] or "screener" in p["findings"][1]["candidates"]
    ok["a precise text has no placeholders"] = apply("Rebuild cache.db from bars.csv at 02:00 UTC.")["stats"]["unnamed"] == 0
    try:
        apply(PROBES["series"])
        ok["planted bad input (series) refused"] = False
    except ValueError:
        ok["planted bad input (series) refused"] = True
    return report(ok)


def main(argv):
    return run_cli("tip-of-tongue", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
