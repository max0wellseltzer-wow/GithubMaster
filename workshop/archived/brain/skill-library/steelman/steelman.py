"""steelman - rebuild an opposing view at its strongest (backs the steelman skill). VANTAGE lens of the
point-of-view family.

Every claim sentence of the opposing text is scored for strength: number +2, mechanism (because/since/so) +2,
source +2, specificity (8+ content words) +1. Strawman markers and overreach are then repaired, not counted against
the view: sneer and filler words ("obviously", "somehow", "etc", "they say") are cut, absolutes are softened to the
defensible form (always -> usually, never -> rarely, all -> most, guaranteed -> likely) and "!" becomes ".". The
steelman is the top half (at least 3) of the repaired claims by strength, in their original order; the dropped
claims are listed as the view's weakest parts. Words inside quotation marks, or on a line opening with ">", are
someone's own words and are never repaired; a quote left open carries over into the next sentences, so a stray quote
mark leaves the rest as written. Heuristic word lists; it cannot invent evidence the text lacks.

    python steelman.py --selftest
    python steelman.py <file|text> [--json]
"""
from __future__ import annotations

import math
import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]; sys.dont_write_bytecode = True; sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, STOP, load_subject, numbers_with_units, report, run_cli, sentences, view, words  # noqa: E402

NAME = "steelman"
KINDS = {"text", "plan"}
CUT = r"\b(obviously|clearly|somehow|basically|simply|just|they say|of course|everyone knows)\b,?\s*|,?\s*\betc\b\.?"
SOFTEN = {"always": "usually", "never": "rarely", "all": "most", "none": "few", "guaranteed": "likely",
          "everyone": "most people", "nobody": "few people", "certainly": "probably", "impossible": "unlikely"}
SOURCE = r"\b(data|measured|log|test|source|according|sample|study|record|backtest|from)\b"
CAUSE = r"\b(because|since|so that|therefore|due to|which means)\b"


def strength(s: str) -> int:
    low = s.lower()
    return (2 * bool(numbers_with_units(s)) + 2 * bool(re.search(CAUSE, low)) + 2 * bool(re.search(SOURCE, low))
            + int(sum(w not in STOP for w in words(s)) >= 8))


def _parts(s: str, inside: bool = False):
    """([(segment, quoted)], whether a quote is still open at the end). A straight quote toggles, curly quotes open and
    close, and a line opening with ">" is all quotation."""
    if s.lstrip().startswith(">"):
        return [(s, True)], inside
    parts, start = [], 0
    for i, c in enumerate(s):
        opens, closes = not inside and c in '"\u201c', inside and c in '"\u201d'
        if opens or closes:
            cut = i + 1 if closes else i
            parts.append((s[start:cut], inside))
            start, inside = cut, not inside
    parts.append((s[start:], inside))
    return [p for p in parts if p[0]], inside


def repair(s: str, inside: bool = False):
    cuts, edits, out = 0, [], []
    parts = _parts(s, inside)[0]
    for seg, quoted in parts:
        if not quoted:
            seg, n = re.subn(CUT, "", seg, flags=re.I)
            cuts += n
            for a, b in SOFTEN.items():
                seg, n = re.subn(rf"\b{a}\b", b, seg, flags=re.I)
                if n and f"{a}->{b}" not in edits:
                    edits.append(f"{a}->{b}")
            if "!" in seg:
                seg = seg.replace("!", ".")
                if "!->." not in edits:
                    edits.append("!->.")
            seg = re.sub(r"\s{2,}", " ", seg)
        out.append(seg)
    edits = ([f"cut {cuts} sneer/filler"] if cuts else []) + edits
    t = "".join(out).strip()
    t = t[:1].upper() + t[1:] if t and not (parts and parts[0][1]) else t
    return t, edits


