"""negotiation_table - lay a text out as a negotiation table (backs the negotiation-table skill). VANTAGE lens of
the point-of-view family.

Each sentence is credited to its party (the first actor in it: a Capitalised name, we, they, I, the buyer, the
seller, a session; grammar capitalises whatever opens a sentence, so a word there counts only if the text also
capitalises it mid-sentence or it goes straight on to a position word) and filed as a POSITION (wants, demands, offers, asks for, insists, will pay/accept), an INTEREST
(because, so that, in order to, needs, cares about, worried about) or a FALLBACK (otherwise, if not, walk away,
alternative, fallback, instead). Numeric limits are read as floors ("at least 100", "no less than") or ceilings
("at most 120", "no more than", "up to"); when one party has a floor and another a ceiling the lens computes the
zone of possible agreement (ZOPA) or the gap. Missing interests and fallbacks per party are listed - a party with no
known fallback is the one that can be pushed. Heuristic English patterns.

    python negotiation_table.py --selftest
    python negotiation_table.py <file|text> [--json]
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]; sys.dont_write_bytecode = True; sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, load_subject, report, run_cli, sentences, view  # noqa: E402

NAME = "negotiation-table"
KINDS = {"text", "plan"}
PARTY = r"\b(we|they|I|the buyer|the seller|the client|the vendor|[A-Z][a-z]+(?:-[a-z]+)?)\b"
SKIP = {"The", "A", "An", "If", "But", "Otherwise", "So", "And", "Then", "It", "This", "That", "Both", "Neither", "Costs",
        "Each", "Every", "All", "Any", "No", "Some"}
ACTS = r"\s+(?:(?:will|would)\s+\w+|wants?|demands?|offers?|asks?|insists?|proposes?|requires?|accepts?|needs?|cares?|walks?)\b"
CUES = {"fallback": r"\b(otherwise|if not|walk away|walks away|alternative|fallback|instead|or else|batna)\b",
        "interest": r"\b(because|so that|in order to|needs?|cares? about|worried about|afraid)\b",
        "position": r"\b(wants?|demands?|offers?|asks? for|insists?|will pay|will accept|proposes?|requires?|accepts?)\b"}
FLOOR = r"\b(?:at least|no less than|minimum of|min)\s+\$?([\d.,]+)"
CEIL = r"\b(?:at most|no more than|up to|maximum of|max)\s+\$?([\d.,]+)"


def _named(units) -> set:
    """Capitalised words standing after a sentence's first letter: there, only a name gets a capital."""
    return {m.group(1) for u in units for m in re.finditer(PARTY, u)
            if m.group(1)[:1].isupper() and re.search(r"[A-Za-z]", u[:m.start()])}


def party_of(s: str, named=frozenset()):
    for m in re.finditer(PARTY, s):
        p = m.group(1)
        if p in SKIP:
            continue
        if p.lower() in ("we", "they", "i"):
            return "we" if p.lower() == "we" else "they" if p.lower() == "they" else p
        opens = not re.search(r"[A-Za-z]", s[:m.start()])
        if p[:1].isupper() and opens and p not in named and not re.match(ACTS, s[m.end():], re.I):
            continue
        return p
    return None


