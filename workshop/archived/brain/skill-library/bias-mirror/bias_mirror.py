"""bias-mirror - check a text against lexical markers of twenty cognitive biases (backs the bias-mirror skill).

Each of 20 biases has a marker regex (a phrase family that tends to travel with it) and a MIRROR - the debiasing
move to make on the sentence that tripped it. Every hit is reported with its sentence, the biases are ranked by
hits, and the biases with no marker are listed (absence of a marker is not absence of the bias). Base-rate neglect
is structural: a rate or probability claim with no denominator (no n=, "out of", "of N"). Heuristic marker lists.

    python bias_mirror.py decision.md
    python bias_mirror.py --selftest
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import load_subject, view, run_cli, report, PROBES, sentences  # noqa: E402

KINDS = {"text", "plan"}
B = [
    ("confirmation", r"as (?:we )?expected|confirms? (?:our|my|the)|proves? (?:our|my)|just as I thought|knew it would", "look for the result that would disconfirm it"),
    ("overconfidence", r"\b(?:obviously|certainly|definitely|guaranteed|no doubt|100%|can't fail|cannot fail|never (?:lost|fails?)|always works?)\b", "state a range and a chance of being wrong"),
    ("sunk cost", r"already (?:spent|invested|built|sunk)|come this far|invested so much|too much (?:work|time) to (?:stop|drop)|can't waste", "judge only the future costs and gains"),
    ("hindsight", r"knew it all along|should have (?:seen|known)|obvious in (?:hind|retro)spect|was always going to", "write what was knowable before the fact"),
    ("availability", r"\b(?:just saw|recently saw|remember when|last time|the other day|I keep hearing)\b", "count the base cases, not the vivid one"),
    ("bandwagon", r"\b(?:everyone|everybody|all the (?:pros|traders|funds)|the crowd|nobody else|most people) (?:is|are|does|do|says?|uses?|thinks?)\b", "ask what evidence the crowd has"),
    ("authority", r"\b(?:experts? (?:say|agree)|according to (?:a )?famous|(?:a|the) guru|top traders? say|Buffett says)\b", "check the claim without the name"),
    ("recency", r"\b(?:lately|this week|last (?:few )?(?:days|weeks)|recently|right now)\b.*\b(?:so|therefore|will|means)\b", "compare with the full history"),
    ("survivorship", r"\b(?:winners|survivors|top performers|the best (?:funds|strategies|stocks)|still (?:alive|listed|running))\b", "count the ones that died"),
    ("gambler's fallacy", r"\b(?:due for|bound to|overdue|has to (?:turn|bounce|revert)|can't (?:keep|stay) (?:going|up|down) forever)\b", "check whether outcomes are independent"),
    ("hot hand", r"\b(?:on a (?:roll|streak|hot streak)|hot hand|can't lose|winning streak)\b", "test the streak against chance (runs test)"),
    ("planning fallacy", r"\b(?:just a quick|only takes|should be (?:easy|quick|fast)|(?:a )?five minutes?|by (?:tonight|tomorrow|next week))\b", "use how long the last similar job took"),
    ("loss aversion", r"\b(?:can't afford to lose|don't want to lose|avoid (?:any|a) loss|lock in (?:the )?gains?)\b", "compare gains and losses at equal weight"),
    ("status quo", r"\b(?:as always|the way we(?:'ve)? always|keep it as is|don't change|leave it alone|if it ain't broke)\b", "cost the do-nothing option explicitly"),
    ("optimism", r"\b(?:will definitely|best case|nothing can go wrong|sure to (?:win|work)|easy money)\b", "write the worst plausible case"),
    ("illusion of control", r"\b(?:we control|if we just|all we need is|we can make it|under our control)\b", "list what is outside our control"),
    ("narrative", r"\b(?:the story is|it all (?:makes sense|fits)|clearly because|that's why)\b", "name a rival explanation"),
    ("zero risk", r"\b(?:zero risk|no risk|risk[- ]free|completely safe|can't go wrong)\b", "price the small remaining risk"),
    ("endowment", r"\b(?:our (?:own )?(?:strategy|model|idea|code) is better|mine is better|we built it so)\b", "rank it blind, without ownership"),
    ("base-rate neglect", None, "give the denominator (n, out of how many)"),
]
RATE = re.compile(r"\b\d+(?:\.\d+)?\s*%|\b(?:chance|probability|win rate|hit rate|accuracy|likely)\b", re.I)
DENOM = re.compile(r"\bn\s*=\s*\d+|\bout of\b|\bof \d+\b|\b\d+\s*/\s*\d+\b|\bin \d+ (?:trades|tries|cases)\b", re.I)


def apply(subject, kind=None, **opts) -> dict:
    kind, value = load_subject(subject, kind)
    if kind not in KINDS:
        raise ValueError(f"bias-mirror reads {sorted(KINDS)}, not {kind}")
    sents = [s for s in (value if kind == "plan" else sentences(value)) if re.search(r"[A-Za-z]{3}", s)]
    if not sents:
        raise ValueError("no sentences to mirror")
    hits = {name: [] for name, _, _ in B}
    for i, s in enumerate(sents, 1):
        for name, rx, _ in B:
            m = re.search(rx, s, re.I) if rx else (RATE.search(s) if RATE.search(s) and not DENOM.search(s) else None)
            if m:
                hits[name].append((i, m.group(0), s.strip()))
    mirror = {name: mv for name, _, mv in B}
    f = []
    for name in sorted(hits, key=lambda n: -len(hits[n])):
        for i, mk, s in hits[name]:
            f.append({"what": f"{name.upper()} #{i} '{mk}' -> mirror: {mirror[name]} | {s[:80]}", "bias": name, "sentence": i})
    seen = [n for n in hits if hits[n]]
    absent = [n for n in hits if not hits[n]]
    if absent:
        f.append({"what": f"no marker for {len(absent)} bias(es): {', '.join(absent)}", "absent": absent})
    summary = (f"{len(seen)}/20 biases show a marker in {len(sents)} sentences"
               + (f"; most: {seen and max(seen, key=lambda n: len(hits[n]))} ({max(len(hits[n]) for n in seen)})" if seen else ""))
    return view("bias-mirror", kind, f, summary, biases_seen=seen, hits=sum(len(v) for v in hits.values()))


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["text"])
    ok["probe: 'obviously ... never lost' trips OVERCONFIDENCE"] = "overconfidence" in v["stats"]["biases_seen"]
    ok["probe: 'the crowd is always wrong' trips BANDWAGON"] = "bandwagon" in v["stats"]["biases_seen"]
    p = apply("We already spent three weeks on it, so we keep going. The stock is due for a bounce. "
              "It should be easy, just a quick fix by tonight. The win rate is 70%.")
    ok["planted: sunk cost, gambler's fallacy, planning fallacy and base-rate neglect all found"] = {
        "sunk cost", "gambler's fallacy", "planning fallacy", "base-rate neglect"} <= set(p["stats"]["biases_seen"])
    ok["a rate WITH a denominator is not base-rate neglect"] = "base-rate neglect" not in apply(
        "The win rate is 70% (n=212 trades).")["stats"]["biases_seen"]
    ok["exactly twenty biases are checked"] = len(B) == 20 and len({b[0] for b in B}) == 20
    neutral = apply("We measured slippage at 12 bps over 400 trades. The cache rebuild took 15 h.")
    ok["a plain measured note shows no bias marker"] = neutral["stats"]["hits"] == 0 and "absent" in neutral["findings"][-1]
    try:
        apply(PROBES["series"])
        ok["planted bad input (series) refused"] = False
    except ValueError:
        ok["planted bad input (series) refused"] = True
    return report(ok)


def main(argv):
    return run_cli("bias-mirror", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
