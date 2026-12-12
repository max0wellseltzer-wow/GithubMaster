"""probe.py - run a module's edge-case probes from one JSON spec, print a table, keep the spec as a regression fixture.

    python probe.py SPEC.json                       # table; exit 1 if any probe with an expectation FAILS
    python probe.py SPEC.json --record OUT.json     # write a copy where every probe has an expectation (golden)
    python probe.py SPEC.json --bisect NAME         # shrink NAME's first list argument to a smallest failing input
    python probe.py --selftest

SPEC.json:
  {"target": "mymod.py:func",            (a path relative to the spec file, or an importable "pkg.mod:func")
   "probes": [
     {"name": "empty",   "args": [[]],              "expect": {"raises": "ValueError"}},
     {"name": "one row", "args": [[5.0]],           "expect": {"equals": 5.0}},
     {"name": "nan",     "args": [[1.0, NaN]],      "expect": {"is_nan": true}},
     {"name": "ties",    "args": [[2, 2, 2]],       "expect": {"approx": 2.0, "tol": 1e-9}},
     {"name": "huge",    "args": [[1e308, 1e308]],  "expect": {"finite": true}},
     {"name": "types",   "args": [[1, 2]],          "expect": {"type": "float"}},
     {"name": "seen",    "args": [["C:\\x\\y.csv"]]}          (no expect: the result is only shown, SEEN)
   ]}
JSON may carry NaN / Infinity (Python's json reads them). Expectations: raises, equals, approx(+tol), is_nan,
is_none, finite, type, len. Exit 0 all OK/SEEN, 1 a FAIL, 2 a bad spec.
"""
from __future__ import annotations

import argparse
import importlib
import importlib.util
import json
import math
import sys
import tempfile
from pathlib import Path


def load_target(spec_path: Path, target: str):
    mod_part, _, func = target.rpartition(":")
    if not mod_part or not func:
        raise ValueError(f"target must be 'module.py:func' or 'pkg.mod:func', got {target!r}")
    if mod_part.endswith(".py"):
        path = (spec_path.parent / mod_part).resolve()
        name = "probe_target_" + path.stem
        spec = importlib.util.spec_from_file_location(name, path)
        if spec is None or spec.loader is None:
            raise ValueError(f"cannot load {path}")
        mod = importlib.util.module_from_spec(spec)
        sys.path.insert(0, str(path.parent))
        try:
            spec.loader.exec_module(mod)
        finally:
            sys.path.pop(0)
    else:
        mod = importlib.import_module(mod_part)
    return getattr(mod, func)


def call(fn, args, kwargs):
    try:
        return ("ok", fn(*args, **kwargs))
    except Exception as exc:  # a probe records what the edge does, including raising
        return ("raised", exc)


def same(a, b) -> bool:
    if isinstance(a, float) and isinstance(b, float) and math.isnan(a) and math.isnan(b):
        return True
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return a == b


def judge(outcome, expect: dict | None) -> tuple[str, str]:
    """-> (verdict OK/FAIL/SEEN, reason)."""
    kind, val = outcome
    if not expect:
        return "SEEN", ""
    if "raises" in expect:
        if kind == "raised" and type(val).__name__ == expect["raises"]:
            return "OK", ""
        return "FAIL", f"wanted {expect['raises']}"
    if kind == "raised":
        return "FAIL", f"raised {type(val).__name__}"
    checks = []
    if "equals" in expect:
        checks.append((same(val, expect["equals"]), f"wanted == {expect['equals']!r}"))
    if "approx" in expect:
        tol = float(expect.get("tol", 1e-9))
        ok = isinstance(val, (int, float)) and not math.isnan(val) and abs(val - expect["approx"]) <= tol * max(1.0, abs(expect["approx"]))
        checks.append((ok, f"wanted ~{expect['approx']!r}"))
    if expect.get("is_nan"):
        checks.append((isinstance(val, float) and math.isnan(val), "wanted NaN"))
    if expect.get("is_none"):
        checks.append((val is None, "wanted None"))
    if expect.get("finite"):
        checks.append((isinstance(val, (int, float)) and math.isfinite(val), "wanted finite"))
    if "type" in expect:
        checks.append((type(val).__name__ == expect["type"], f"wanted type {expect['type']}"))
    if "len" in expect:
        checks.append((hasattr(val, "__len__") and len(val) == expect["len"], f"wanted len {expect['len']}"))
    bad = [why for ok, why in checks if not ok]
    return ("FAIL", "; ".join(bad)) if bad else ("OK", "")


