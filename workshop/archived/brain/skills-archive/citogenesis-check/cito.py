"""cito - walk a claim citation graph down to primary evidence and catch citogenesis (backs citogenesis-check).

Citogenesis: a claim cites a note, the note cites a post, the post cites the first claim - every link looks sourced
and nothing touches a run. Each claim cites other claims and/or evidence. Evidence counts as PRIMARY when it is a node
marked primary, or a cited file that exists under --base (a receipt, log, result file). URLs count only with
--urls-primary.

Input, either:
  JSONL   {"id": "c1", "cites": ["c2", "receipts/run1.json"], "primary": false}
  text    c1 <- c2, receipts/run1.json        (one line per claim; "r1 [primary]" marks a primary node)
Per claim:
  GROUNDED(h)      shortest path to primary evidence is h hops
  SINGLE-SOURCE    grounded, but every primary it reaches is the same one item
  UNGROUNDED       no path reaches primary evidence
  CIRCULAR         ungrounded and its support runs into a citation loop (citogenesis)
  DANGLING cites   cited ids/files that do not exist are listed per claim
Exit 1 when any claim is UNGROUNDED or CIRCULAR.

    python cito.py claims.jsonl --base REPO_ROOT
    python cito.py claims.txt --urls-primary
    python cito.py --selftest
"""
from __future__ import annotations

import json
import re
import sys
import tempfile
from collections import deque
from pathlib import Path


def load(path: Path) -> dict[str, dict]:
    nodes = {}
    for ln in path.read_text(encoding="utf-8-sig").splitlines():
        s = ln.strip()
        if not s or s.startswith("#"):
            continue
        if s.startswith("{"):
            r = json.loads(s)
            nodes[str(r["id"])] = {"cites": [str(c) for c in r.get("cites", [])], "primary": bool(r.get("primary"))}
            continue
        prim = "[primary]" in s
        s = s.replace("[primary]", "").strip()
        nid, _, rest = s.partition("<-")
        nodes[nid.strip()] = {"cites": [c.strip() for c in rest.split(",") if c.strip()], "primary": prim}
    return nodes


def _sccs(graph: dict[str, list[str]]) -> list[list[str]]:
    """Tarjan, iterative."""
    index, low, on, stack, out, counter = {}, {}, set(), [], [], [0]
    for root in graph:
        if root in index:
            continue
        work = [(root, iter(graph[root]))]
        index[root] = low[root] = counter[0]
        counter[0] += 1
        stack.append(root)
        on.add(root)
        while work:
            v, it = work[-1]
            nxt = next(it, None)
            if nxt is not None:
                if nxt not in graph:
                    continue
                if nxt not in index:
                    index[nxt] = low[nxt] = counter[0]
                    counter[0] += 1
                    stack.append(nxt)
                    on.add(nxt)
                    work.append((nxt, iter(graph[nxt])))
                elif nxt in on:
                    low[v] = min(low[v], index[nxt])
                continue
            work.pop()
            if work:
                low[work[-1][0]] = min(low[work[-1][0]], low[v])
            if low[v] == index[v]:
                comp = []
                while True:
                    w = stack.pop()
                    on.discard(w)
                    comp.append(w)
                    if w == v:
                        break
                out.append(comp)
    return out


def analyse(nodes: dict[str, dict], base: Path | None = None, urls_primary: bool = False) -> dict[str, dict]:
    def is_primary_leaf(c: str) -> bool | None:
        if re.match(r"https?://", c):
            return urls_primary
        if base is not None and (base / c).is_file():
            return True
        return None

    graph = {n: [c for c in d["cites"] if c in nodes] for n, d in nodes.items()}
    leaves = {n: [c for c in d["cites"] if c not in nodes and is_primary_leaf(c)] for n, d in nodes.items()}
    dangling = {n: [c for c in d["cites"] if c not in nodes and is_primary_leaf(c) is None] for n, d in nodes.items()}
    looped = set()
    for comp in _sccs(graph):
        if len(comp) > 1 or comp[0] in graph[comp[0]]:
            looped.update(comp)
    res = {}
    for n in nodes:
        seen, q, best, prims = {n}, deque([(n, 0)]), None, set()
        hits_loop = n in looped
        while q:
            v, d = q.popleft()
            if nodes[v]["primary"] and v != n or (v == n and nodes[n]["primary"]):
                prims.add(v)
                best = d if best is None else min(best, d)
            for leaf in leaves[v]:
                prims.add(leaf)
                best = d + 1 if best is None else min(best, d + 1)
            for w in graph[v]:
                hits_loop |= w in looped
                if w not in seen:
                    seen.add(w)
                    q.append((w, d + 1))
        if best is None:
            status = "CIRCULAR" if hits_loop else "UNGROUNDED"
        elif len(prims) == 1:
            status = "SINGLE-SOURCE"
        else:
            status = "GROUNDED"
        res[n] = {"status": status, "hops": best, "primaries": sorted(prims), "dangling": dangling[n]}
    return res


