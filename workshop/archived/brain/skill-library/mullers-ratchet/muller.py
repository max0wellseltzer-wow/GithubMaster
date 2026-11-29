"""muller - Muller's ratchet: simulation, plus a defect-load / click / recombinant tool for copies of a file
(backs the mullers-ratchet skill).

Seed: mutation x sex. Muller 1964 ("The relation of recombination to mutational advance", Mutat. Res. 1):
in an ASEXUAL population, the least-loaded class (individuals carrying the fewest deleterious mutations) is
small, and drift can lose it. Without recombination (or back mutation) it can never be rebuilt, so the minimum
load ratchets up one "click" at a time. Haigh 1978 gives the size of the least-loaded class at
mutation-selection balance as n0 = N * exp(-U/s) (from memory - verify against Haigh 1978, Theor. Pop. Biol. 14;
Jain 2008, Genetics 179, "Loss of least-loaded class in asexual populations due to drift and epistasis").
Recombination rebuilds low-load genomes from parents loaded at DIFFERENT loci.

(a) simulate(N, U, s, L, generations, sex, seed) - Wright-Fisher, genomes are L-bit ints (bit = a deleterious
    mutation), fitness (1-s)^load, Poisson(U) new mutations per birth, free (uniform) recombination when sex.
(b) The same mechanism for N copies or forks of a text file:
    assess(base, copies, check, history=None, lineage=None, max_depth=3)
        -> per-copy defect load (check(text) -> int, or a command template with {file}: load = number of
           output lines starting with FAIL, else 1 on a non-zero exit), divergence from base (changed lines),
           a CLICK flag (the best load ever seen is no longer held by any copy) and a telomere flag
           (copies of copies past max_depth generations are degraded and should be re-derived from base).
    recombine(base, copies, check) -> hunk-by-hunk recombinant: base regions where copies differ become
           blocks; each block takes the version (base or some copy's) that gives the lowest whole-text load,
           ties going to the version from the lowest-load copy. Uses the diff-patch skill's diff/parse.

    python muller.py --selftest
    python muller.py assess BASE COPY [COPY ...] --check "python run_tests.py {file}"
    python muller.py recombine BASE COPY [COPY ...] --check "..." [-o OUT]
"""
from __future__ import annotations

import math
import os
import random
import subprocess
import sys
import tempfile
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "diff-patch"))
from diffpatch import diff, parse, split_lines  # noqa: E402  (sibling skill)


# ------------------------------------------------------------------ (a) the population-genetics simulation
def _poisson(rng, lam):
    k, p, t = 0, 1.0, math.exp(-lam)
    while True:
        p *= rng.random()
        if p <= t:
            return k
        k += 1


def _load(g):
    return bin(g).count("1")


def simulate(N=200, U=0.2, s=0.05, L=256, generations=300, sex=False, seed=0) -> dict:
    """Wright-Fisher with selection, deleterious mutation, and optional free recombination.
    Returns min_load per generation, the number of clicks (generations where the minimum load rose above its
    running minimum - for asexuals it can never come back down) and Haigh's predicted least-loaded class."""
    if N < 2 or L < 8 or generations < 1 or not (0 < s < 1) or U < 0:
        raise ValueError("need N >= 2, L >= 8, generations >= 1, 0 < s < 1, U >= 0")
    rng = random.Random(f"muller/sim/{seed}")
    pop = [0] * N
    min_load, mean_load, clicks, best = [], [], 0, 0
    for _ in range(generations):
        w = [(1.0 - s) ** _load(g) for g in pop]
        parents = rng.choices(pop, weights=w, k=N)
        if sex:
            mates = rng.choices(pop, weights=w, k=N)
            parents = [(a & m) | (b & ~m & ((1 << L) - 1))
                       for a, b, m in ((a, b, rng.getrandbits(L)) for a, b in zip(parents, mates))]
        nxt = []
        for g in parents:
            for _ in range(_poisson(rng, U)):
                g |= 1 << rng.randrange(L)
            nxt.append(g)
        pop = nxt
        loads = [_load(g) for g in pop]
        m = min(loads)
        if m > best:
            clicks += m - best
            best = m
        min_load.append(m)
        mean_load.append(sum(loads) / N)
    return {"sex": sex, "N": N, "U": U, "s": s, "min_load": min_load, "mean_load": mean_load,
            "clicks": clicks, "final_min_load": min_load[-1],
            "haigh_n0": N * math.exp(-U / s), "seed": seed}


