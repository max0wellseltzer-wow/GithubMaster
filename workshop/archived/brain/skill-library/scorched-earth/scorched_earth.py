"""scorched_earth - assume everything is gone and rank what to rebuild first by how much it unblocks (backs the
scorched-earth skill). OBLITERATE lens of the point-of-view family.

Dependencies: items ({"name", "needs": [...]}), python code (a function needs the functions it calls) or a plain plan
(shared word stems with an earlier step, heuristic). Rebuild order is a topological sort that, among ready nodes,
picks the one with the most transitive dependents. Cycles cannot be rebuilt in order and are reported.

    python scorched_earth.py --selftest
    python scorched_earth.py <items.json|module.py|plan.txt> [--json]
"""
from __future__ import annotations

import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]; sys.dont_write_bytecode = True; sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, STOP, code_functions, load_subject, report, run_cli, view, words  # noqa: E402

NAME = "scorched-earth"
KINDS = {"items", "code", "plan"}


def deps(kd, value) -> tuple:
    if kd == "code":
        fns = code_functions(value)
        names = [f["name"] for f in fns]
        return names, {f["name"]: [c for c in f["calls"] if c in names and c != f["name"]] for f in fns}
    if kd == "plan":
        st = [{w[:5] for w in words(s) if w not in STOP and len(w) >= 4} for s in value]
        return list(value), {s: [p for j, p in enumerate(value[:i]) if st[j] & st[i]] for i, s in enumerate(value)}
    names = [str(r.get("name") or f"row{i}") for i, r in enumerate(value)]
    out = {}
    for n, r in zip(names, value):
        raw = r.get("needs") or []
        out[n] = [x.strip() for x in (raw.split(",") if isinstance(raw, str) else raw) if str(x).strip()]
    return names, out


def apply(subject, kind=None, **opts) -> dict:
    kd, value = load_subject(subject, kind)
    if kd not in KINDS or not value:
        raise ValueError(f"scorched-earth reads items with needs, python code or a plan, not {kd}")
    names, need = deps(kd, value)
    if not names:
        raise ValueError("nothing to rebuild (no items or functions)")
    missing = sorted({d for n in names for d in need[n] if d not in names})
    need = {n: [d for d in need[n] if d in names] for n in names}
    users = {n: {m for m in names if n in need[m]} for n in names}

    def downstream(n):
        seen, stack = set(), [n]
        while stack:
            for u in users[stack.pop()]:
                if u not in seen:
                    seen.add(u)
                    stack.append(u)
        return seen - {n}
    unblocks = {n: len(downstream(n)) for n in names}
    left, order = {n: set(need[n]) for n in names}, []
    while True:
        ready = [n for n in names if n in left and not left[n]]
        if not ready:
            break
        pick = max(ready, key=lambda n: (unblocks[n], -names.index(n)))
        order.append(pick)
        del left[pick]
        for v in left.values():
            v.discard(pick)
    cycle = [n for n in names if n in left]
    f = [{"what": f"#{i + 1} rebuild {n} - unblocks {unblocks[n]}" + (f" ({', '.join(sorted(downstream(n))[:5])})"
          if unblocks[n] else " (leaf: nothing waits on it)"), "node": n, "unblocks": unblocks[n]}
         for i, n in enumerate(order)]
    if cycle:
        f.append({"what": f"cycle: {', '.join(cycle)} need each other - no rebuild order exists, cut one edge first",
                  "cycle": cycle})
    for m in missing:
        f.append({"what": f"external need {m}: not in the inventory, must exist before anything that needs it"})
    top = order[0] if order else None
    return view(NAME, kd, f, f"after a wipe rebuild {top} first (unblocks {unblocks.get(top, 0)} of {len(names) - 1}); "
                f"{len(cycle)} in a cycle", order=order, cycle=cycle, external=missing, unblocks=unblocks)


def _selftest() -> bool:
    ok = {}
    c = apply(PROBES["code"])
    ok["probe code: load and score rebuild before main"] = c["stats"]["order"] == ["load", "score", "main"]
    ok["probe code: load unblocks main only"] = c["stats"]["unblocks"]["load"] == 1 and c["stats"]["unblocks"]["main"] == 0
    hub = [{"name": "app", "needs": "api,ui"}, {"name": "api", "needs": "db"}, {"name": "ui", "needs": "db"},
           {"name": "db"}, {"name": "docs"}]
    h = apply(hub)
    ok["planted hub: db first (unblocks 3), docs last-ish"] = h["stats"]["order"][0] == "db" and h["stats"]["unblocks"]["db"] == 3
    cyc = apply([{"name": "a", "needs": "b"}, {"name": "b", "needs": "a"}, {"name": "c"}])
    ok["planted circular dependency is reported"] = cyc["stats"]["cycle"] == ["a", "b"] and cyc["stats"]["order"] == ["c"]
    ok["external needs are named"] = apply([{"name": "x", "needs": "vendor-feed"}])["stats"]["external"] == ["vendor-feed"]
    ok["probe plan runs with every step placed"] = len(apply(PROBES["plan"])["stats"]["order"]) == 6
    try:
        apply(PROBES["text"], kind="text")
        ok["planted bad input (text) is refused"] = False
    except ValueError:
        ok["planted bad input (text) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
