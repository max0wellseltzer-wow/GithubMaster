"""tribe_view - measure the in-group and out-group language of a text (backs the tribe-view skill). VALUE lens of
the point-of-view family.

Each sentence is counted for in-group markers (we, us, our, ours, our team) and out-group markers (they, them,
their, the crowd, the market, others, competitors, everyone else, retail) and scored for valence with small
positive and negative word lists. The valence of each sentence is credited to the side(s) it names. The lens reports
the in:out mention ratio, the mean valence of each side, the sentiment gap (in minus out - positive means the text
flatters us and runs down them) and the us-versus-them sentences that name both sides. "US" and "U.S." are the country,
not "us", unless the whole sentence is in capitals. Word lists, not syntax: "they" and "them" may refer to things, not
people, and are counted anyway.

    python tribe_view.py --selftest
    python tribe_view.py <file|text> [--json]
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]; sys.dont_write_bytecode = True; sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, load_subject, mean, report, run_cli, sentences, view, words  # noqa: E402

NAME = "tribe-view"
KINDS = {"text", "plan"}
IN = r"\b(we|us|our|ours|ourselves|our team)\b"
OUT = r"\b(they|them|their|theirs|the crowd|the market|others|competitors|everyone else|retail|the herd)\b"
POS = set("better best good great win wins won right smart edge strong clean fast careful honest calibrated beat beats "
          "works profit robust".split())
NEG = set("wrong worse worst bad lose loses lost dumb stupid slow sloppy fail fails failed panic naive overfit late "
          "crash broken noise".split())


def valence(s: str) -> int:
    w = words(s)
    return sum(x in POS for x in w) - sum(x in NEG for x in w)


def _no_country(s: str) -> str:
    return s if s.upper() == s else re.sub(r"\bUS\b|\bU\.S\.", "", s)


def apply(subject, kind=None, **opts) -> dict:
    kd, val = load_subject(subject, kind)
    if kd not in KINDS:
        raise ValueError(f"tribe-view reads text, not {kd}")
    sents = val if kd == "plan" else sentences(val)
    rows = []
    for i, s in enumerate(sents):
        low = _no_country(s).lower()
        a, b = len(re.findall(IN, low)), len(re.findall(OUT, low))
        if a or b:
            rows.append((i, s, a, b, valence(s)))
    if not rows:
        raise ValueError("no in-group or out-group language to measure")
    nin, nout = sum(r[2] for r in rows), sum(r[3] for r in rows)
    vin = [r[4] for r in rows if r[2]]
    vout = [r[4] for r in rows if r[3]]
    mi, mo = (mean(vin) if vin else 0.0), (mean(vout) if vout else 0.0)
    gap = mi - mo
    f = []
    for i, s, a, b, v in rows:
        side = "US-vs-THEM" if a and b else "us" if a else "them"
        f.append({"what": f"s{i + 1} {side} (in {a}, out {b}, valence {v:+d}) | {s[:80]}", "sentence": i + 1,
                  "side": side, "valence": v})
    both = [x for x in f if x["side"] == "US-vs-THEM"]
    tilt = "flatters us over them" if gap > 0.5 else "runs us down against them" if gap < -0.5 else "even-handed"
    return view(NAME, kd, f, f"in:out mentions {nin}:{nout}; valence us {mi:+.2f}, them {mo:+.2f}, gap {gap:+.2f} - "
                f"{tilt}; {len(both)} us-versus-them sentences", in_mentions=nin, out_mentions=nout,
                us_valence=round(mi, 3), them_valence=round(mo, 3), gap=round(gap, 3), us_vs_them=len(both))


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["text"])
    ok["probe text: 'we stop' is in-group, 'the crowd is always wrong' is out-group with negative valence"] = (
        p["stats"]["in_mentions"] >= 2 and p["stats"]["out_mentions"] >= 2 and p["stats"]["them_valence"] < 0)
    planted = ("We are careful and our edge is real. They panic and lose. The crowd is naive. "
               "We win because they are slow. Our team ships clean code.")
    q = apply(planted)
    ok["planted: the text flatters us over them (gap > 0.5)"] = q["stats"]["gap"] > 0.5 and "flatters us" in q["summary"]
    ok["planted: 'We win because they are slow' is the one us-versus-them sentence"] = (
        q["stats"]["us_vs_them"] == 1 and [x["sentence"] for x in q["findings"] if x["side"] == "US-vs-THEM"] == [4])
    ok["planted counts: 4 in-group (We, our, We, Our), 3 out-group (They, The crowd, they)"] = (
        (q["stats"]["in_mentions"], q["stats"]["out_mentions"]) == (4, 3))
    m = apply("We were sloppy and lost money. They were careful and right.")
    ok["planted self-critique: negative gap reads 'runs us down'"] = m["stats"]["gap"] < -0.5
    ok["'US stocks' is the country, not us"] = apply("US stocks fell. We are fine.")["stats"]["in_mentions"] == 1
    ok["'U.S.' is the country too"] = apply("We hold U.S. bonds.")["stats"]["in_mentions"] == 1
    ok["a lower-case 'us' still counts"] = apply("They told us.")["stats"]["in_mentions"] == 1
    ok["in a sentence all in capitals US may be us"] = apply("THEY TOLD US.")["stats"]["in_mentions"] == 1
    ok["valence counts positives minus negatives"] = valence("good good bad") == 1
    for label, bad in (("series", PROBES["series"]), ("no group words", "The cache was rebuilt. The bars arrived.")):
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
