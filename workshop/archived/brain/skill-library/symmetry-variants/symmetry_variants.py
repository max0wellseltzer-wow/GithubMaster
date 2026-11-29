"""symmetry_variants - subject-object, positive-negative and past-present variants of each sentence (backs symmetry-variants).

Each sentence is split at its pivot verb: the first auxiliary (is, was, will, ...) or the first word after the
subject that ends in -s or -ed or is a known verb. Then three variants are written:
  swap     object + pivot + subject     ("the dog bit the man" -> "the man bit the dog")
  flip     "not" after an auxiliary pivot, did/does/do not before a full verb, or a "not" removed
  tense    is<->was, are<->were, will<->did, has<->had, -ed -> -s and -s -> -ed on the pivot
A sentence is SWAP-INVARIANT when its pivot is a symmetric relation (equals, correlates with, matches, meets,
resembles, is similar to, is the same as, agrees with) or subject and object are the same words: the swap says the
same thing. Otherwise the swap is a DIFFERENT CLAIM - read both and ask which one the evidence supports.

    python symmetry_variants.py <file|text> [--json]
    python symmetry_variants.py --selftest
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
AUX = {"is", "are", "was", "were", "will", "can", "could", "should", "must", "would", "has", "have", "had", "does", "did"}
VERBS = {"say", "says", "said", "came", "comes", "wants", "want", "lost", "beat", "beats", "bit", "made", "makes",
         "drives", "drove", "causes", "caused", "needs", "uses", "used", "runs", "ran", "stop", "stops", "equals",
         "matches", "meets", "resembles", "correlates"}
TENSE = {"is": "was", "was": "is", "are": "were", "were": "are", "will": "did", "did": "will", "has": "had",
         "had": "has", "came": "comes", "comes": "came", "lost": "loses", "says": "said", "said": "says", "bit": "bites"}
PAST = {"lost": "lose", "bit": "bite", "came": "come", "said": "say", "made": "make", "drove": "drive", "ran": "run",
        "used": "use", "caused": "cause"}
SYM = re.compile(r"\b(equals?|correlates?( with)?|match(es)?|meets?|resembles?|similar to|same as|agrees? with|"
                 r"married to|adjacent to|parallel to)\b", re.I)


def _pivot(toks):
    for i, t in enumerate(toks[1:], 1):
        lw = t.lower().strip(",")
        if lw in AUX or lw in VERBS or (lw not in STOP and len(lw) > 3 and (lw.endswith("ed") or (lw.endswith("s") and not lw.endswith("ss")))):
            return i
    return None


def variants(s):
    body = s.strip().rstrip(".!?")
    toks = body.split()
    p = _pivot(toks)
    if p is None or p == len(toks) - 1:
        return None
    subj, verb, obj = " ".join(toks[:p]), toks[p], " ".join(toks[p + 1:])
    vl = verb.lower()
    if obj.lower().startswith("not "):
        flip = f"{subj} {verb} {obj[4:]}"
    elif vl in AUX:
        flip = f"{subj} {verb} not {obj}"
    elif vl in PAST or vl.endswith("ed"):
        flip = f"{subj} did not {PAST.get(vl, vl[:-2])} {obj}"
    elif vl.endswith("s"):
        flip = f"{subj} does not {vl[:-1]} {obj}"
    else:
        flip = f"{subj} do not {vl} {obj}"
    tv = TENSE.get(vl) or (vl[:-2] + "s" if vl.endswith("ed") else vl[:-1] + "ed" if vl.endswith("s") else vl)
    tense = f"{subj} {tv} {obj}"
    swap = f"{obj[0].upper() + obj[1:]} {verb} {subj[0].lower() + subj[1:]}"
    inv = bool(SYM.search(f"{verb} {obj}")) or subj.lower() == obj.lower()
    return {"swap": swap + ".", "flip": flip + ".", "tense": tense + ".", "invariant": inv, "pivot": verb}


def apply(subject, kind=None, **opts) -> dict:
    k, text = load_subject(subject, kind)
    if k not in KINDS:
        raise ValueError(f"symmetry-variants reads text, not {k}")
    sents = sentences(text)
    if not sents:
        raise ValueError("empty text")
    findings, skipped = [], 0
    for s in sents:
        v = variants(s)
        if v is None:
            skipped += 1
            continue
        tag = "SWAP-INVARIANT" if v["invariant"] else "DIFFERENT CLAIM"
        findings.append({"what": f"{tag} [{v['pivot']}] {s[:60]} | swap: {v['swap'][:60]} | flip: {v['flip'][:60]} | "
                                 f"tense: {v['tense'][:60]}", "sentence": s, **v})
    inv = sum(f["invariant"] for f in findings)
    return view("symmetry-variants", k, findings, f"{len(findings)} sentences varied ({skipped} without a pivot); "
                f"{inv} swap-invariant, {len(findings) - inv} turn into a different claim when swapped",
                varied=len(findings), invariant=inv, skipped=skipped)


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["text"])
    ok["probe: at least 5 sentences get variants"] = v["stats"]["varied"] >= 5
    crowd = next(f for f in v["findings"] if f["sentence"].startswith("They say"))
    ok["probe: 'They say ...' pivots on say and swaps to the crowd saying them"] = crowd["pivot"] == "say" and crowd["swap"].startswith("The crowd")
    d = variants("The dog bit the man.")
    ok["planted: dog bit man -> man bit dog, a different claim"] = d["swap"] == "The man bit the dog." and not d["invariant"]
    ok["planted: 'Gold correlates with silver' is swap-invariant"] = variants("Gold correlates with silver.")["invariant"]
    j = variants("The job failed overnight.")
    ok["planted: flip and tense on 'failed'"] = j["flip"] == "The job did not fail overnight." and j["tense"] == "The job fails overnight."
    try:
        apply(PROBES["series"])
        ok["planted bad input (a series) is refused"] = False
    except ValueError:
        ok["planted bad input (a series) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli("symmetry-variants", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
