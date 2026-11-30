"""kruskal-count: where do deterministic "next" pointers lead? Attractors, basins and coalescence.

The Kruskal count card trick works because walks that each follow a fixed "jump to the next" rule from different
starts soon land on the same card and then move together. Any map where every item names ONE next item
(supersedes -> successor, renamed_from -> new name, a skill's first "Pairs with", a redirect, a fallback chain)
is a functional graph with the same property. This tool finds:
  attractors   cycles every walk ends in (a supersede LOOP is a bug: A -> B -> A)
  sinks        items that point nowhere (terminal) and DANGLING targets (pointed to but not defined)
  basins       how many starts end in each attractor or sink, and the mean / max steps to get there
  coalescence  P(two random starts end in the same place) = sum (basin/n)^2, and the median steps until two walks meet

Input: a file of lines "A -> B" (or "A,B" CSV, or a JSON object {"A": "B"}), or --skills ROOT to use each
SKILL.md's first name after "Pairs with".

python kruskal_count.py MAP.txt [--json]
python kruskal_count.py --skills SKILLS_ROOT
python kruskal_count.py --selftest
"""
import argparse, json, random, re, statistics, sys, tempfile
from pathlib import Path


def read_map(p):
    t = Path(p).read_text(encoding="utf-8", errors="replace")
    if t.lstrip().startswith("{"):
        return {str(k): (str(v) if v not in (None, "") else None) for k, v in json.loads(t).items()}
    m = {}
    for ln in t.splitlines():
        ln = ln.strip()
        if not ln or ln.startswith("#"):
            continue
        parts = re.split(r"\s*->\s*|\s*,\s*", ln, maxsplit=1)
        m[parts[0]] = parts[1] if len(parts) > 1 and parts[1] else None
    return m


def skills_map(root):
    m = {}
    for p in sorted(Path(root).glob("*/SKILL.md")):
        t = p.read_text(encoding="utf-8", errors="replace")
        g = re.search(r"Pairs with\s+([a-z0-9][a-z0-9-]*)", t)
        m[p.parent.name] = g.group(1) if g else None
    return m


def analyse(m, seed=7, pairs=2000):
    nodes = set(m) | {v for v in m.values() if v}
    nxt = {n: m.get(n) for n in nodes}
    dangling = sorted(v for v in nodes if v not in m)
    end, steps = {}, {}
    for s in sorted(nodes):
        path, pos, x = [], {}, s
        while x is not None and x not in end and x not in pos:
            pos[x] = len(path)
            path.append(x)
            x = nxt[x] if x in m else None
        if x is None:                              # ran into a sink or dangling target
            tail_end = ("SINK", path[-1]) if path[-1] in m else ("DANGLING", path[-1])
            for i, y in enumerate(path):
                end[y], steps[y] = tail_end, len(path) - 1 - i
        elif x in pos:                             # found a new cycle
            cyc = path[pos[x]:]
            key = ("CYCLE", " -> ".join(cyc[cyc.index(min(cyc)):] + cyc[:cyc.index(min(cyc))]))
            for y in cyc:
                end[y], steps[y] = key, 0
            for i, y in enumerate(path[:pos[x]]):
                end[y], steps[y] = key, pos[x] - i
        else:                                      # joined a known walk
            for i, y in enumerate(path):
                end[y], steps[y] = end[x], steps[x] + len(path) - i
    basins = {}
    for n, e in end.items():
        basins.setdefault(e, []).append(n)
    N = len(nodes)
    coal = sum((len(v) / N) ** 2 for v in basins.values()) if N else 0.0
    rng = random.Random(seed)
    order = sorted(nodes)
    meets = []
    for _ in range(min(pairs, N * N)):
        a, b = rng.choice(order), rng.choice(order)
        if end[a] != end[b] or a == b:
            continue
        seen = {}
        x, k = a, 0
        while x is not None and x not in seen:
            seen[x] = k
            x, k = (nxt[x] if x in m else None), k + 1
        y, j = b, 0
        while y is not None and y not in seen and j <= N:
            y, j = (nxt[y] if y in m else None), j + 1
        if y is not None and y in seen:
            meets.append(max(seen[y], j))
    rows = sorted(({"end": f"{e[0]} {e[1]}", "kind": e[0], "basin": len(v),
                    "mean_steps": round(statistics.mean(steps[n] for n in v), 2), "max_steps": max(steps[n] for n in v),
                    "farthest": max(v, key=lambda n: steps[n])} for e, v in basins.items()), key=lambda r: -r["basin"])
    return {"nodes": N, "ends": rows, "dangling": dangling, "coalescence": round(coal, 4),
            "median_meet_steps": statistics.median(meets) if meets else None,
            "cycles": [r["end"] for r in rows if r["kind"] == "CYCLE"]}


