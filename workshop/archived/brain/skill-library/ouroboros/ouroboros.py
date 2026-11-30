"""ouroboros - find self-reference and circular dependency loops in a text, plan or code (backs the ouroboros skill).

Builds a directed "X depends on Y" graph, then finds its strongly connected components (Tarjan): every component of
2+ nodes, or a node with an edge to itself, is a loop - nothing in it can go first.
  code  : function -> functions it calls (recursion and mutual recursion)
  text  : relation phrases - "X requires / depends on / needs / waits for / uses / relies on Y" (X->Y) and
          "X before / enables / feeds / unlocks Y" (Y->X); nodes are the head content word on each side (heuristic)
  plan  : "after step N", "needs step N", "(step N)" references between steps, plus the text relations
Also: SELF-DEFINITIONS - "X is / means / is defined as ... X ..." where the defined word reappears in its definition.

    python ouroboros.py plan.md
    python ouroboros.py --selftest
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import load_subject, view, run_cli, report, PROBES, sentences, words, STOP, code_functions  # noqa: E402

KINDS = {"text", "plan", "code"}
FWD = r"requires?|depends? on|needs?|waits? for|uses|relies on|is blocked by|comes after|after"
REV = r"before|enables?|feeds?|unlocks?|produces?|precedes?"
REL = re.compile(rf"\b({FWD}|{REV})\b", re.I)
DEF = re.compile(r"^\s*(?:an?\s+|the\s+)?([A-Za-z][\w-]*)\s+(?:is|are|means|is defined as)\s+(.+)$", re.I | re.S)


def _head(ws, last):
    ws = [w.rstrip("s") if len(w) > 3 else w for w in ws if w not in STOP and len(w) > 2]
    return (ws[-1] if last else ws[0]) if ws else None


def text_edges(sent):
    """[(depends, on, sentence)] from the relation phrases of one sentence."""
    out = []
    for m in REL.finditer(sent):
        a, b = _head(words(sent[:m.start()]), True), _head(words(sent[m.end():]), False)
        if a and b:
            src, dst = (a, b) if re.fullmatch(FWD, m.group(1), re.I) else (b, a)
            out.append((src, dst, sent.strip()[:90]))
    return out


def scc(graph):
    idx, low, st, on, comps, c = {}, {}, [], set(), [], [0]

    def go(v):
        idx[v] = low[v] = c[0]
        c[0] += 1
        st.append(v)
        on.add(v)
        for w in graph.get(v, ()):
            if w not in idx:
                go(w)
                low[v] = min(low[v], low[w])
            elif w in on:
                low[v] = min(low[v], idx[w])
        if low[v] == idx[v]:
            comp = []
            while True:
                w = st.pop()
                on.discard(w)
                comp.append(w)
                if w == v:
                    break
            comps.append(sorted(comp))
    for v in list(graph):
        if v not in idx:
            go(v)
    return comps


def apply(subject, kind=None, **opts) -> dict:
    kind, value = load_subject(subject, kind)
    if kind not in KINDS:
        raise ValueError(f"ouroboros reads {sorted(KINDS)}, not {kind}")
    edges, selfdefs = [], []
    if kind == "code":
        fns = code_functions(value)
        names = {fn["name"] for fn in fns}
        edges = [(fn["name"], c, f"line {fn['lineno']}") for fn in fns for c in fn["calls"] if c in names]
    else:
        units = value if kind == "plan" else sentences(value)
        for i, u in enumerate(units, 1):
            if kind == "plan":
                edges += [(f"step{i}", f"step{n}", u[:90]) for n in re.findall(r"\b(?:after|needs?|requires?|from|\()\s*step\s*(\d+)", u, re.I)]
                edges += [(f"step{n}", f"step{i}", u[:90]) for n in re.findall(r"\bbefore\s+step\s*(\d+)", u, re.I)]
            else:
                edges += text_edges(u)
            m = DEF.match(u)
            if m and m.group(1).lower() not in STOP and re.search(rf"\b{re.escape(m.group(1))}\b", m.group(2), re.I):
                selfdefs.append(f"SELF-DEFINITION '{m.group(1)}' is defined using itself: {u.strip()[:100]}")
    if not edges and not selfdefs and kind != "code" and not re.search(r"[A-Za-z]{3}", " ".join(value) if kind == "plan" else value):
        raise ValueError("nothing to read")
    graph = {}
    for a, b, _ in edges:
        graph.setdefault(a, set()).add(b)
        graph.setdefault(b, set())
    loops = [c for c in scc(graph) if len(c) > 1 or c[0] in graph[c[0]]]
    f = []
    for c in loops:
        why = [e[2] for e in edges if e[0] in c and e[1] in c]
        f.append({"what": f"LOOP {' -> '.join(c + [c[0]])} ({len(why)} edge(s); e.g. {why[0]})", "loop": c})
    f += [{"what": s, "selfdef": True} for s in selfdefs]
    if not f:
        f.append({"what": f"no loop: {len(graph)} node(s), {len(edges)} dependency edge(s) form a DAG", "dag": True})
    summary = (f"{len(loops)} loop(s) and {len(selfdefs)} self-definition(s) in a {len(graph)}-node dependency graph"
               + (f"; largest loop {len(max(loops, key=len))} node(s)" if loops else ""))
    return view("ouroboros", kind, f, summary, loops=len(loops), selfdefs=len(selfdefs), nodes=len(graph), edges=len(edges))


def _selftest() -> bool:
    ok = {}
    pc = apply(PROBES["code"], kind="code")
    ok["probe code: main->load,score is a DAG with 2 edges"] = pc["stats"]["loops"] == 0 and pc["stats"]["edges"] == 2
    ok["probe text: no loop"] = apply(PROBES["text"])["stats"]["loops"] == 0
    mr = apply("def a(n):\n    return b(n - 1)\n\ndef b(n):\n    return a(n) if n else 0\n\ndef f(n):\n    return f(n - 1)\n", kind="code")
    ok["planted code: mutual recursion a<->b and self-recursion f are 2 loops"] = mr["stats"]["loops"] == 2
    tv = apply("The cache requires the download. The download depends on the token. The token needs the cache.")
    ok["planted text: cache -> download -> token -> cache is one 3-node loop"] = (
        tv["stats"]["loops"] == 1 and len(tv["findings"][0]["loop"]) == 3)
    ok["planted self-definition 'a trend is a trend that persists' is found"] = apply(
        "A trend is a trend that persists.")["stats"]["selfdefs"] == 1
    pl = apply(["build the cache (after step 3)", "run the screener", "download bars (needs step 1)"], kind="plan")
    ok["planted plan: step1 <-> step3 loop"] = pl["stats"]["loops"] == 1 and pl["findings"][0]["loop"] == ["step1", "step3"]
    try:
        apply(PROBES["series"])
        ok["planted bad input (series) refused"] = False
    except ValueError:
        ok["planted bad input (series) refused"] = True
    return report(ok)


def main(argv):
    return run_cli("ouroboros", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
