"""strip_adjectives - remove adjectives and adverbs and report how much factual content each sentence keeps (backs
the strip-adjectives skill). OBLITERATE lens of the point-of-view family.

Modifiers are found heuristically: a lexicon of common adjectives, -ly adverbs and adjective suffixes (-ous -ful -ive
-able -ible -less -ish -ic), minus a list of common nouns that share those endings. Numbers always count as facts.

    python strip_adjectives.py --selftest
    python strip_adjectives.py <note.md|text> [--json]
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]; sys.dont_write_bytecode = True; sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, STOP, load_subject, report, run_cli, sentences, view  # noqa: E402

NAME = "strip-adjectives"
KINDS = {"text"}
ADJ = set("""new old big small large huge tiny fast slow good bad great best better worse worst recent high low strong
weak clear easy hard simple quick nice amazing robust clean real true major minor key main massive solid perfect awesome
incredible fantastic brilliant crazy little whole entire full total various certain obvious smart serious tough heavy
light deep wide broad rich poor safe risky cheap expensive fresh latest early late wrong right huge stellar
somehow quite rather really perhaps maybe almost nearly pretty super""".split())
SUFFIX = re.compile(r"(ous|ful|ive|able|ible|less|ish|ic)$")
NOT_MOD = set("""only family reply apply supply daily early italy july rally belly ally fly july anomaly assembly
archive objective drive five give live olive table cable variable label stable tic logic topic music public basic metric
traffic critic panic clinic graphic arithmetic heuristic dish fish wish finish publish english polish""".split())
TOKEN = re.compile(r"[A-Za-z][A-Za-z'\-]*|[-+]?\d[\d,.]*%?")


def is_modifier(w: str) -> bool:
    lw = w.lower()
    if lw in NOT_MOD or lw in STOP or len(lw) < 3:
        return False
    return lw in ADJ or (lw.endswith("ly") and len(lw) > 4) or bool(SUFFIX.search(lw) and len(lw) > 5)


def apply(subject, kind=None, **opts) -> dict:
    kd, text = load_subject(subject, kind)
    if kd in ("series", "items", "table"):
        raise ValueError(f"strip-adjectives reads text, not {kd}")
    kd, text = load_subject(subject, "text")
    if not str(text).strip():
        raise ValueError(f"strip-adjectives reads text, not {kd}")
    f, before, after, stripped_all = [], 0, 0, []
    rows = []
    for s in sentences(text):
        toks = TOKEN.findall(s)
        content = [t for t in toks if t[0].isdigit() or t[0] in "+-" or (t.lower() not in STOP and len(t) >= 3)]
        mods = [t for t in content if t[0].isalpha() and is_modifier(t)]
        kept = [t for t in content if t not in mods]
        bare = " ".join(t for t in toks if t not in mods)
        ratio = len(kept) / max(1, len(content))
        before += len(content)
        after += len(kept)
        stripped_all += [m.lower() for m in mods]
        rows.append((ratio, s, mods, bare))
    if not rows:
        raise ValueError("no sentences")
    for ratio, s, mods, bare in rows:
        f.append({"what": f"{ratio:.0%} facts kept: {bare[:140]}" + (f"  [stripped: {', '.join(mods)}]" if mods else ""),
                  "ratio": round(ratio, 3), "stripped": mods})
    worst = min(rows, key=lambda r: r[0])
    total = after / max(1, before)
    f.append({"what": f"most decorated: {worst[1][:120]} ({1 - worst[0]:.0%} modifiers)"})
    return view(NAME, kd, f, f"residual factual content {total:.0%}: {len(stripped_all)} adjectives/adverbs removed "
                f"from {len(rows)} sentences", residual_ratio=round(total, 4), stripped=stripped_all,
                most_decorated=worst[1])


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["text"])
    ok["probe text: obviously, new, small and somehow are stripped"] = all(
        w in p["stats"]["stripped"] for w in ("obviously", "new", "small", "somehow"))
    ok["probe text: 3.4 survives as a fact"] = "3.4" in p["findings"][0]["what"]
    q = apply("The amazingly robust strategy delivered a truly fantastic 12% return. The job ran at 9pm.")
    ok["planted: four modifiers stripped from the pitch sentence"] = q["findings"][0]["stripped"] == [
        "amazingly", "robust", "truly", "fantastic"]
    ok["planted: the plain sentence keeps 100%"] = q["findings"][1]["ratio"] == 1.0
    ok["planted: the pitch is the most decorated sentence"] = q["stats"]["most_decorated"].startswith("The amazingly")
    ok["common nouns with adjective endings are kept (only, public, topic)"] = not any(
        is_modifier(w) for w in ("only", "public", "topic", "table"))
    try:
        apply("")
        ok["planted bad input (empty text) is refused"] = False
    except ValueError:
        ok["planted bad input (empty text) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