def apply(subject, kind=None, **opts) -> dict:
    kd, val = load_subject(subject, kind)
    if kd not in KINDS:
        raise ValueError(f"steelman rebuilds arguments in text, not {kd}")
    claims, inside = [], False
    for s in (val if kd == "plan" else sentences(val)):
        start = inside if kd == "text" else False      # a quote may run across sentences; each plan step stands alone
        inside = _parts(s, start)[1]
        if len(words(s)) >= 3:
            claims.append((s, start))
    if len(claims) < 2:
        raise ValueError("steelman needs at least 2 claims to choose the strongest")
    rows = []
    for i, (s, start) in enumerate(claims):
        r, edits = repair(s, start)
        rows.append({"i": i, "orig": s, "fixed": r, "edits": edits, "raw": strength(s), "score": strength(r)})
    k = max(3, math.ceil(len(rows) / 2)) if len(rows) > 3 else len(rows) - 1
    keep = {r["i"] for r in sorted(rows, key=lambda r: (-r["score"], r["i"]))[:k]}
    f = [{"what": f"KEEP s{r['i'] + 1} strength {r['score']}: {r['fixed'][:90]}"
                  + (f" [{', '.join(r['edits'])}]" if r["edits"] else ""), "claim": r["i"] + 1, "kept": True,
          "strength": r["score"]} for r in rows if r["i"] in keep]
    f += [{"what": f"DROP s{r['i'] + 1} strength {r['score']} (weakest part of the view): {r['orig'][:80]}",
           "claim": r["i"] + 1, "kept": False, "strength": r["score"]} for r in rows if r["i"] not in keep]
    steel = " ".join(r["fixed"] for r in rows if r["i"] in keep)
    gain = sum(rows[i]["score"] for i in keep) / len(keep) - sum(r["score"] for r in rows) / len(rows)
    nedit = sum(bool(r["edits"]) for r in rows)
    return view(NAME, kd, f, f"steelman from {len(keep)} of {len(rows)} claims, {nedit} repaired, mean strength "
                f"+{gain:.1f} over the whole: {steel[:160]}", steelman=steel, kept=sorted(i + 1 for i in keep),
                repaired=nedit)


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["text"])
    ok["probe text: the Sharpe 3.4 claim is kept and 'obviously' is cut"] = (
        1 in p["stats"]["kept"] and "obviously" not in p["stats"]["steelman"].lower())
    ok["probe text: 'the crowd is always wrong' is softened to 'usually'"] = (
        repair("They say the crowd is always wrong!")[0] == "The crowd is usually wrong.")
    planted = ("Trend following obviously never works. Costs ate 40 bps per trade in the 2019 backtest data, "
               "because turnover was high. Everyone knows it. Momentum crashed 30% in 2009 since shorts squeezed.")
    q = apply(planted)
    ok["planted: the two evidenced claims are kept, 'everyone knows it' is dropped"] = (
        {2, 4} <= set(q["stats"]["kept"]) and 3 not in q["stats"]["kept"])
    ok["planted: the kept overreach reads 'rarely works', not 'never'"] = repair("Trend obviously never works.")[0] == "Trend rarely works."
    ok["quoted words stay as written, the words around them are repaired"] = (
        repair('Max said "always test it" and never lied.')[0] == 'Max said "always test it" and rarely lied.')
    ok["curly quotes and '!' inside a quote stay too"] = (
        repair("We said \u201cnever stop!\u201d and never left!")[0] == "We said \u201cnever stop!\u201d and rarely left.")
    ok["a line opening with > is all quotation"] = repair("> always obviously test!") == ("> always obviously test!", [])
    q2 = apply('Max said "we always test 5 times. We never stop at 3 because data says so." and always lied. Costs are high.')
    ok["a quote split across a sentence break stays verbatim in both pieces"] = (
        '"we always test 5 times. We never stop at 3 because data says so." and usually lied' in q2["stats"]["steelman"])
    ok["a sentence inside a quote is not capitalised"] = repair("rarely.", inside=True)[0] == "rarely."
    ok["strength scores number, cause and source"] = strength("Costs were 5 bps because of data from the log.") == 6
    ok["probe plan: steelman keeps at least 3 steps"] = len(apply(PROBES["plan"])["stats"]["kept"]) >= 3
    for label, bad in (("series", PROBES["series"]), ("one claim", "Only one claim lives here.")):
        try:
            apply(bad)
            ok[f"planted bad input ({label}) is refused"] = False
        except ValueError:
            ok[f"planted bad input ({label}) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