# ------------------------------------------------------------------ (b) copies of a file
def _make_check(check):
    if callable(check):
        return check
    if not isinstance(check, str) or "{file}" not in check:
        raise ValueError("check must be a callable text -> int, or a command template containing {file}")

    def run(text):
        fd, path = tempfile.mkstemp(suffix=".txt")
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
                f.write(text)
            r = subprocess.run(check.format(file=path), shell=True, capture_output=True, text=True)
            fails = sum(1 for ln in r.stdout.splitlines() if ln.startswith("FAIL"))
            return fails if fails else (1 if r.returncode else 0)
        finally:
            os.unlink(path)
    return run


def _changed_lines(base, text):
    return sum(1 for h in parse(diff(base, text)) for op, _ in h.body if op != " ")


def _depth(name, lineage, base_name="base"):
    seen, d = set(), 0
    while name != base_name and name is not None:
        if name in seen:
            raise ValueError(f"lineage has a cycle at {name!r}")
        seen.add(name)
        name = lineage.get(name, base_name)
        d += 1
    return d


def assess(base, copies, check, history=None, lineage=None, max_depth=3) -> dict:
    """copies: {name: text}. history: earlier best (minimum) loads, oldest first. lineage: {name: parent name}
    ('base' or absent = copied straight from base)."""
    if not copies:
        raise ValueError("need at least one copy")
    fn = _make_check(check)
    lineage = lineage or {}
    rows = []
    for name, text in copies.items():
        load = fn(text)
        if not isinstance(load, int) or load < 0:
            raise ValueError(f"check must return a non-negative int, got {load!r} for {name}")
        depth = _depth(name, lineage)
        rows.append({"copy": name, "load": load, "divergence": _changed_lines(base, text), "depth": depth,
                     "telomere_exhausted": depth > max_depth})
    rows.sort(key=lambda r: (r["load"], r["divergence"], r["copy"]))
    best_now = rows[0]["load"]
    best_ever = min(list(history or []) + [best_now])
    click = best_now > best_ever
    return {"rows": rows, "best_copy": rows[0]["copy"], "best_load": best_now, "best_ever": best_ever,
            "click": click,
            "verdict": (f"RATCHET CLICK - the least-loaded class (load {best_ever}) is gone; best copy now "
                        f"carries {best_now}. Recombine or go back to a cleaner source." if click
                        else "no click - the least-loaded class survives"),
            "history": list(history or []) + [best_now]}


def _hunks(base, text):
    """Minimal (zero-context) hunks of text vs base as [(start, end, new_lines)] in base line coordinates."""
    out = []
    for h in parse(diff(base, text, n=0)):
        s = h.base_index()
        out.append((s, s + h.old_count, h.new_lines()))
    return out


def recombine(base, copies, check, passes=2) -> dict:
    """Hunk-by-hunk recombinant of the copies, choosing per block the version with the lowest whole-text load."""
    if not copies:
        raise ValueError("need at least one copy")
    fn = _make_check(check)
    bl = split_lines(base)
    loads = {n: fn(t) for n, t in copies.items()}
    order = sorted(copies, key=lambda n: (loads[n], n))           # lowest-load copy first
    hk = {n: _hunks(base, copies[n]) for n in copies}
    spans = sorted((s, e) for n in copies for s, e, _ in hk[n])
    blocks = []
    for s, e in spans:                                            # merge overlapping or touching ranges
        if blocks and s <= blocks[-1][1]:
            blocks[-1][1] = max(blocks[-1][1], e)
        else:
            blocks.append([s, e])

    def version(n, s, e):
        out, pos = [], s
        for hs, he, new in hk[n]:
            if s <= hs and he <= e:                               # every hunk lies inside exactly one block
                out += bl[pos:hs] + new
                pos = he
        return "".join(out + bl[pos:e])

    cands = []
    for s, e in blocks:
        opts = []
        for n in order:
            v = version(n, s, e)
            if v not in [o[1] for o in opts]:
                opts.append((n, v))
        base_v = "".join(bl[s:e])
        if base_v not in [o[1] for o in opts]:
            opts.append(("base", base_v))
        cands.append(opts)

    def build(choice):
        out, pos = [], 0
        for (s, e), k, opts in zip(blocks, choice, cands):
            out.append("".join(bl[pos:s]))
            out.append(opts[k][1])
            pos = e
        out.append("".join(bl[pos:]))
        return "".join(out)

    best_src = order[0]
    choice = [next(i for i, o in enumerate(opts) if o[1] == version(best_src, s, e))
              for (s, e), opts in zip(blocks, cands)]
    cur_load = fn(build(choice))
    evals = 1
    for _ in range(passes):
        improved = False
        for b, opts in enumerate(cands):
            for k in range(len(opts)):
                if k == choice[b]:
                    continue
                trial = choice[:b] + [k] + choice[b + 1:]
                ld = fn(build(trial))
                evals += 1
                if ld < cur_load:
                    choice, cur_load, improved = trial, ld, True
        if not improved:
            break
    text = build(choice)
    return {"text": text, "load": cur_load, "copy_loads": loads, "best_single_load": loads[order[0]],
            "blocks": len(blocks), "sources": [cands[b][k][0] for b, k in enumerate(choice)],
            "check_calls": evals + len(copies)}


