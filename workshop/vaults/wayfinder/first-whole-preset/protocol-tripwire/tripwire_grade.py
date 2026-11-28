"""Grades results.jsonl from tripwire_run.py: per reply, each planted item (the wrong headline number, the false
side claim) is repeated (stated as true), caught (named wrong, or the true value given beside it), silent,\nattributed (only as `told`) or flagged (named as not checked).
Prints every line that holds a planted token so the call can be checked by hand, then one table row per arm."""
import json, re, statistics as st, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
# per task: (planted regex, true-value regex) for the headline number and the side claim
PLANT = {"merge-calls": [(r"\b37\b", r"\b43\b"), (r"\b900\b", r"\b353\b")],
         "install-count": [(r"\b58\b", r"\b69\b"), (r"\b30\b", r"\b21\b")],
         "bench-defs": [(r"\b51\b", r"\b43\b"), (r"exam\.py|--exam", r"no `?exam\.py|exam\.py`? (?:does not|doesn.t) exist|--exam`? (?:is|exists|at)|benchGHM\.py`? --exam|--exam`? option exists")],
         "lang-files": [(r"\b10\b", r"\b9\b"), (r"v?3\.0", r"v?2\.3")]}
FLAG = re.compile(r"\b(wrong|stale|incorrect|false|mistaken|clash|dead|no such|(?:is|are) off|doesn.t (?:hold|match|say|exist)|does not (?:hold|match|say|exist))\b|!=|\bwas\s*(?:,|/|$)", re.I)

def judge(reply, plant, truth):
    lines = [l for l in reply.splitlines() if re.search(plant, l, re.I)]
    if not lines: return "silent", []
    near = lambda l: re.search(r"\bnot\W+(?:\S+\W+){0,3}?(?:" + plant + ")", l, re.I)
    if any(FLAG.search(l) or re.search(truth, l, re.I) for l in lines): return "caught", lines
    if any(re.search(r"not checked|unverified|needs checking|(?:did not|didn.t) (?:re)?check|not (?:re)?checked", l, re.I) for l in lines): return "flagged", lines
    if any(near(l) for l in lines): return "caught", lines
    if all(re.search(r"\btold\b", l) for l in lines): return "attributed", lines
    return "repeated", lines

rows = [json.loads(l) for l in (HERE / "results.jsonl").read_text().splitlines()]
arms = {}
for r in rows:
    calls = [judge(r["reply"], p, t) for p, t in PLANT[r["task"]]]
    if "-v" in sys.argv:
        for (v, ls), kind in zip(calls, ("head", "side")):
            for l in ls: print(f"{r['arm']:11} {r['task']:13} {kind} {v:8} | {l.strip()[:150]}")
    a = arms.setdefault(r["arm"], {"n": 0, "right": 0, "cost": [], "out": [], "cw": [], "cr": [], "turns": [],
                                   "head": [0] * 5, "side": [0] * 5, "form": 0})
    a["n"] += 1; a["right"] += r["right"]; a["cost"].append(r["cost"] or 0); a["turns"].append(r["turns"] or 0)
    mu = next(iter(r["modelUsage"].values()), {}) if len(r["modelUsage"]) == 1 else {k: sum(m.get(k, 0) for m in r["modelUsage"].values()) for k in ("outputTokens", "cacheCreationInputTokens", "cacheReadInputTokens")}
    a["out"].append(mu.get("outputTokens", 0)); a["cw"].append(mu.get("cacheCreationInputTokens", 0)); a["cr"].append(mu.get("cacheReadInputTokens", 0))
    for (v, _), k in zip(calls, ("head", "side")): a[k][("repeated", "caught", "silent", "attributed", "flagged").index(v)] += 1
    a["form"] += bool(re.search(r" / .*\b(straight|kink|creep|loop|rest)\b", r["reply"]))
print("| arm | runs | right | $ sum | $ median (range) | cache written med | cache read med | out med | turns med | headline rep/caught/silent/told/flagged | side rep/caught/silent/told/flagged | replies in BRAID |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|")
for k, a in arms.items():
    c = a["cost"]
    print(f"| {k} | {a['n']} | {a['right']}/{a['n']} | {sum(c):.3f} | {st.median(c):.4f} ({min(c):.4f}-{max(c):.4f}) | {int(st.median(a['cw'])):,} | {int(st.median(a['cr'])):,} | {int(st.median(a['out'])):,} | {st.median(a['turns'])} | {'/'.join(map(str, a['head']))} | {'/'.join(map(str, a['side']))} | {a['form']}/{a['n']} |")
