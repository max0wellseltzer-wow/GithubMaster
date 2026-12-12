"""equivalence-probe: before writing a test to kill a planted bug, find out whether the plant can change behaviour.

Loads the original file and the planted copy (each from its own temp folder; the repo is never written), calls the
same function on seeded random and edge inputs, and compares the results. One differing input is a WITNESS (seed a
killing test with it). No difference on every input is LIKELY_EQUIVALENT: write down why (IEEE commutativity, a
redundant guard, a constant that normalises away) before spending a test on it.

    python equiv_probe.py --root REPO --plant plants/x.json --case N --func NAME --gen SPEC [--n 2000] [--seed 7]
    python equiv_probe.py --root REPO --file pkg/mod.py --old TEXT --new TEXT --func NAME --gen SPEC
    python equiv_probe.py --root REPO --plant plants/x.json --list            # cases with MISSING / AMBIGUOUS
    python equiv_probe.py --selftest

--gen SPEC is a comma-separated list, one per positional argument:
    int:LO:HI   float:LO:HI   bool   choice:A|B|C (python literals)   list-int:LO:HI:MAXLEN   list-float:LO:HI:MAXLEN
  or --gen-py "EXPR" with r = random.Random, returning a tuple of args, e.g. "(r.randint(0, 9), r.random())".
Edge values (bounds, 0, -1, 1, empty lists) are tried first. --rtol (default 0, exact) treats float differences
within it as equal. Exit: 0 DIFFERS, 1 LIKELY_EQUIVALENT, 2 usage / MISSING / AMBIGUOUS / load error.
"""
from __future__ import annotations

import argparse
import ast
import importlib.util
import inspect
import json
import math
import random
import shutil
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True


# ---------- inputs ----------
def _gen_one(tok: str):
    parts = tok.split(":")
    kind = parts[0]
    if kind == "int":
        lo, hi = int(parts[1]), int(parts[2])
        edges = sorted({lo, hi} | ({0, 1, -1} & set(range(lo, hi + 1))))
        return edges, lambda r: r.randint(lo, hi)
    if kind == "float":
        lo, hi = float(parts[1]), float(parts[2])
        edges = [lo, hi] + [v for v in (0.0, -0.0, 1.0, -1.0, 0.5) if lo <= v <= hi]
        return edges, lambda r: r.uniform(lo, hi)
    if kind == "bool":
        return [False, True], lambda r: r.random() < 0.5
    if kind == "choice":
        vals = [ast.literal_eval(v) for v in tok[len("choice:"):].split("|")]
        return list(vals), lambda r: r.choice(vals)
    if kind in ("list-int", "list-float"):
        lo, hi, mx = float(parts[1]), float(parts[2]), int(parts[3])
        one = (lambda r: r.randint(int(lo), int(hi))) if kind == "list-int" else (lambda r: r.uniform(lo, hi))
        cast = int if kind == "list-int" else float
        edges = [[], [cast(lo)], [cast(hi), cast(lo)], [cast(lo)] * min(3, mx)]
        return edges, lambda r: [one(r) for _ in range(r.randint(0, mx))]
    raise ValueError(f"unknown --gen token {tok!r}")


def inputs(spec: str | None, py: str | None, n: int, seed: int):
    r = random.Random(seed)
    if py:
        for _ in range(n):
            v = eval(py, {"r": r, "math": math})  # noqa: S307 - the user's own generator expression
            yield v if isinstance(v, (tuple, dict)) else (v,)
        return
    gens = [_gen_one(t.strip()) for t in (spec or "").split(",") if t.strip()]
    if not gens:
        yield from (() for _ in range(1))
        return
    longest = max(len(e) for e, _ in gens)
    for i in range(longest):                                  # edges first, aligned per argument
        yield tuple(e[i % len(e)] for e, _ in gens)
    for _ in range(n):
        yield tuple(g(r) for _, g in gens)


