"""gut-check - score valence and arousal per sentence to separate feeling from fact (backs the gut-check skill).

A small hand lexicon gives each emotional word a VALENCE (-1 bad .. +1 good) and an AROUSAL (0 calm .. 1 excited); a
negator just before a word (not, never, no, n't) flips its valence. Exclamation marks and ALL-CAPS words add arousal.
FEELING = mean |valence| and arousal of the hits plus those boosts; FACT = numbers with units (bare years excluded),
file names / links / sources and measurement verbs. Each sentence is FEELING, FACT, MIXED or NEUTRAL, and the whole
text gets a circumplex quadrant (excited, tense, calm-content, low) from its mean valence and arousal.

    python gut_check.py verdict.md
    python gut_check.py --selftest
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import load_subject, view, run_cli, report, PROBES, sentences, numbers_with_units  # noqa: E402

KINDS = {"text", "plan"}
_LEX = """amazing:.9:.8 awesome:.9:.8 great:.8:.6 good:.6:.4 love:.9:.7 happy:.8:.6 excited:.7:.9 wonderful:.9:.7
beautiful:.8:.5 magnificent:.9:.7 perfect:.8:.6 brilliant:.8:.7 win:.7:.7 winning:.7:.7 fast:.3:.6 easy:.4:.3 nice:.5:.3
calm:.4:.1 fine:.3:.2 safe:.5:.2 hope:.5:.5 glad:.6:.4 proud:.7:.6 fascinating:.7:.7 fun:.7:.7 relief:.6:.3
bad:-.6:.5 terrible:-.9:.8 awful:-.9:.8 horrible:-.9:.8 hate:-.9:.8 angry:-.8:.9 furious:-.9:1 worried:-.6:.7
worry:-.6:.7 afraid:-.7:.8 scared:-.7:.8 fear:-.7:.8 panic:-.8:1 crash:-.7:.9 disaster:-.9:.9 broken:-.6:.6 fail:-.6:.6
fails:-.6:.6 failed:-.6:.6 failure:-.7:.6 lost:-.6:.6 lose:-.6:.6 wrong:-.6:.6 stupid:-.8:.7 goofy:-.3:.5 annoying:-.6:.6
frustrated:-.7:.8 sad:-.7:.3 tired:-.4:.2 boring:-.4:.1 junk:-.7:.5 waste:-.6:.5 mess:-.6:.6 dead:-.6:.4 ugly:-.6:.5
obviously:.1:.5 never:-.2:.6 always:.1:.5 wow:.5:.9 insane:-.1:.9 crazy:-.2:.9 huge:.2:.7 urgent:-.3:.9 asap:-.2:.9"""
LEX = {w: (float(v), float(a)) for w, v, a in (t.split(":") for t in _LEX.split())}
NEG = {"not", "never", "no", "dont", "don't", "isn't", "wasn't", "won't", "can't", "cannot", "didn't", "doesn't"}
FACT = re.compile(r"\w+\.(?:py|md|csv|json)\b|https?://|\[REAL[^\]]*\]|\b(?:according to|per|source|from)\s+[A-Z]|"
                  r"\b(?:measured|tested|counted|logged|backtest\w*|holdout|selftest|replicated|n\s*=\s*\d+)\b", re.I)


def score(s):
    toks = re.findall(r"[A-Za-z][A-Za-z']*", s)
    hits = []
    for i, t in enumerate(toks):
        lw = t.lower()
        if lw in LEX:
            v, a = LEX[lw]
            if i and toks[i - 1].lower() in NEG:
                v = -v
            hits.append((lw, v, a))
    caps = sum(1 for t in toks if len(t) >= 4 and t.isupper())
    bangs = s.count("!")
    feel = (sum(abs(v) + a for _, v, a in hits) / 2) + 0.3 * bangs + 0.3 * caps
    nums = [n for n in numbers_with_units(s) if not (1900 <= n[0] <= 2100 and not n[1])]
    fact = len(nums) + len(FACT.findall(s))
    val = sum(v for _, v, _ in hits) / len(hits) if hits else 0.0
    aro = min(1.0, (sum(a for _, _, a in hits) / len(hits) if hits else 0.0) + 0.15 * (bangs + caps))
    return {"feel": round(feel, 2), "fact": fact, "valence": round(val, 2), "arousal": round(aro, 2),
            "words": [h[0] for h in hits]}


def apply(subject, kind=None, **opts) -> dict:
    kind, value = load_subject(subject, kind)
    if kind not in KINDS:
        raise ValueError(f"gut-check reads {sorted(KINDS)}, not {kind}")
    sents = [s for s in (value if kind == "plan" else sentences(value)) if re.search(r"[A-Za-z]{2}", s)]
    if not sents:
        raise ValueError("no sentences to check")
    th = float(opts.get("feel", 0.6))
    rows, counts = [], {"FEELING": 0, "FACT": 0, "MIXED": 0, "NEUTRAL": 0}
    for i, s in enumerate(sents, 1):
        sc = score(s)
        cls = ("MIXED" if sc["feel"] >= th and sc["fact"] else "FEELING" if sc["feel"] >= th
               else "FACT" if sc["fact"] else "NEUTRAL")
        counts[cls] += 1
        rows.append({"what": f"{cls:7s} #{i} feel {sc['feel']:.2f} fact {sc['fact']} valence {sc['valence']:+.2f} "
                             f"arousal {sc['arousal']:.2f} {('[' + ','.join(sc['words']) + '] ') if sc['words'] else ''}{s[:80]}",
                     "n": i, "class": cls, **sc})
    hit = [r for r in rows if r["words"] or r["arousal"]]
    mv = sum(r["valence"] for r in hit) / len(hit) if hit else 0.0
    ma = sum(r["arousal"] for r in hit) / len(hit) if hit else 0.0
    quad = ("excited" if mv >= 0 else "tense") if ma >= 0.5 else ("calm-content" if mv >= 0 else "low")
    hot = max(rows, key=lambda r: r["feel"])
    summary = (f"{counts['FEELING']} feeling, {counts['FACT']} fact, {counts['MIXED']} mixed, {counts['NEUTRAL']} neutral "
               f"of {len(rows)}; mood {quad} (valence {mv:+.2f}, arousal {ma:.2f}); hottest #{hot['n']}")
    return view("gut-check", kind, rows, summary, quadrant=quad, valence=round(mv, 2), arousal=round(ma, 2), **counts)


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["text"])
    by = {r["n"]: r for r in v["findings"]}
    ok["probe: 'crowd is always wrong!' is FEELING with negative valence"] = by[7]["class"] == "FEELING" and by[7]["valence"] < 0
    ok["probe: 'Costs are small, maybe 5 bps' is FACT"] = by[4]["class"] == "FACT"
    p = apply("This is AMAZING, I love it! The holdout Sharpe was 0.41 on n=212 trades. It is terrible and broken but measured 3 times.")
    pc = [r["class"] for r in p["findings"]]
    ok["planted: feeling / fact / mixed sentences sorted correctly"] = pc == ["FEELING", "FACT", "MIXED"]
    ok["negation flips valence: 'not good' is negative"] = score("It is not good.")["valence"] < 0 < score("It is good.")["valence"]
    ok["caps and bangs raise arousal"] = score("this is BROKEN!!")["arousal"] > score("this is broken")["arousal"]
    ok["calm positive text lands calm-content"] = apply("It is fine. The result is good and safe.")["stats"]["quadrant"] == "calm-content"
    try:
        apply(PROBES["items"])
        ok["planted bad input (items) refused"] = False
    except ValueError:
        ok["planted bad input (items) refused"] = True
    return report(ok)


def main(argv):
    return run_cli("gut-check", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
