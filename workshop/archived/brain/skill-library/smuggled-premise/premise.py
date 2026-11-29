"""premise - the smuggled-premise test, before calling someone's text contradictory (backs the smuggled-premise skill).

From Max's Controlled Fire protocol (sec. 3): "Before alleging any internal contradiction in the user's text, run the
smuggled-premise test: name the user's sentence that forces each horn of the contradiction. If you supplied a bridge
premise yourself, the contradiction is yours, and reporting it as theirs is an error."

    from premise import test
    test(source_text, horns=[{"claim": ..., "quote": "their exact sentence"}, {...}], bridges=["premise I added"])
    # -> {verdict THEIRS | YOURS | UNSUPPORTED, per_horn[...], reasons[]}
    python premise.py --selftest
"""
from __future__ import annotations

import re
import sys

STOP = set("the a an and or of to in for on with is it this that be by as at are was were not no you we i".split())


def _norm(s):
    return re.sub(r"\s+", " ", s.strip().lower())


def _words(s):
    return {w for w in re.findall(r"[a-z][a-z0-9-]{2,}", s.lower()) if w not in STOP}


def test(source: str, horns, bridges=()) -> dict:
    if not isinstance(source, str) or not source.strip():
        raise ValueError("need the source text the contradiction is alleged in")
    if len(horns) < 2:
        raise ValueError("a contradiction needs at least two horns")
    src = _norm(source)
    per, reasons = [], []
    for i, h in enumerate(horns, 1):
        q = h.get("quote", "")
        found = bool(q.strip()) and _norm(q) in src
        related = bool(_words(q) & _words(h.get("claim", "")))
        per.append({"horn": i, "quoted": found, "shares_words": related})
        if not q.strip():
            reasons.append(f"horn {i} names no sentence of theirs")
        elif not found:
            reasons.append(f"horn {i}'s quote is not in the source (paraphrase or invention)")
        elif not related:
            # word overlap cannot judge support ("may hold clues" forces "keep branches" with no shared word),
            # so this is a note to read, not a verdict
            reasons.append(f"check by eye: horn {i}'s quote shares no words with its claim - does it really force it?")
    if bridges:
        reasons.append(f"{len(bridges)} bridge premise(s) supplied by you: " + "; ".join(bridges))
    if any(not p["quoted"] for p in per):
        verdict = "UNSUPPORTED"
    elif bridges:
        verdict = "YOURS"
    else:
        verdict = "THEIRS"
    return {"verdict": verdict, "per_horn": per, "reasons": reasons}


def _selftest() -> bool:
    ok = {}
    src = ("Why would I want to delete old branches? They may hold clues. Keep MAX_ONLY files out of commits. "
           "Never force push.")
    honest = test(src, [{"claim": "branches must be kept", "quote": "They may hold clues."},
                        {"claim": "old branches can be deleted", "quote": "Why would I want to delete old branches?"}])
    ok["both horns quoted from the source -> THEIRS (if no bridge)"] = honest["verdict"] == "THEIRS"
    # the real 10-12 slip: a question recorded as a rule needed a bridge ("a question means a ban")
    slip = test(src, [{"claim": "no branch is ever deleted", "quote": "Why would I want to delete old branches?"},
                      {"claim": "branches may be cleaned up", "quote": "They may hold clues."}],
                bridges=["a question about deleting means deleting is banned"])
    ok["a bridge premise you supplied makes the contradiction YOURS"] = slip["verdict"] == "YOURS"
    para = test(src, [{"claim": "never push", "quote": "Do not push anything ever."},
                      {"claim": "keep files", "quote": "Keep MAX_ONLY files out of commits."}])
    ok["a paraphrase posing as a quote -> UNSUPPORTED"] = (para["verdict"] == "UNSUPPORTED" and
                                                          "not in the source" in para["reasons"][0])
    off = test(src, [{"claim": "clues matter", "quote": "Never force push."},
                     {"claim": "clues do not matter", "quote": "They may hold clues."}])
    ok["a real quote with no link to its horn is flagged to check by eye (word overlap is not proof)"] = any(
        "check by eye: horn 1" in r for r in off["reasons"])
    ok["whitespace and case differences still match a real quote"] = test(
        src, [{"claim": "force push banned", "quote": "never   FORCE push."},
              {"claim": "keep clues", "quote": "they may hold clues."}])["verdict"] == "THEIRS"
    try:
        test(src, [{"claim": "x", "quote": "Never force push."}])
        ok["planted bad input (one horn) is rejected"] = False
    except ValueError:
        ok["planted bad input (one horn) is rejected"] = True
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