def apply(subject, kind=None, **opts) -> dict:
    kd, val = load_subject(subject, kind)
    if kd not in KINDS:
        raise ValueError(f"negotiation-table reads text, not {kd}")
    table, limits = {}, {}
    units = list(val) if kd == "plan" else sentences(val)
    named = _named(units)
    for i, s in enumerate(units):
        p = party_of(s, named)
        if not p:
            continue
        low = s.lower()
        for slot, pat in CUES.items():
            if re.search(pat, low):                     # one sentence may fill several slots
                table.setdefault(p, {}).setdefault(slot, []).append(i + 1)
        for tag, pat in (("floor", FLOOR), ("ceiling", CEIL)):
            for m in re.finditer(pat, low):
                limits.setdefault(p, {})[tag] = float(m.group(1).replace(",", "").rstrip("."))
                table.setdefault(p, {})
    table = {p: v for p, v in table.items() if v or p in limits}
    if len(table) < 2:
        raise ValueError("a negotiation needs at least two parties with a position, interest, fallback or limit")
    f, unpinned = [], []
    for p, slots in table.items():
        miss = [x for x in ("position", "interest", "fallback") if x not in slots]
        if "fallback" in miss:
            unpinned.append(p)
        lim = ", ".join(f"{k} {v:g}" for k, v in limits.get(p, {}).items())
        f.append({"what": f"{p}: " + "; ".join(f"{k} s{','.join(map(str, v))}" for k, v in slots.items())
                          + (f"; limits {lim}" if lim else "") + (f"; MISSING {', '.join(miss)}" if miss else ""),
                  "party": p, "missing": miss})
    zopa = None
    floors = [(p, d["floor"]) for p, d in limits.items() if "floor" in d]
    ceils = [(p, d["ceiling"]) for p, d in limits.items() if "ceiling" in d]
    for pf, lo in floors:
        for pc, hi in ceils:
            if pf != pc:
                zopa = (lo, hi)
                f.append({"what": (f"ZOPA {lo:g}..{hi:g} between {pf} (floor) and {pc} (ceiling), width {hi - lo:g}"
                                   if lo <= hi else f"NO ZOPA: {pf} floor {lo:g} is above {pc} ceiling {hi:g} by {lo - hi:g}"),
                          "zopa": [lo, hi]})
    summ = (f"{len(table)} parties at the table; no known fallback for {', '.join(unpinned) or 'nobody'}; "
            + ("no numeric limits on both sides" if zopa is None else
               f"zone of agreement {zopa[0]:g}..{zopa[1]:g}" if zopa[0] <= zopa[1] else f"no zone, gap {zopa[0] - zopa[1]:g}"))
    return view(NAME, kd, f, summ, parties=list(table), no_fallback=unpinned, zopa=list(zopa) if zopa else None)


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["text"])
    ok["probe text: Max wants it fast is Max's position"] = any(x["party"] == "Max" and "position" not in x["missing"]
                                                                for x in p["findings"])
    deal = ("Acme wants at least 100 per licence because their costs rose. Acme will walk away otherwise. "
            "Bolt offers at most 120 per licence. Bolt needs the deal so that its launch stays on time.")
    q = apply(deal)
    ok["planted deal: ZOPA is 100..120"] = q["stats"]["zopa"] == [100.0, 120.0]
    ok["planted deal: Bolt has no fallback, Acme does"] = q["stats"]["no_fallback"] == ["Bolt"]
    ok["planted deal: Acme's position, interest and fallback are all filed"] = (
        next(x for x in q["findings"] if x.get("party") == "Acme")["missing"] == [])
    gap = apply("Acme demands at least 150. Bolt will pay no more than 120.")
    ok["planted gap: floor 150 above ceiling 120 reads NO ZOPA, gap 30"] = "gap 30" in gap["summary"]
    ok["party_of skips sentence-initial filler and finds we"] = party_of("If not, we walk away.") == "we"
    w = apply("Wherever this file says must, we stop. For real orders Bolt offers at most 5. Acme wants at least 3.")
    ok["sentence openers (Wherever, For) are not parties, and the names after them are"] = (
        w["stats"]["parties"] == ["Bolt", "Acme"] and party_of("Wherever this file says must, we stop.") == "we")
    ok["a word that opens a sentence is a party when the text names it mid-sentence too"] = (
        party_of("Acme sent it.", {"Acme"}) == "Acme" and party_of("Acme sent it.") is None)
    ok["a word that opens a sentence is a party when a position word follows"] = party_of("Acme will pay.") == "Acme"
    ok["determiners are never parties"] = party_of("Each will pay.") is None and party_of("We walk.") == "we"
    for label, bad in (("series", PROBES["series"]), ("one party", "Acme wants 5. Acme insists on 5.")):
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