def _selftest() -> bool:
    ok = True

    def t(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        (base / "run1.json").write_text("{}", encoding="utf-8")
        (base / "run2.json").write_text("{}", encoding="utf-8")
        txt = base / "claims.txt"
        txt.write_text("\n".join([
            "headline <- note, post",        # grounded through note (2 hops) and post loop
            "note <- run1.json",             # 1 hop, single source
            "post <- memo",                  # memo <- post: a loop with no exit
            "memo <- post",
            "summary <- headline, run2.json",  # two primaries
            "rumour <- gone.json, https://x.example/a",
            "paper [primary]",
            "lit <- paper",
            "self <- self",
        ]) + "\n", encoding="utf-8")
        r = analyse(load(txt), base)
        t("note grounded at 1 hop on one receipt -> SINGLE-SOURCE",
          r["note"]["status"] == "SINGLE-SOURCE" and r["note"]["hops"] == 1)
        t("headline reaches run1 at 2 hops despite a loop branch", r["headline"]["hops"] == 2
          and r["headline"]["status"] == "SINGLE-SOURCE")
        t("post and memo cite only each other -> CIRCULAR", r["post"]["status"] == r["memo"]["status"] == "CIRCULAR")
        t("summary reaches two primaries -> GROUNDED at 1 hop", r["summary"]["status"] == "GROUNDED"
          and r["summary"]["hops"] == 1 and r["summary"]["primaries"] == ["run1.json", "run2.json"])
        t("missing file and URL -> UNGROUNDED with a dangling cite", r["rumour"]["status"] == "UNGROUNDED"
          and r["rumour"]["dangling"] == ["gone.json"])
        t("URL counts with --urls-primary", analyse(load(txt), base, True)["rumour"]["status"] == "SINGLE-SOURCE")
        t("cites a primary node -> 1 hop", r["lit"]["hops"] == 1 and r["lit"]["primaries"] == ["paper"])
        t("primary node is its own ground at 0 hops", r["paper"]["hops"] == 0)
        t("self-citation is CIRCULAR", r["self"]["status"] == "CIRCULAR")
        j = base / "c.jsonl"
        j.write_text('{"id": "a", "cites": ["b"]}\n{"id": "b", "cites": ["run1.json"]}\n', encoding="utf-8")
        t("JSONL input", analyse(load(j), base)["a"]["hops"] == 2)
        dia = {"x": {"cites": ["c", "a"], "primary": False}, "c": {"cites": ["y"], "primary": False},
               "a": {"cites": ["b"], "primary": False}, "b": {"cites": ["y"], "primary": False},
               "y": {"cites": ["run1.json"], "primary": False}}
        t("shortest route wins over a longer one found first", analyse(dia, base)["x"]["hops"] == 3)
        chain = {f"n{i}": {"cites": [f"n{i + 1}"], "primary": False} for i in range(3000)}
        chain["n3000"] = {"cites": [], "primary": True}
        t("3000-long chain without recursion limits", analyse(chain)["n0"]["hops"] == 3000)
    print("SELFTEST", "PASS" if ok else "FAIL")
    return ok


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    base = Path(argv[argv.index("--base") + 1]) if "--base" in argv else Path(argv[0]).parent
    r = analyse(load(Path(argv[0])), base, "--urls-primary" in argv)
    order = sorted(r, key=lambda n: (r[n]["status"] not in ("CIRCULAR", "UNGROUNDED"), r[n]["hops"] or 0, n))
    for n in order:
        x = r[n]
        hops = "-" if x["hops"] is None else x["hops"]
        extra = f" dangling: {', '.join(x['dangling'])}" if x["dangling"] else ""
        print(f"{n:<28} {x['status']:<14} hops {hops:<4} primaries {', '.join(x['primaries']) or '-'}{extra}")
    bad = sum(x["status"] in ("CIRCULAR", "UNGROUNDED") for x in r.values())
    print(f"{len(r) - bad}/{len(r)} claims reach primary evidence")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")
    sys.exit(main(sys.argv[1:]))