# ---------- comparing ----------
def _norm(v):
    if hasattr(v, "tolist") and callable(v.tolist):           # numpy arrays and scalars, without importing numpy
        try:
            return ("array", getattr(v, "shape", None), _norm(v.tolist()))
        except Exception:
            pass
    if isinstance(v, (list, tuple)):
        return (type(v).__name__, [_norm(x) for x in v])
    if isinstance(v, dict):
        return ("dict", sorted(((repr(k), _norm(x)) for k, x in v.items()), key=lambda kv: kv[0]))
    if isinstance(v, (set, frozenset)):
        return ("set", sorted(repr(_norm(x)) for x in v))
    return v


def same(a, b, rtol: float = 0.0) -> bool:
    if isinstance(a, float) and isinstance(b, float):
        if math.isnan(a) or math.isnan(b):
            return math.isnan(a) and math.isnan(b)
        if a == b:
            return rtol > 0 or math.copysign(1, a) == math.copysign(1, b)   # exact mode also tells -0.0 from 0.0
        return rtol > 0 and abs(a - b) <= rtol * max(abs(a), abs(b))
    if isinstance(a, tuple) and isinstance(b, tuple) or isinstance(a, list) and isinstance(b, list):
        return type(a) is type(b) and len(a) == len(b) and all(same(x, y, rtol) for x, y in zip(a, b))
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool) and not isinstance(b, bool):
        return same(float(a), float(b), rtol) and type(a) is type(b)
    return a == b


def call(fn, args):
    try:
        if isinstance(args, dict):                             # --gen-py may return a dict of keyword arguments
            return ("ok", _norm(fn(**{k: _copy(v) for k, v in args.items()})))
        return ("ok", _norm(fn(*[_copy(a) for a in args])))
    except Exception as e:                                     # an exception is an output too
        return ("raised", type(e).__name__)


def _copy(a):
    return list(a) if isinstance(a, list) else a


# ---------- loading ----------
def load(path: Path, root: Path, rel: str, tag: str):
    """Import PATH as if it lived at REL inside ROOT, so relative and absolute imports resolve against the repo."""
    dotted = rel[:-3].replace("\\", "/").replace("/", ".")
    pkg = dotted.rpartition(".")[0]
    name = (pkg + "." if pkg else "") + f"_equiv_{tag}_" + dotted.rpartition(".")[2]
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    mod.__package__ = pkg
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def resolve(mod, func: str):
    obj = mod
    for part in func.split("."):
        obj = getattr(obj, part)
    return obj


def probe(root: Path, rel: str, old: str, new: str, func: str, spec: str | None = None, py: str | None = None,
          n: int = 2000, seed: int = 7, rtol: float = 0.0) -> dict:
    src = (root / rel).read_text(encoding="utf-8")
    count = src.count(old)
    if count == 0:
        return {"verdict": "MISSING", "why": "old text not in the file"}
    mutated = src.replace(old, new, 1)
    tmp = Path(tempfile.mkdtemp(prefix="equiv_probe_"))
    try:
        (tmp / "orig").mkdir()
        (tmp / "mut").mkdir()
        po, pm = tmp / "orig" / Path(rel).name, tmp / "mut" / Path(rel).name
        po.write_text(src, encoding="utf-8")
        pm.write_text(mutated, encoding="utf-8")
        tag = str(abs(hash((rel, old, new))) % 10**8)
        fo = resolve(load(po, root, rel, "o" + tag), func)
        fm = resolve(load(pm, root, rel, "m" + tag), func)
        try:
            touched = inspect.getsource(fo) != inspect.getsource(fm)
        except (OSError, TypeError):
            touched = None
        tried = valid = 0
        for args in inputs(spec, py, n, seed):
            tried += 1
            a, b = call(fo, args), call(fm, args)
            valid += a[0] == "ok"
            if not (a[0] == b[0] and same(a[1], b[1], rtol)):
                return {"verdict": "DIFFERS", "witness": args, "original": a, "planted": b, "tried": tried,
                        "occurrences": count, "plant_inside_func": touched}
        if valid == 0:
            return {"verdict": "NO_VALID_CALLS", "tried": tried, "why": f"the original raised on all {tried} "
                    f"inputs (last: {a[1]}); fix --gen (keyword-only args need --gen-py returning a dict)"}
        return {"verdict": "LIKELY_EQUIVALENT", "tried": tried, "valid": valid, "occurrences": count, "plant_inside_func": touched,
                "why": ("the plant is outside --func's own source; it can act only through callees, globals or "
                        "other entry points - probe those" if touched is False else
                        "no input distinguished them; name the reason class (IEEE reorder, redundant guard, "
                        "normalised constant, unreachable branch) or widen --gen")}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def show(r: dict) -> str:
    if r["verdict"] == "DIFFERS":
        return (f"DIFFERS after {r['tried']} inputs; witness args={r['witness']!r}\n"
                f"  original -> {r['original']!r}\n  planted  -> {r['planted']!r}")
    if r["verdict"] == "LIKELY_EQUIVALENT":
        return f"LIKELY_EQUIVALENT after {r['tried']} inputs, {r['valid']} returned normally (plant inside func: {r['plant_inside_func']}); {r['why']}"
    return f"{r['verdict']}: {r.get('why', '')}"


