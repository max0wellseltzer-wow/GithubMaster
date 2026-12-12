"""slip-detector - find typos, repeated words and self-corrections that mark rushed or loaded points (backs slip-detector).

TYPO: a word (4+ letters) used once that is one edit (insert, delete, substitute or swap two neighbours - Damerau)
from a word the same text uses at least 3 times - the text's own vocabulary is the dictionary. Both frequencies
count: a slip is a rare form next to a frequent form, so two forms used 2+ times each are both real, a once-used
word beside a twice-used one is left alone, and a small COMMON list of real English pairs (maker/marker, fred/feed,
trial/trail...) never slips; plurals and -s/-d endings are not counted. Found fast with a deletion-neighbourhood index (SymSpell idea).
DOUBLE: the same word twice in a row ("the the"; "that that" and "had had" are allowed). CORRECTION: I mean, sorry,
or rather, "wait," scratch that, I meant, typo, *word, ~~struck~~, (sic). Typos are kept only when they look like
a finger slip (5+ letters, same first letter, a neighbouring key, a doubled or neighbour-key extra letter, a
dropped inner letter, or a swap). Every sentence gets a slip count; sentences
with 2+ slips are RUSHED points, and the slip rate per 100 words says how fast the whole text was written.

    python slip_detector.py prompts.md
    python slip_detector.py --selftest
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import load_subject, view, run_cli, report, PROBES, sentences, words  # noqa: E402

KINDS = {"text", "plan"}
CORR = re.compile(r"\b(?:I mean|I meant|sorry|or rather|scratch that|typo)\b|\bwait\b(?=\s*[,:!-])|\(sic\)|~~[^~]+~~|"
                  r"(?<![\w*])\*[A-Za-z]+\b(?!\*)", re.I)
OK_DOUBLE = {"that", "had", "is", "do"}


def damerau1(a, b):
    """True if a and b are exactly one Damerau edit apart."""
    if a == b or abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        d = [i for i, (x, y) in enumerate(zip(a, b)) if x != y]
        return len(d) == 1 or (len(d) == 2 and d[1] == d[0] + 1 and a[d[0]] == b[d[1]] and a[d[1]] == b[d[0]])
    s, t = (a, b) if len(a) < len(b) else (b, a)
    i = next((k for k in range(len(s)) if s[k] != t[k]), len(s))
    return s[i:] == t[i + 1:]


_ROWS = ["qwertyuiop", "asdfghjkl", "zxcvbnm"]
_POS = {c: (r, i) for r, row in enumerate(_ROWS) for i, c in enumerate(row)}


def near_key(x, y):
    """Neighbouring keys on a qwerty keyboard (same row +-1, or adjacent row within 1 column)."""
    if x not in _POS or y not in _POS:
        return False
    (r1, c1), (r2, c2) = _POS[x], _POS[y]
    return abs(r1 - r2) <= 1 and abs(c1 - c2) <= 1 and x != y


def finger_slip(w, v):
    """Is rare word w a plausible finger slip of v (not just another real word one edit away)?"""
    if min(len(w), len(v)) < 5 or w[0] != v[0]:                      # short words and first letters: real-word pairs
        return False
    if len(w) == len(v):
        d = [i for i, (x, y) in enumerate(zip(w, v)) if x != y]
        return len(d) == 2 or near_key(w[d[0]], v[d[0]])          # a swap, or a neighbouring key
    if len(w) > len(v):                                              # an extra letter: doubled or a neighbour key
        i = next((k for k in range(len(v)) if w[k] != v[k]), len(v))
        return i > 0 and (w[i] == w[i - 1] or near_key(w[i], w[i - 1]) or (i + 1 < len(w) and near_key(w[i], w[i + 1])))
    i = next((k for k in range(len(w)) if w[k] != v[k]), len(w))     # a dropped letter, not the first or last
    return 0 < i < len(v) - 1 and len(w) >= 5


def _dels(w):
    return {w} | {w[:i] + w[i + 1:] for i in range(len(w))}


# Real English words that sit one finger-slip edit from another real word; never read as a slip.
COMMON = set("""maker marker fred feed reed need seed sees seen send sent rest test text tent form from farm firm
there three where were wear here hear hare heard though through thought trough tough quite quiet quit diary dairy
angel angle trail trial bread break board broad coarse course costs cost lose loose later latter cloth clothe
plane plan planet plant price prize spend speed spent steal steel still stall trade tread grade grand grant
breath breathe whole while white write wrote route router mode model node nodes code coder bars bears""".split())


def typos(ws):
    """{rare word: frequent word it is one edit from}.

    Both frequencies count: a slip is a word used ONCE next to a form used at least 3 times; two forms that each
    occur 2+ times are both real (so is a once-used word next to a twice-used one), and COMMON words never slip."""
    cnt = {}
    for w in ws:
        cnt[w] = cnt.get(w, 0) + 1
    idx = {}
    for v, c in cnt.items():
        if c >= 3 and len(v) >= 4:
            for d in _dels(v):
                idx.setdefault(d, set()).add(v)
    out = {}
    for w, c in cnt.items():
        if c != 1 or len(w) < 4 or w in COMMON:
            continue
        cands = set().union(*(idx.get(d, set()) for d in _dels(w)))
        for v in sorted(cands, key=lambda v: -cnt[v]):
            if (v != w and "'" not in w + v and damerau1(w, v) and finger_slip(w, v)
                    and not (w.rstrip("sd") == v.rstrip("sd") or w + "s" == v or v + "s" == w)):
                out[w] = v
                break
    return out


def apply(subject, kind=None, **opts) -> dict:
    kind, value = load_subject(subject, kind)
    if kind not in KINDS:
        raise ValueError(f"slip-detector reads {sorted(KINDS)}, not {kind}")
    sents = list(value) if kind == "plan" else sentences(value)
    allw = [w for s in sents for w in words(s)]
    if not allw:
        raise ValueError("no words to read")
    ty = typos(allw)
    rows, tot = [], {"typo": 0, "double": 0, "correction": 0}
    for i, s in enumerate(sents, 1):
        sl = [f"typo '{w}' (~{ty[w]})" for w in words(s) if w in ty]
        sl += [f"double '{m.group(1)} {m.group(1)}'" for m in re.finditer(r"\b(\w+)\s+\1\b", s, re.I)
               if m.group(1).lower() not in OK_DOUBLE and not m.group(1).isdigit()]
        sl += [f"correction '{m.group(0).strip()}'" for m in CORR.finditer(s)]
        for x in sl:
            tot[x.split()[0]] += 1
        if sl:
            rows.append({"what": f"{'RUSHED' if len(sl) >= 2 else 'slip  '} #{i} ({len(sl)}): {'; '.join(sl)} | {s.strip()[:70]}",
                         "sentence": i, "slips": len(sl), "detail": sl})
    rows.sort(key=lambda r: (-r["slips"], r["sentence"]))
    n = sum(tot.values())
    rate = 100 * n / len(allw)
    rushed = [r["sentence"] for r in rows if r["slips"] >= 2]
    summary = (f"{n} slip(s) in {len(allw)} words ({rate:.2f} per 100): {tot['typo']} typo, {tot['double']} doubled, "
               f"{tot['correction']} self-correction; {len(rushed)} rushed sentence(s)"
               + (f" (#{', #'.join(map(str, rushed[:6]))})" if rushed else ""))
    return view("slip-detector", kind, rows, summary, slips=n, per_100_words=round(rate, 3), rushed=rushed, **tot)


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["text"])
    ok["probe text is clean: no typo, no double"] = v["stats"]["typo"] == 0 and v["stats"]["double"] == 0
    plant = ("The screener reads the cache. The screener needs the the cache, I mean the scrrener cache. "
             "Run the screener again. Then post the result.")
    p = apply(plant)
    ok["planted: typo 'scrrener' (~screener) is found"] = any("scrrener" in d for r in p["findings"] for d in r["detail"])
    ok["planted: doubled 'the the' and 'I mean' make sentence #2 RUSHED"] = p["stats"]["rushed"] == [2] and p["stats"]["double"] == 1
    ok["damerau: a swap of neighbours is one edit, two substitutions are not"] = (damerau1("cahce", "cache")
                                                                                  and not damerau1("cxxhe", "cache"))
    real = apply("The marker moves. The marker stays. A maker builds it. We feed it. The feed is late. Fred reads it. "
                 "The trader sells. The trader buys. A tracer runs.")
    ok["planted real-word pairs (maker/marker, fred/feed, tracer/trader at 1 vs 2 uses) are not typos"] = real["stats"]["typo"] == 0
    ok["plurals are not typos"] = typos(["signal", "signal", "signals"]) == {}
    ok["*correction and ~~strike~~ count as self-corrections"] = apply("Use *lookback here. Set ~~20~~ 30 days.")["stats"]["correction"] == 2
    try:
        apply(PROBES["series"])
        ok["planted bad input (series) refused"] = False
    except ValueError:
        ok["planted bad input (series) refused"] = True
    return report(ok)


def main(argv):
    return run_cli("slip-detector", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
