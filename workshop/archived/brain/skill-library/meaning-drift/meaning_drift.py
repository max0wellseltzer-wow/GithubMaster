"""meaning_drift - apply seeded one-word mutations to a text in sequence and track two drift distances (content-word
drift and word-order drift) against two meaning flags (negation parity flipped, a number changed); report the edits
that flip meaning while the word distance stays small (backs the meaning-drift skill). MUTATE lens.

Mutations: swap two adjacent words, delete a content word, replace a word with another from the text, negate (add
or remove not/never/no), scale a number by 10. Seeded with random.Random("meaning-drift/<seed>").

    python meaning_drift.py --selftest
    python meaning_drift.py <note.md|text> [--opt steps=12 --opt seed=1 --opt ops=negate,swap] [--json]
"""
from __future__ import annotations

import random
import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]; sys.dont_write_bytecode = True; sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, STOP, load_subject, report, run_cli, view  # noqa: E402

NAME = "meaning-drift"
KINDS = {"text"}
OPS = ("swap", "delete", "replace", "negate", "number")
NEG = {"not", "never", "no"}
AUX = {"is", "are", "was", "were", "will", "would", "can", "could", "should", "does", "did", "do", "has", "have", "must"}
TOK = re.compile(r"[A-Za-z][A-Za-z'\-]*|\d+(?:\.\d+)?")


def _content(t):
    return {w.lower() for w in t if w.lower() not in STOP and len(w) >= 3 and not w[0].isdigit()}


def _bigrams(t):
    t = [w.lower() for w in t]
    return set(zip(t, t[1:]))


def _jd(a, b):
    return 0.0 if not a and not b else 1 - len(a & b) / len(a | b)


def mutate(t: list, op: str, rng) -> tuple:
    t = list(t)
    content = [i for i, w in enumerate(t) if w.lower() not in STOP and len(w) >= 3 and not w[0].isdigit()]
    if op == "swap" and len(t) > 1:
        i = rng.randrange(len(t) - 1)
        t[i], t[i + 1] = t[i + 1], t[i]
        return t, f"swap '{t[i + 1]}'<->'{t[i]}'"
    if op == "delete" and content:
        i = rng.choice(content)
        return t[:i] + t[i + 1:], f"delete '{t[i]}'"
    if op == "replace" and len(content) > 1:
        i, j = rng.sample(content, 2)
        old, t[i] = t[i], t[j]
        return t, f"replace '{old}'->'{t[j]}'"
    if op == "negate":
        neg = [i for i, w in enumerate(t) if w.lower() in NEG]
        if neg:
            i = rng.choice(neg)
            return t[:i] + t[i + 1:], f"remove '{t[i]}'"
        aux = [i for i, w in enumerate(t) if w.lower() in AUX]
        i = (rng.choice(aux) + 1) if aux else 0
        return t[:i] + ["not"] + t[i:], "insert 'not'"
    if op == "number":
        nums = [i for i, w in enumerate(t) if w[0].isdigit()]
        if nums:
            i = rng.choice(nums)
            old, t[i] = t[i], f"{float(t[i]) * 10:g}"
            return t, f"scale {old}->{t[i]}"
    return t, f"{op}: no target"


def apply(subject, kind=None, steps=12, seed=0, ops=None, **opts) -> dict:
    kd, text = load_subject(subject, kind)
    if kd in ("series", "items", "table"):
        raise ValueError(f"meaning-drift reads text, not {kd}")
    orig = TOK.findall(load_subject(subject, "text")[1])[:80]
    if len(orig) < 3:
        raise ValueError("need at least 3 words to drift")
    allowed = [o.strip() for o in str(ops).split(",")] if ops else list(OPS)
    if any(o not in OPS for o in allowed):
        raise ValueError(f"unknown op in {allowed}; choose from {OPS}")
    rng = random.Random(f"{NAME}/{seed}")
    c0, b0 = _content(orig), _bigrams(orig)
    neg0, num0 = sum(w.lower() in NEG for w in orig) % 2, sorted(w for w in orig if w[0].isdigit())
    cur, f, blind, cross, first_flip = orig, [], [], None, None
    for k in range(1, int(steps) + 1):
        cur, did = mutate(cur, rng.choice(allowed), rng)
        wd, od = _jd(c0, _content(cur)), _jd(b0, _bigrams(cur))
        flags = [x for x, on in (("negation", sum(w.lower() in NEG for w in cur) % 2 != neg0),
                                 ("number", sorted(w for w in cur if w[0].isdigit()) != num0)) if on]
        if flags and first_flip is None:
            first_flip = k
        if flags and wd < 0.2:
            blind.append(k)
        if cross is None and wd >= 0.5:
            cross = k
        f.append({"what": f"step {k}: {did}; word drift {wd:.2f}, order drift {od:.2f}"
                          + (f"; MEANING FLIPPED ({'+'.join(flags)})" if flags else ""), "word": round(wd, 3),
                  "order": round(od, 3), "flags": flags})
    return view(NAME, kd, f, f"after {steps} one-word edits word drift is {f[-1]['word']:.2f}; meaning first flipped at "
                f"step {first_flip}; {len(blind)} steps flip meaning under 0.2 word drift", first_flip=first_flip,
                crosses_half=cross, blind_steps=blind, final=" ".join(cur)[:200])


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["text"])
    ok["probe text: 12 steps recorded with both distances"] = len(p["findings"]) == 12 and "order drift" in p["findings"][0]["what"]
    ok["seeded: same seed gives the same walk"] = apply(PROBES["text"], seed=3)["stats"] == apply(PROBES["text"], seed=3)["stats"]
    q = apply("the nightly job will run tonight", ops="negate", steps=1)
    ok["planted negation: meaning flips at step 1 with zero word drift"] = (
        q["stats"]["first_flip"] == 1 and q["stats"]["blind_steps"] == [1] and "will not run" in q["stats"]["final"])
    n = apply("costs are 5 bps per trade", ops="number", steps=1)
    ok["planted number change: 5 -> 50 flags a meaning flip"] = n["findings"][0]["flags"] == ["number"]
    s = apply("alpha beta gamma delta", ops="swap", steps=1)
    ok["planted swap: word drift 0 but order drift > 0"] = s["findings"][0]["word"] == 0 and s["findings"][0]["order"] > 0
    for label, bad in (("too short", lambda: apply("hi")), ("unknown op", lambda: apply(PROBES["text"], ops="melt"))):
        try:
            bad()
            ok[f"planted bad input ({label}) is refused"] = False
        except ValueError:
            ok[f"planted bad input ({label}) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