def short(x, n: int = 38) -> str:
    s = repr(x)
    return s if len(s) <= n else s[: n - 3] + "..."


def shown(outcome) -> str:
    kind, val = outcome
    return f"raised {type(val).__name__}: {val}" if kind == "raised" else short(val)


def run_spec(spec_path: Path) -> tuple[list[dict], object]:
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    fn = load_target(spec_path, spec["target"])
    rows = []
    for p in spec["probes"]:
        out = call(fn, p.get("args", []), p.get("kwargs", {}))
        verdict, why = judge(out, p.get("expect"))
        rows.append({"probe": p, "outcome": out, "verdict": verdict, "why": why})
    return rows, fn


def table(rows: list[dict]) -> list[str]:
    lines = [f"{'probe':<14} {'input':<38} {'returned':<40} verdict"]
    for r in rows:
        p = r["probe"]
        lines.append(f"{p['name'][:14]:<14} {short(p.get('args', [])):<38} {shown(r['outcome'])[:40]:<40} "
                     f"{r['verdict']}{'  ' + r['why'] if r['why'] else ''}")
    n = {v: sum(r["verdict"] == v for r in rows) for v in ("OK", "FAIL", "SEEN")}
    lines.append(f"probes: {len(rows)}  OK: {n['OK']}  FAIL: {n['FAIL']}  SEEN: {n['SEEN']}")
    return lines


def golden(spec_path: Path, rows: list[dict]) -> dict:
    """A copy of the spec where each probe without an expectation gets the observed one (raises / equals)."""
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    for p, r in zip(spec["probes"], rows):
        if p.get("expect"):
            continue
        kind, val = r["outcome"]
        if kind == "raised":
            p["expect"] = {"raises": type(val).__name__}
        else:
            try:
                json.dumps(val)
            except (TypeError, ValueError):
                p["expect_note"] = f"not recordable: {type(val).__name__}"
                continue
            p["expect"] = {"is_nan": True} if isinstance(val, float) and math.isnan(val) else {"equals": val}
    return spec


