"""vanishing-point - find the single dependency every line of a plan converges on (backs vanishing-point).

    python vanishing_point.py --selftest
    python vanishing_point.py <plan|items.json> [--json]
Items: [{"name": .., "deps": [..]}] (deps / after / needs / depends_on; a list or a comma string).
Plan: a heuristic graph - step j depends on every earlier step sharing a content-word stem (first 5 letters) with it,
else on step j-1. Lines = source-to-end paths. The vanishing point is the LATEST step that is an ancestor of every
end step (the one everything converges on before it fans out); bottlenecks are steps every source-to-end path crosses.
"""
from __future__ import annotations

import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, STOP, label_of, load_subject, report, run_cli, view, words  # noqa: E402

NAME = "vanishing-point"
DEP_KEYS = ("deps", "after", "needs", "depends_on")


def _graph(k, v):
    if k == "plan":
        stems = [{w[:5] for w in words(s) if w not in STOP and len(w) >= 3} for s in v]
        names = [f"{i + 1}. {s[:50]}" for i, s in enumerate(v)]
        par = {names[0]: set()}
        for j in range(1, len(v)):
            par[names[j]] = {names[i] for i in range(j) if stems[i] & stems[j]} or {names[j - 1]}
        return par
    par = {}
    for i, it in enumerate(v):
        dk = next((d for d in DEP_KEYS if d in it), None)
        raw = it.get(dk, []) if dk else []
        par[label_of(it, i)] = set(raw if isinstance(raw, list) else [x.strip() for x in str(raw).split(",") if x.strip()])
    missing = {d for ps in par.values() for d in ps if d not in par}
    if missing:
        raise ValueError(f"vanishing-point: unknown dependency {sorted(missing)[:3]}")
    if not any(par.values()):
        raise ValueError("vanishing-point items carry no deps / after / needs field")
    return par


def _ancestors(par, n, memo, stack=()):
    if n in memo:
        return memo[n]
    if n in stack:
        raise ValueError(f"vanishing-point: dependency cycle through {n!r}")
    out = set()
    for p in par[n]:
        out |= {p} | _ancestors(par, p, memo, stack + (n,))
    memo[n] = out
    return out


def _reaches(par, kids, src, sinks, skip):
    seen, todo = set(), [s for s in src if s != skip]
    while todo:
        n = todo.pop()
        if n in sinks:
            return True
        if n not in seen:
            seen.add(n)
            todo += [c for c in kids[n] if c != skip]
    return False


def apply(subject, kind=None, **opts) -> dict:
    k, v = load_subject(subject, kind)
    if k not in ("plan", "items"):
        raise ValueError(f"vanishing-point reads a plan or items with deps, not {k}")
    if len(v) < 2:
        raise ValueError("vanishing-point needs 2+ steps")
    par = _graph(k, v)
    memo = {}
    anc = {n: _ancestors(par, n, memo) for n in par}
    kids = {n: {c for c in par if n in par[c]} for n in par}
    sinks = [n for n in par if not kids[n]]
    srcs = [n for n in par if not par[n]]
    common = set.intersection(*[anc[s] | {s} for s in sinks]) - (set(sinks) if len(par) > 1 else set())
    vp = max(common, key=lambda n: (len(anc[n]), n)) if common else None
    necks = [n for n in par if n not in sinks and n not in srcs and not _reaches(par, kids, srcs, set(sinks), n)]
    if len(srcs) == 1 and srcs[0] not in sinks:
        necks = [srcs[0]] + necks
    f = [{"what": f"VANISHING POINT: {vp} - all {len(sinks)} end step(s) converge on it ({len(anc[vp])} step(s) feed it)"
          if vp else f"no single point: the {len(sinks)} end steps share no common dependency", "node": vp}]
    f += [{"what": f"bottleneck: {n} - every source-to-end path crosses it", "node": n} for n in necks if n != vp]
    f += [{"what": f"end step: {s} rests on {len(anc[s])} step(s)", "node": s} for s in sinks]
    summ = (f"converges on '{vp}'" if vp else "no convergence point") + f"; {len(srcs)} source(s), {len(sinks)} end(s), {len(necks)} bottleneck(s)"
    return view(NAME, k, f, summ, vanishing_point=vp, bottlenecks=necks, sinks=sinks, sources=srcs)


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["plan"])
    ok["probe plan (no shared words, a chain): converges on step 5, every inner step is a bottleneck"] = (
        p["stats"]["vanishing_point"].startswith("5.") and len(p["stats"]["bottlenecks"]) == 5)
    dia = [{"name": "a", "deps": []}, {"name": "b", "deps": ["a"]}, {"name": "c", "deps": ["a"]}, {"name": "d", "deps": "b, c"},
           {"name": "e", "deps": ["d"]}, {"name": "f", "deps": ["d"]}]
    d = apply(dia)
    ok["planted diamond-then-fan: vanishing point d, bottlenecks a and d, not b or c"] = (
        d["stats"]["vanishing_point"] == "d" and set(d["stats"]["bottlenecks"]) == {"a", "d"})
    two = [{"name": "x", "deps": []}, {"name": "y", "deps": []}, {"name": "x2", "deps": ["x"]}, {"name": "y2", "deps": ["y"]}]
    ok["planted two separate lines: no vanishing point"] = apply(two)["stats"]["vanishing_point"] is None
    plan = ["fetch the prices", "clean the prices", "fit the model on prices", "write the report", "email the report"]
    pl = apply(plan)
    ok["planted plan with shared words: 'prices' steps fan in, convergence found"] = pl["stats"]["vanishing_point"] is not None
    cyc = [{"name": "a", "deps": ["b"]}, {"name": "b", "deps": ["a"]}]
    for bad, label in ((cyc, "a dependency cycle"), (PROBES["items"], "probe items without deps")):
        try:
            apply(bad)
            ok[f"planted bad input ({label}) is refused"] = False
        except ValueError:
            ok[f"planted bad input ({label}) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