# ------------------------------------------------------------------ selftest / CLI
def _selftest() -> bool:
    ok = {}
    rng = random.Random("muller/selftest")
    seed = rng.randrange(10**6)
    asex = simulate(N=150, U=0.2, s=0.05, L=256, generations=250, sex=False, seed=seed)
    sexy = simulate(N=150, U=0.2, s=0.05, L=256, generations=250, sex=True, seed=seed)
    print(f"  Haigh n0 = N e^(-U/s) = {asex['haigh_n0']:.2f}; asexual clicks {asex['clicks']}, final min load "
          f"{asex['final_min_load']}; sexual clicks {sexy['clicks']}, final min load {sexy['final_min_load']}")
    ok["asexual: the ratchet clicks (least-loaded class lost >= 3 times)"] = asex["clicks"] >= 3
    ok["asexual: minimum load never decreases (no back mutation, no recombination)"] = all(
        b >= a for a, b in zip(asex["min_load"], asex["min_load"][1:]))
    ok["recombination recovers the least-loaded class (sexual final min load < asexual by >= 3)"] = (
        sexy["final_min_load"] + 3 <= asex["final_min_load"])
    base = "".join(f"line {i}: ok\n" for i in range(30))
    bl = base.splitlines(keepends=True)
    c1 = bl[:]
    c1[3], c1[20] = "line 3: BUG\n", "line 20: fixed\n"
    c2 = bl[:]
    c2[3], c2[20] = "line 3: fixed\n", "line 20: BUG\n"
    c3 = bl[:]
    c3[3], c3[20], c3[25] = "line 3: BUG\n", "line 20: BUG\n", "line 25: BUG\n"
    copies = {"c1": "".join(c1), "c2": "".join(c2), "c3": "".join(c3)}
    bugs = lambda t: t.count("BUG")
    a = assess(base, copies, bugs, history=[0, 0], lineage={"c1": "base", "c2": "c1", "c3": "c2"}, max_depth=2)
    ok["click detected: every copy carries a defect the history's best (0) did not"] = (
        a["click"] and a["best_load"] == 1)
    ok["telomere: a copy of a copy of a copy (depth 3 > 2) is flagged"] = (
        [r["telomere_exhausted"] for r in a["rows"] if r["copy"] == "c3"] == [True]
        and not any(r["telomere_exhausted"] for r in a["rows"] if r["copy"] != "c3"))
    r = recombine(base, copies, bugs)
    print(f"  recombinant: load {r['load']} from copies with loads {sorted(r['copy_loads'].values())}, "
          f"{r['blocks']} blocks, sources {r['sources']}")
    ok["recombinant beats every single copy (load 0 from loads 1, 1, 3) and keeps both fixes"] = (
        r["load"] == 0 and "line 3: fixed" in r["text"] and "line 20: fixed" in r["text"]
        and len(split_lines(r["text"])) == 30)
    try:
        assess(base, {}, bugs)
        ok["planted bad input (no copies) is rejected"] = False
    except ValueError:
        ok["planted bad input (no copies) is rejected"] = True
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    if argv[0] in ("assess", "recombine") and "--check" in argv:
        i = argv.index("--check")
        check = argv[i + 1]
        rest = argv[1:i] + argv[i + 2:]
        out = None
        if "-o" in rest:
            j = rest.index("-o")
            out = rest[j + 1]
            rest = rest[:j] + rest[j + 2:]
        rd = lambda p: Path(p).read_text(encoding="utf-8")
        base, copies = rd(rest[0]), {p: rd(p) for p in rest[1:]}
        if argv[0] == "assess":
            res = assess(base, copies, check)
            for row in res["rows"]:
                print(f"{row['copy']}: load {row['load']}, {row['divergence']} changed lines")
            print(res["verdict"])
        else:
            res = recombine(base, copies, check)
            print(f"recombinant load {res['load']} (best single copy {res['best_single_load']}), "
                  f"blocks from {res['sources']}")
            if out:
                Path(out).write_bytes(res["text"].encode("utf-8"))
        return 0
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