def bisect(fn, probe: dict) -> tuple[list, int]:
    """Delta-debug the probe's FIRST argument (a list) down to a smallest input that still FAILS the same way.
    Returns (smallest list, calls made)."""
    args = list(probe.get("args", []))
    if not args or not isinstance(args[0], list):
        raise ValueError("bisect needs a list as the probe's first argument")
    expect, kwargs = probe.get("expect"), probe.get("kwargs", {})
    calls = 0

    def fails(xs) -> bool:
        nonlocal calls
        calls += 1
        return judge(call(fn, [xs] + args[1:], kwargs), expect)[0] == "FAIL"

    cur = args[0]
    if not fails(cur):
        raise ValueError("the probe does not fail; nothing to bisect")
    n = 2
    while len(cur) >= 2:
        size = max(1, len(cur) // n)
        chunks = [cur[i:i + size] for i in range(0, len(cur), size)]
        for i, ch in enumerate(chunks):
            if fails(ch):
                cur, n = ch, 2
                break
            rest = [x for j, c in enumerate(chunks) if j != i for x in c]
            if len(chunks) > 2 and fails(rest):
                cur, n = rest, max(n - 1, 2)
                break
        else:
            if n >= len(cur):
                break
            n = min(len(cur), n * 2)
    return cur, calls


def _selftest() -> bool:
    d = Path(tempfile.mkdtemp(prefix="probe_selftest_"))
    (d / "stats.py").write_text(
        "import math\n"
        "def mean(xs):\n    return sum(xs) / len(xs)\n"
        "def safe_mean(xs):\n"
        "    if any(x < 0 for x in xs):\n        raise ValueError('negative')\n"
        "    return sum(xs) / len(xs)\n"
        "def pair_bug(xs):\n"
        "    if any(x < 0 for x in xs) and any(x > 100 for x in xs):\n        raise ValueError('pair')\n"
        "    return 1.0\n", encoding="utf-8")
    spec = {"target": "stats.py:mean", "probes": [
        {"name": "empty", "args": [[]], "expect": {"raises": "ZeroDivisionError"}},
        {"name": "one", "args": [[5.0]], "expect": {"equals": 5.0}},
        {"name": "nan", "args": [[1.0, float("nan")]], "expect": {"is_nan": True}},
        {"name": "ties", "args": [[2, 2, 2]], "expect": {"approx": 2.0}},
        {"name": "huge", "args": [[1e308, 1e308]], "expect": {"finite": True}},
        {"name": "ints", "args": [[1, 2]]},
        {"name": "wrong exc", "args": [[]], "expect": {"raises": "ValueError"}}]}
    sp = d / "spec.json"
    sp.write_text(json.dumps(spec), encoding="utf-8")
    ok = {}
    rows, fn = run_spec(sp)
    v = {r["probe"]["name"]: r["verdict"] for r in rows}
    ok["edge verdicts (empty raises, one, nan, ties OK)"] = all(v[k] == "OK" for k in ("empty", "one", "nan", "ties"))
    ok["overflow caught: 1e308+1e308 is inf -> FAIL finite"] = v["huge"] == "FAIL"
    ok["no expect -> SEEN"] = v["ints"] == "SEEN"
    ok["wrong exception type -> FAIL"] = v["wrong exc"] == "FAIL"
    ok["NaN equals NaN inside lists"] = same([1.0, float("nan")], [1.0, float("nan")]) and not same([1.0], [2.0])
    gold = golden(sp, rows)
    ok["record turns SEEN into equals 1.5"] = gold["probes"][5]["expect"] == {"equals": 1.5}
    gp = d / "gold.json"
    gp.write_text(json.dumps(gold), encoding="utf-8")
    (d / "stats.py").write_text((d / "stats.py").read_text(encoding="utf-8").replace(
        "return sum(xs) / len(xs)\ndef safe", "return sum(xs) / (len(xs) + 0.0) if len(xs) != 2 else 9.9\ndef safe"),
        encoding="utf-8")
    rows2, _ = run_spec(gp)
    ok["golden catches a changed answer"] = [r["verdict"] for r in rows2][5] == "FAIL"
    sfn = load_target(sp, "stats.py:safe_mean")
    big = {"name": "mixed", "args": [[3, 1, 4, 1, 5, 9, 2, 6, -7, 5, 3, 5, 8, 9, 7, 9]], "expect": {"finite": True}}
    small, calls = bisect(sfn, big)
    ok["bisect shrinks 16 values to [-7]"] = small == [-7]
    ok["bisect is cheap (< 40 calls)"] = calls < 40
    pair = load_target(sp, "stats.py:pair_bug")
    small2, _ = bisect(pair, {"name": "pair", "args": [[1, -5, 2, 3, 7, 4, 200, 6]], "expect": {"finite": True}})
    ok["bisect keeps a two-element cause (complements)"] = small2 == [-5, 200]
    try:
        bisect(sfn, {"name": "fine", "args": [[1, 2]], "expect": {"finite": True}})
        ok["bisect refuses a passing probe"] = False
    except ValueError:
        ok["bisect refuses a passing probe"] = True
    lines = table(rows)
    ok["table summary line"] = lines[-1] == "probes: 7  OK: 4  FAIL: 2  SEEN: 1"
    for k, good in ok.items():
        print(("PASS " if good else "FAIL ") + k)
    return all(ok.values())


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("spec", nargs="?")
    ap.add_argument("--record")
    ap.add_argument("--bisect")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return 0 if _selftest() else 1
    if not a.spec:
        ap.print_usage()
        return 2
    sp = Path(a.spec)
    try:
        rows, fn = run_spec(sp)
    except (OSError, ValueError, KeyError, AttributeError, ImportError, json.JSONDecodeError) as exc:
        print(f"BAD SPEC: {exc}")
        return 2
    if a.bisect:
        probe = next((r["probe"] for r in rows if r["probe"]["name"] == a.bisect), None)
        if probe is None:
            print(f"BAD SPEC: no probe named {a.bisect!r}")
            return 2
        try:
            small, calls = bisect(fn, probe)
        except ValueError as exc:
            print(f"BISECT: {exc}")
            return 2
        print(f"BISECT {a.bisect}: {len(probe['args'][0])} -> {len(small)} values in {calls} calls: {short(small, 200)}")
        return 1
    print("\n".join(table(rows)))
    if a.record:
        Path(a.record).write_text(json.dumps(golden(sp, rows), indent=1), encoding="utf-8")
        print(f"recorded -> {a.record}")
    return 1 if any(r["verdict"] == "FAIL" for r in rows) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