def _selftest():
    ok = True

    def ck(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    m = {"D1": "D5", "D2": "D5", "D5": "D9", "D9": None, "D3": "D4", "D4": "D3", "D6": "D3", "D7": "D99"}
    r = analyse(m)
    ends = {x["end"]: x for x in r["ends"]}
    ck("D1, D2, D5, D9 drain into SINK D9", ends["SINK D9"]["basin"] == 4 and ends["SINK D9"]["max_steps"] == 2)
    ck("supersede loop D3 <-> D4 found as a CYCLE with D6 in its basin", r["cycles"] == ["CYCLE D3 -> D4"] and ends["CYCLE D3 -> D4"]["basin"] == 3)
    ck("pointer to undefined D99 is DANGLING", r["dangling"] == ["D99"] and "DANGLING D99" in ends)
    ck("coalescence over 9 items = (4/9)^2 + (3/9)^2 + (2/9)^2", abs(r["coalescence"] - ((4 / 9) ** 2 + (3 / 9) ** 2 + (2 / 9) ** 2)) < 1e-4)
    chain = {f"n{i}": f"n{i + 1}" for i in range(50)}
    chain["n50"] = None
    rc = analyse(chain)
    ck("one long chain: everything coalesces (P = 1)", rc["coalescence"] == 1.0 and rc["ends"][0]["max_steps"] == 50)
    ck("walks in one chain meet", rc["median_meet_steps"] is not None)
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "m.txt"
        p.write_text("# map\nA -> B\r\nB,C\nC\n", encoding="utf-8")
        ck("arrow, comma and bare lines parse", read_map(p) == {"A": "B", "B": "C", "C": None})
        for n, pw in (("x", "Pairs with y and z."), ("y", "Pairs with x."), ("z", "no pairing")):
            (Path(d) / n).mkdir()
            (Path(d) / n / "SKILL.md").write_text(f"---\nname: {n}\n---\n{pw}\n", encoding="utf-8")
        ck("skills mode reads first Pairs-with name", skills_map(d) == {"x": "y", "y": "x", "z": None})
    return ok


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("map", nargs="?")
    ap.add_argument("--skills")
    ap.add_argument("--top", type=int, default=15)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return 0 if _selftest() else 1
    if not (a.map or a.skills):
        ap.error("give MAP or --skills ROOT")
    r = analyse(skills_map(a.skills) if a.skills else read_map(a.map))
    if a.json:
        print(json.dumps(r, indent=1))
        return 0
    print(f"{r['nodes']} items; {len(r['ends'])} ends; P(two random starts end together) = {r['coalescence']}; "
          f"median steps to meet {r['median_meet_steps']}")
    for x in r["ends"][:a.top]:
        print(f"  basin {x['basin']:>4}  {x['end']:<50} mean {x['mean_steps']} max {x['max_steps']} (from {x['farthest']})")
    if r["cycles"]:
        print(f"CYCLES: {r['cycles']}")
    if r["dangling"]:
        print(f"DANGLING targets: {r['dangling'][:20]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