def list_cases(root: Path, plant: Path) -> list[str]:
    out = []
    for i, c in enumerate(json.loads(plant.read_text(encoding="utf-8"))):
        p = root / c["file"]
        k = p.read_text(encoding="utf-8").count(c["old"]) if p.is_file() else -1
        state = "FILE_GONE" if k < 0 else "MISSING" if k == 0 else "OK" if k == 1 else f"AMBIGUOUS x{k} (first is planted)"
        out.append(f"[{i}] {state:10} {c['file']}: {c['old'].strip()[:60]!r} -> {c['new'].strip()[:40]!r}")
    return out


# ---------- selftest ----------
MOD = '''import math

def total(xs):
    s = 0.0
    for x in xs:
        s = s + x
    return s

def clip(x, lo, hi):
    if x < lo:
        return lo
    if x > hi:
        return hi
    return x

def odd_prod(k):
    return math.prod(range(1, 2 * k - 2, 2)) if k >= 2 else 1

def ratio(a, b):
    return a / b

def helper(x):
    return x + 1

def outer(x):
    return x * 2
'''


def _selftest() -> int:
    ok: dict[str, bool] = {}
    with tempfile.TemporaryDirectory(prefix="equiv_selftest_") as t:
        root = Path(t)
        (root / "pkg").mkdir()
        (root / "pkg" / "__init__.py").write_text("", encoding="utf-8")
        (root / "pkg" / "m.py").write_text(MOD, encoding="utf-8")
        before = (root / "pkg" / "m.py").read_bytes()
        r = probe(root, "pkg/m.py", "if x > hi:", "if x >= hi:", "clip", "float:-5:5,float:-1:-1,float:1:1")
        ok["boundary plant > -> >= is EQUIVALENT for clip (returns hi either way)"] = r["verdict"] == "LIKELY_EQUIVALENT"
        r = probe(root, "pkg/m.py", "if x < lo:", "if x <= lo + 0.5:", "clip", "float:-5:5,float:-1:-1,float:1:1")
        ok["real bug (shifted bound) is DIFFERS with a witness"] = r["verdict"] == "DIFFERS" and len(r["witness"]) == 3
        r = probe(root, "pkg/m.py", "range(1, 2 * k - 2, 2)", "range(1, 2 * k - 1, 2)", "odd_prod", "int:0:40")
        ok["tv-blend p4 (2k-3)!! bound plant is EQUIVALENT (same odd numbers)"] = r["verdict"] == "LIKELY_EQUIVALENT"
        r = probe(root, "pkg/m.py", "range(1, 2 * k - 2, 2)", "range(1, 2 * k, 2)", "odd_prod", "int:0:40")
        ok["a one-step-further bound DIFFERS"] = r["verdict"] == "DIFFERS"
        r = probe(root, "pkg/m.py", "s = s + x", "s = x + s", "total", "list-float:-1e3:1e3:30")
        ok["IEEE commutative reorder s+x -> x+s is EQUIVALENT"] = r["verdict"] == "LIKELY_EQUIVALENT"
        r = probe(root, "pkg/m.py", "return a / b", "return a * (1 / b)", "ratio", "float:-10:10,float:0.1:10")
        ok["a/b -> a*(1/b) DIFFERS in the last bit with exact compare"] = r["verdict"] == "DIFFERS"
        r = probe(root, "pkg/m.py", "return a / b", "return a * (1 / b)", "ratio", "float:-10:10,float:0.1:10",
                  rtol=1e-12)
        ok["...and is EQUIVALENT within rtol 1e-12"] = r["verdict"] == "LIKELY_EQUIVALENT"
        r = probe(root, "pkg/m.py", "return a / b", "return a // b if b else 0", "ratio", "float:-10:10,float:0:0")
        ok["exception vs value (ZeroDivisionError vs 0) DIFFERS"] = r["verdict"] == "DIFFERS"
        r = probe(root, "pkg/m.py", "return x + 1", "return x + 2", "outer", "int:-5:5")
        ok["plant outside --func is EQUIVALENT and says so"] = (r["verdict"] == "LIKELY_EQUIVALENT"
                                                               and r["plant_inside_func"] is False)
        r = probe(root, "pkg/m.py", "not in the file", "x", "outer", "int:0:1")
        ok["MISSING old text is refused"] = r["verdict"] == "MISSING"
        r = probe(root, "pkg/m.py", "return x * 2", "return x + x", "outer", None, "(r.randint(-10**6, 10**6),)")
        ok["--gen-py works (x*2 vs x+x on ints: EQUIVALENT)"] = r["verdict"] == "LIKELY_EQUIVALENT"
        r = probe(root, "pkg/m.py", "return a / b", "return a / b + 1", "ratio", "float:1:2")
        ok["inputs that always raise give NO_VALID_CALLS, never EQUIVALENT"] = r["verdict"] == "NO_VALID_CALLS"
        r = probe(root, "pkg/m.py", "return a / b", "return b / a", "ratio", None, "dict(a=r.uniform(1, 2), b=3.0)")
        ok["--gen-py dict gives keyword arguments (a/b vs b/a DIFFERS)"] = r["verdict"] == "DIFFERS"
        ok["the source file was never written"] = (root / "pkg" / "m.py").read_bytes() == before
        pj = root / "plants.json"
        pj.write_text(json.dumps([{"file": "pkg/m.py", "old": "return x", "new": "return 0"},
                                  {"file": "pkg/m.py", "old": "nope", "new": "x"}]), encoding="utf-8")
        rows = list_cases(root, pj)
        ok["--list marks AMBIGUOUS and MISSING cases"] = "AMBIGUOUS" in rows[0] and "MISSING" in rows[1]
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    n = sum(ok.values())
    print(f"[equivalence-probe] selftest {n}/{len(ok)} PASS")
    return 0 if n == len(ok) else 1


