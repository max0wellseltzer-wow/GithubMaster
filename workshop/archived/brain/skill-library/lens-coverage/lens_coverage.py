"""lens-coverage - which point-of-view lenses did a review use, and which subfamilies never got a look (backs lens-coverage).

    python lens_coverage.py --selftest
    python lens_coverage.py <transcript|notes|text> [--json]
The family registry is read live: every skill folder whose tool imports pov_core is a lens. Each lens is put in one
of 14 subfamilies (focus, vantage, persona, time, scale, distort, obliterate, mutate, subconscious, sense, plural,
epistemic, value, around): by its SKILL.md tag ('An EPISTEMIC lens') when present, else by the subfamily whose cue
words its description and intro hit most. The subject is scanned for lens names (kebab or module form). The view is
uses per lens, uses per subfamily, the subfamilies never tried, and one untried lens to try from each.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, load_subject, report, run_cli, view  # noqa: E402

NAME = "lens-coverage"
CUES = {
    "focus": r"focus|spotlight|zoom in|narrow|densest|magnif|single|one item",
    "vantage": r"vantage|from the \w+ side|eye\b|angle|outside|inside|birds|worm",
    "persona": r"persona|role|expert|customer|critic|child|lawyer|novice|as if",
    "time": r"past|future|history|recent|last \w+|forecast|decay|rewind|time|later",
    "scale": r"scale|zoom out|magnitude|per capita|ratio|aggregate|whole|share of",
    "distort": r"distort|warp|exaggerat|tilt|stretch|mirror|compress|caricature",
    "obliterate": r"delete|remov|erase|strip|burn|forget|without|blank",
    "mutate": r"mutat|swap|flip|revers|invert|shuffl|rewrit|perturb",
    "subconscious": r"unwritten|hidden|implicit|assum|habit|intrusive|wander|recur|tacit|presuppos",
    "sense": r"hear|sound|wav\b|ascii|colou?r|smell|texture|sketch|chart|sonif",
    "plural": r"several|sources|accounts|crowd|council|vote|many|consensus",
    "epistemic": r"claim|evidence|certaint|refut|falsif|base rate|bias|proof|confiden",
    "value": r"cost|benefit|fair|who pays|worst-off|accept|moral|ethic|veil",
    "around": r"blocker|beyond|edge|periphery|missing|unseen|dark|frame|around",
}
_REG = None


def registry(root: Path = SK) -> dict:
    """{lens name: subfamily} for every skill whose tool imports pov_core (cached)."""
    global _REG
    if _REG is not None:
        return _REG
    reg = {}
    for d in sorted(root.iterdir()):
        py = d / (d.name.replace("-", "_") + ".py")
        if d.name == "pov-core" or not py.is_file():
            continue
        try:
            if "pov_core" not in py.read_text(encoding="utf-8", errors="replace")[:3000]:
                continue
            md = (d / "SKILL.md").read_text(encoding="utf-8", errors="replace") if (d / "SKILL.md").is_file() else ""
        except OSError:
            continue
        head = md[:1500]
        tag = re.search(r"\b(?:An?|the)\s+([A-Z]{4,})\b(?:\s+\w+)?\s+lens", head)
        fam = tag.group(1).lower() if tag and tag.group(1).lower() in CUES else None
        if fam is None:
            scores = {f: len(re.findall(p, head, re.I)) for f, p in CUES.items()}
            fam = max(scores, key=lambda f: scores[f]) if max(scores.values()) else "unclassified"
        reg[d.name] = fam
    _REG = reg
    return reg


def apply(subject, kind=None, **opts) -> dict:
    k, text = load_subject(subject, kind or (None if isinstance(subject, (list, tuple)) else "text"))
    if k == "plan":
        text = "\n".join(text)
    elif k != "text":
        raise ValueError(f"{NAME} reads a transcript or note as text, not {k}")
    if not str(text).strip():
        raise ValueError(f"{NAME} needs non-empty text")
    reg = opts.get("registry") if isinstance(opts.get("registry"), dict) else registry()
    uses = {}
    for name in reg:
        pat = r"(?<![\w-])(?:" + re.escape(name) + "|" + re.escape(name.replace("-", "_")) + r")(?![\w-])"
        n = len(re.findall(pat, text, re.I))
        if n:
            uses[name] = n
    fams = sorted(set(reg.values()) | set(CUES))
    per = {f: sum(n for l, n in uses.items() if reg[l] == f) for f in fams}
    never = [f for f in fams if not per[f] and any(v == f for v in reg.values())]
    f = [{"what": f"used {l} x{n} ({reg[l]})", "lens": l, "uses": n, "family": reg[l]}
         for l, n in sorted(uses.items(), key=lambda kv: -kv[1])]
    for fam in never:
        pick = sorted(l for l, v in reg.items() if v == fam)[0]
        f.append({"what": f"never tried: {fam} ({sum(v == fam for v in reg.values())} lenses) - try {pick}",
                  "family": fam, "suggest": pick})
    tried = [x for x in fams if per[x]]
    return view(NAME, k, f, f"{len(uses)} of {len(reg)} lenses used, {len(tried)} subfamilies tried {tried}; "
                f"{len(never)} never tried", used=uses, per_family=per, never=never, family_size=len(reg))


def _selftest() -> bool:
    ok = {}
    reg = registry()
    ok["live registry finds the family (>= 100 lenses) and classifies presupposition-scan as epistemic"] = (
        len(reg) >= 100 and reg.get("presupposition-scan") == "epistemic")
    ok["this lens is itself a registered member"] = NAME in reg
    p = apply(PROBES["text"], kind="text")
    ok["probe text names no lens: nothing used, every populated subfamily untried"] = (
        p["stats"]["used"] == {} and len(p["stats"]["never"]) == len({v for v in reg.values()}))
    fake = {"spotlight": "focus", "rewind": "time", "past-self": "time", "sonify": "sense", "veil-of-ignorance": "value"}
    q = apply("First rewind, then past_self, then rewind again; also spotlight.", registry=fake)
    ok["planted: rewind x2, past_self in module form, spotlight; time used 3"] = (
        q["stats"]["used"] == {"rewind": 2, "past-self": 1, "spotlight": 1} and q["stats"]["per_family"]["time"] == 3)
    ok["planted: sense and value never tried, each with a suggestion"] = (
        set(q["stats"]["never"]) == {"sense", "value"} and any(d.get("suggest") == "sonify" for d in q["findings"]))
    ok["a name inside a longer word does not count (rewinding, pre-rewind)"] = apply(
        "rewinding and pre-rewind", registry=fake)["stats"]["used"] == {}
    try:
        apply(PROBES["series"])
        ok["planted bad input (series) is refused"] = False
    except ValueError:
        ok["planted bad input (series) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
