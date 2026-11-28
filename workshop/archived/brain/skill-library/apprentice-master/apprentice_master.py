"""apprentice_master - read a text twice, as a master and as an apprentice (backs the apprentice-master skill).
PERSONA lens of the point-of-view family.

MASTER SKIPS: sentences whose content words are at least 70% already said earlier in the text (nothing new to a
reader who keeps up) - the master reads past them.
APPRENTICE NEEDS: what the text assumes the reader already holds -
  definite references  "the X" where X was never mentioned before ("the cache" in line one presumes you know it);
  acronyms             all-capital terms never expanded with a parenthesis;
  unitless numbers     numbers with no unit and no context word (not a year).
The lens lists both, the skip share (how much a master could cut) and the needs per 100 words (how far an
apprentice is from the text). Heuristic: "the X" uses the next content word as X.

    python apprentice_master.py --selftest
    python apprentice_master.py <file|text> [--json]
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]; sys.dont_write_bytecode = True; sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, STOP, load_subject, numbers_with_units, report, run_cli, sentences, view, words  # noqa: E402

NAME = "apprentice-master"
KINDS = {"text", "plan"}
GENERIC = set("way end time same first next last result results other new old one rest".split())


def needs(s: str, seen: set, expanded: set) -> list:
    out = []
    for m in re.finditer(r"\bthe\s+(?:(?:new|old|nightly|recent|whole)\s+)?([a-z][a-z\-]{2,})", s, re.I):
        x = m.group(1).lower()
        if x not in seen and x not in STOP and x not in GENERIC:
            out.append(f"'the {x}' never introduced")
    for m in re.finditer(r"\b([A-Z]{2,}[a-z]?)\b(\s*\()?", s):
        if not m.group(2) and m.group(1) not in expanded and m.group(1) not in ("I", "OK"):
            out.append(f"acronym {m.group(1)} not expanded")
    for v, unit, pos in numbers_with_units(s):
        if not unit and not (1900 <= v <= 2100 and v == int(v)):
            out.append(f"number {v:g} has no unit")
    return out


def apply(subject, kind=None, **opts) -> dict:
    kd, val = load_subject(subject, kind)
    if kd not in KINDS:
        raise ValueError(f"apprentice-master reads text or plans, not {kd}")
    sents = [s for s in (val if kd == "plan" else sentences(val)) if words(s)]
    if len(sents) < 2:
        raise ValueError("apprentice-master needs at least 2 sentences")
    seen, expanded, f = set(), set(), []
    skips, total_needs, nwords = [], 0, 0
    for i, s in enumerate(sents):
        content = {w for w in words(s) if w not in STOP and len(w) > 2}
        nwords += len(words(s))
        expanded |= set(re.findall(r"\b([A-Z]{2,}[a-z]?)\s*\(", s))
        nd = needs(s, seen, expanded)
        old = len(content & seen) / len(content) if content else 1.0
        if i and old >= 0.7:
            skips.append(i + 1)
            f.append({"what": f"master skips s{i + 1} ({old:.0%} already said): {s[:70]}", "skip": i + 1})
        if nd:
            total_needs += len(nd)
            f.append({"what": f"apprentice needs at s{i + 1}: {'; '.join(nd)}", "need": i + 1, "items": nd})
        seen |= content
    per100 = 100 * total_needs / max(1, nwords)
    return view(NAME, kd, f, f"master skips {len(skips)} of {len(sents)} sentences; apprentice needs {total_needs} "
                f"things explained ({per100:.1f} per 100 words)", skips=skips, needs=total_needs,
                needs_per_100=round(per100, 2))


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["text"])
    ok["probe text: 'the new screener' in s1 is never introduced"] = any(
        x.get("need") == 1 and any("screener" in it for it in x["items"]) for x in p["findings"])
    pl = apply(PROBES["plan"])
    ok["probe plan: 'the cache' and 'the screener' are presumed knowledge"] = sum(x.get("need", 0) > 0 for x in pl["findings"]) >= 3
    planted = ("A cache stores the bars. The cache is rebuilt nightly. The cache is rebuilt nightly by the job. "
               "Set the ATR to 14. The RSI (relative strength index) uses 14 bars.")
    q = apply(planted)
    ok["planted: the restated sentence s3 is a master skip"] = 3 in q["stats"]["skips"]
    ok["planted: 'the cache' after 'A cache' is not a need, 'the job' is"] = (
        not any("the cache" in it for x in q["findings"] for it in x.get("items", []))
        and any("the job" in it for x in q["findings"] for it in x.get("items", [])))
    items = [it for x in q["findings"] for it in x.get("items", [])]
    ok["planted: ATR is an unexpanded acronym, RSI (expanded) is not"] = (
        "acronym ATR not expanded" in items and not any("RSI" in it for it in items))
    ok["planted: '14' with no unit is flagged, year 2019 is not"] = (
        "number 14 has no unit" in items and not needs("In 2019 it rose.", set(), set()))
    for label, bad in (("series", PROBES["series"]), ("one sentence", "Only one sentence lives here.")):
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
