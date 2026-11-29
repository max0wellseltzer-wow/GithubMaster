"""x-ray - the hidden skeleton of an argument as a claim tree (backs x-ray).

    python x_ray.py --selftest
    python x_ray.py <file|text> [--json]
Clauses become nodes; support connectors become edges. 'A because/since B' and 'Because B, A': B supports A.
'A, so/therefore/thus/hence B': A supports B. A sentence opening with So/Therefore/Thus/Hence/As a result is
supported by the previous sentence's conclusion. A support clause joined by 'and' splits into separate supports.
Roots are conclusions that support nothing further; the tree prints each root with its supporters beneath it.
The view reports depth, the conclusions that stand on nothing, and how much of the text is load-bearing.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, load_subject, report, run_cli, sentences, view  # noqa: E402

NAME = "x-ray"
LEAD_SO = re.compile(r"^\s*(?:so|therefore|thus|hence|as a result|consequently),?\s+(.+)", re.I)
LEAD_BC = re.compile(r"^\s*(?:because|since|given that)\s+([^,]+),\s*(.+)", re.I)
IN_BC = re.compile(r"\s+(?:because|since|given that|as shown by)\s+", re.I)
IN_SO = re.compile(r",?\s+(?:so|therefore|thus|hence|which means)\s+", re.I)


def _c(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip(" ,.;!?")


def build(sents: list):
    nodes, edges, main = [], [], []          # edges: (support, claim)

    def node(text, si):
        nodes.append({"text": _c(text)[:110], "s": si})
        return len(nodes) - 1

    def supports(text, claim, si):
        for part in re.split(r"\s+and\s+", text):
            if _c(part):
                edges.append((node(part, si), claim))

    for i, s in enumerate(sents):
        m = LEAD_SO.match(s)
        if m and main:
            c = node(m.group(1), i)
            edges.append((main[-1], c))
            main.append(c)
            continue
        m = LEAD_BC.match(s)
        if m:
            c = node(m.group(2), i)
            supports(m.group(1), c, i)
            main.append(c)
            continue
        parts = IN_BC.split(s, maxsplit=1)
        if len(parts) == 2 and _c(parts[0]):
            c = node(parts[0], i)
            supports(parts[1], c, i)
            main.append(c)
            continue
        parts = IN_SO.split(s, maxsplit=1)
        if len(parts) == 2 and _c(parts[0]) and _c(parts[1]):
            a = node(parts[0], i)
            c = node(parts[1], i)
            edges.append((a, c))
            main.append(c)
            continue
        main.append(node(s, i))
    return nodes, edges


def apply(subject, kind=None, **opts) -> dict:
    k, text = load_subject(subject, kind or (None if isinstance(subject, (list, tuple)) else "text"))
    if k == "plan":
        text = ". ".join(text)
    elif k != "text":
        raise ValueError(f"{NAME} reads text, not {k}")
    sents = sentences(text)
    if not sents:
        raise ValueError(f"{NAME} needs non-empty text")
    nodes, edges = build(sents)
    kids = {i: [a for a, b in edges if b == i] for i in range(len(nodes))}
    parents = {a for a, _ in edges}
    roots = [i for i in range(len(nodes)) if i not in parents]
    f, depth = [], 0

    def walk(i, d, seen):
        nonlocal depth
        depth = max(depth, d)
        tag = "CLAIM" if d == 0 else "because"
        f.append({"what": f"{'  ' * d}{tag} [s{nodes[i]['s']}] {nodes[i]['text']}" + ("" if kids[i] or d else "  (stands on nothing)"),
                  "node": i, "depth": d, "supporters": len(kids[i])})
        for c in kids[i]:
            if c not in seen:
                walk(c, d + 1, seen | {c})

    for r in roots:
        walk(r, 0, {r})
    bare = [r for r in roots if not kids[r]]
    load = len(parents) / len(nodes)
    return view(NAME, "text", f, f"{len(nodes)} claims, {len(edges)} support links, depth {depth}; "
                f"{len(roots) - len(bare)} supported conclusions, {len(bare)} bare claims; {load:.0%} of claims hold something up",
                nodes=len(nodes), links=len(edges), depth=depth, bare=len(bare), supported_roots=len(roots) - len(bare))


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["text"], kind="text")
    top = p["findings"][0]
    ok["probe: the launch claim is a root held up by two supports (Sharpe 3.4, never lost)"] = (
        "launch the new screener" in top["what"] and top["supporters"] == 2)
    ok["probe: depth 1 and the other sentences are bare claims"] = p["stats"]["depth"] == 1 and p["stats"]["bare"] >= 5
    q = apply("The fill rate fell because spreads widened. So the edge shrank. Therefore we pause the lane.")
    ok["planted chain: pause <- edge shrank <- fill rate fell <- spreads widened gives depth 3"] = q["stats"]["depth"] == 3
    ok["planted chain: exactly one supported root and it is the pause"] = (
        q["stats"]["supported_roots"] == 1 and "pause the lane" in q["findings"][0]["what"])
    r = apply("Because the cache was cold, the run was slow. The data is fine, so we ship.")
    ok["leading 'Because X, Y' and inline 'X, so Y' both link"] = r["stats"]["links"] == 2 and r["stats"]["bare"] == 0
    ok["a claim with no connector stands on nothing"] = "(stands on nothing)" in apply("Prices rose.")["findings"][0]["what"]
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