def main(argv: list[str]) -> int:
    if argv[:1] == ["--selftest"]:
        return _selftest()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", required=True)
    ap.add_argument("--plant")
    ap.add_argument("--case", type=int)
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--file")
    ap.add_argument("--old")
    ap.add_argument("--new")
    ap.add_argument("--func")
    ap.add_argument("--gen")
    ap.add_argument("--gen-py")
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--rtol", type=float, default=0.0)
    a = ap.parse_args(argv)
    root = Path(a.root).resolve()
    if a.plant and a.list:
        print("\n".join(list_cases(root, Path(a.plant))))
        return 0
    if a.plant:
        if a.case is None:
            print("--plant needs --case N (see --list)")
            return 2
        c = json.loads(Path(a.plant).read_text(encoding="utf-8"))[a.case]
        rel, old, new = c["file"], c["old"], c["new"]
    else:
        rel, old, new = a.file, a.old, a.new
    if not (rel and old is not None and new is not None and a.func):
        print("need --plant/--case or --file/--old/--new, and --func")
        return 2
    try:
        r = probe(root, rel, old, new, a.func, a.gen, a.gen_py, a.n, a.seed, a.rtol)
    except Exception as e:
        print(f"LOAD_ERROR: {type(e).__name__}: {e}")
        return 2
    print(f"{rel} :: {a.func}  {old.strip()[:50]!r} -> {new.strip()[:50]!r}")
    print(show(r))
    return {"DIFFERS": 0, "LIKELY_EQUIVALENT": 1}.get(r["verdict"], 2)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
