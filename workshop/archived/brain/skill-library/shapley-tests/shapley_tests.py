"""shapley_tests - share the credit for every killed mutant among the tests that kill it (the Shapley value of the
coverage game), find the keystone tests, the dead weight and a smallest covering subset.

[IMAGINED pitch] Cooperative game theory asks how to split a coalition's winnings fairly among its players. A test
suite is a coalition whose winnings are the bugs it catches; a kill RATE (mutation-audit, plant-ledger) scores the
team, never the players.
[REAL mechanism] For the coverage game v(S) = number of mutants killed by at least one test in S, the Shapley value
has a closed form: phi(t) = sum over mutants m that t kills of 1 / |killers(m)| (Shapley 1953; each mutant's unit of
value is split equally among the tests that kill it, by symmetry). It sums to the total killed (efficiency). Also:
  unique kills   mutants only this test kills - remove it and they survive (keystone tests)
  dead weight    tests that kill nothing in this mutant set
  min cover      greedy set cover: a small subset that still kills every killed mutant (ln-n approximate)
  survivors      mutants no test kills
The selftest checks the closed form against a Monte Carlo average over random player orders.

    python shapley_tests.py matrix.json            # {"mutant_id": ["test_a", "test_b"], ...}; [] = survivor
    python shapley_tests.py --build spec.json --root REPO   # run every test against every mutant in a TEMP COPY
    python shapley_tests.py --selftest
spec.json: {"tests": {"t_a": ["{python}", "-m", "pytest", "-q", "tests/test_x.py::test_a"], ...},
            "mutants": [{"id": "m1", "file": "x.py", "old": "...", "new": "..."}]}
Exit: 0 printed, 2 bad input or a test red on the unmutated copy.
"""
from __future__ import annotations

import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

IGNORE = shutil.ignore_patterns(".git", "__pycache__", "*.pyc", ".venv", "venv", "node_modules", ".pytest_cache")


def shapley(matrix: dict, tests=None) -> dict:
    tests = sorted(set(tests or []) | {t for ks in matrix.values() for t in ks})
    phi = {t: 0.0 for t in tests}
    unique = {t: [] for t in tests}
    for m, ks in matrix.items():
        ks = sorted(set(ks))
        for t in ks:
            phi[t] += 1.0 / len(ks)
        if len(ks) == 1:
            unique[ks[0]].append(m)
    return {"phi": phi, "unique": unique, "dead": [t for t in tests if phi[t] == 0],
            "survivors": sorted(m for m, ks in matrix.items() if not ks),
            "killed": sum(1 for ks in matrix.values() if ks)}


def monte_carlo_shapley(matrix: dict, tests, rounds: int = 2000, seed: int = 0) -> dict:
    rng = random.Random(seed)
    tests = list(tests)
    phi = {t: 0.0 for t in tests}
    kills = {t: {m for m, ks in matrix.items() if t in ks} for t in tests}
    for _ in range(rounds):
        rng.shuffle(tests)
        covered = set()
        for t in tests:
            new = kills[t] - covered
            phi[t] += len(new)
            covered |= new
    return {t: v / rounds for t, v in phi.items()}


def min_cover(matrix: dict) -> list:
    left = {m for m, ks in matrix.items() if ks}
    kills = {}
    for m, ks in matrix.items():
        for t in ks:
            kills.setdefault(t, set()).add(m)
    chosen = []
    while left:
        t = max(sorted(kills), key=lambda x: len(kills[x] & left))
        chosen.append(t)
        left -= kills[t]
    return chosen


def build_matrix(spec: dict, root, timeout: float = 300) -> dict:
    """Run each test command against each mutant inside a temp copy of root (never the target)."""
    tmp = Path(tempfile.mkdtemp(prefix="shapley_"))
    work = tmp / "w"

    def run(cmd):
        # A same-size mutant written in the same second as the last run keeps the mtime+size its .pyc was stamped
        # with, so Python would run the stale unmutated bytecode and every mutant would falsely survive (the
        # plant-ledger fix): purge the copy's __pycache__ and tell the child not to write new ones.
        for d in sorted(work.rglob("__pycache__"), reverse=True):
            shutil.rmtree(d, ignore_errors=True)
        c = [sys.executable if x == "{python}" else x for x in cmd]
        try:
            return subprocess.run(c, cwd=str(work), capture_output=True, timeout=timeout, stdin=subprocess.DEVNULL,
                                  env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1")).returncode
        except subprocess.TimeoutExpired:
            return None
    try:
        shutil.copytree(Path(root).resolve(), work, ignore=IGNORE)
        red = [t for t, cmd in spec["tests"].items() if run(cmd) != 0]
        if red:
            raise ValueError(f"tests red on the unmutated copy: {red}")
        matrix = {}
        for m in spec["mutants"]:
            f = work / m["file"]
            data = f.read_bytes()
            ob = m["old"].encode("utf-8")
            if ob not in data:
                matrix[m["id"]] = None
                continue
            f.write_bytes(data.replace(ob, m["new"].encode("utf-8"), 1))
            try:
                matrix[m["id"]] = sorted(t for t, cmd in spec["tests"].items() if run(cmd) != 0)
            finally:
                f.write_bytes(data)
        return matrix
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def format_report(matrix: dict, tests=None) -> str:
    missing = sorted(m for m, v in matrix.items() if v is None)
    mm = {m: v for m, v in matrix.items() if v is not None}
    r = shapley(mm, tests)
    out = [f"{'test':<40}{'shapley':>9}{'unique':>8}  unique kills"]
    for t, v in sorted(r["phi"].items(), key=lambda kv: (-kv[1], kv[0])):
        out.append(f"{t:<40}{v:>9.3f}{len(r['unique'][t]):>8}  {', '.join(r['unique'][t][:6])}")
    cover = min_cover(mm)
    out.append(f"{r['killed']} mutants killed of {len(mm)}; survivors: {', '.join(r['survivors']) or 'none'}")
    out.append(f"dead weight (kill nothing here): {', '.join(r['dead']) or 'none'}")
    out.append(f"a covering subset of {len(cover)} of {len(r['phi'])} tests keeps every kill: {', '.join(cover)}")
    if missing:
        out.append(f"mutants whose old text is missing (not run): {', '.join(missing)}")
    return "\n".join(out)


# ---------------------------------------------------------------- selftest
def _selftest() -> int:
    fails = 0

    def check(name, cond):
        nonlocal fails
        print(("PASS " if cond else "FAIL ") + name)
        fails += 0 if cond else 1

    M = {"m1": ["a"], "m2": ["a", "b"], "m3": ["a", "b", "c"], "m4": [], "m5": ["c"], "m6": ["b", "c"]}
    r = shapley(M, tests=["a", "b", "c", "d"])
    check("closed form: a = 1 + 1/2 + 1/3", abs(r["phi"]["a"] - (1 + 0.5 + 1 / 3)) < 1e-12)
    check("efficiency: values sum to the mutants killed", abs(sum(r["phi"].values()) - r["killed"]) < 1e-12
          and r["killed"] == 5)
    mc = monte_carlo_shapley(M, ["a", "b", "c", "d"], rounds=20000, seed=2)
    check("Monte Carlo over random orders agrees with the closed form (within 0.03)",
          all(abs(mc[t] - r["phi"][t]) < 0.03 for t in "abcd"))
    check("unique kills: a owns m1, c owns m5", r["unique"]["a"] == ["m1"] and r["unique"]["c"] == ["m5"])
    check("dead weight and survivors listed", r["dead"] == ["d"] and r["survivors"] == ["m4"])
    cov = min_cover(M)
    killed = {m for t in cov for m, ks in M.items() if t in ks}
    check("cover keeps every kill with 2 tests", killed == {"m1", "m2", "m3", "m5", "m6"} and len(cov) == 2)
    check("greedy cover takes the big test, not the alphabetically first",
          min_cover({"m1": ["a", "z"], "m2": ["z"], "m3": ["z"]}) == ["z"])
    tmp = Path(tempfile.mkdtemp(prefix="shapley_st_"))
    try:
        (tmp / "x.py").write_text("def f(v):\n    return v + 1\n\n\ndef g(v):\n    return v * 2\n", encoding="utf-8")
        (tmp / "t1.py").write_text("import sys\nfrom x import f\nsys.exit(0 if f(1) == 2 else 1)\n", encoding="utf-8")
        (tmp / "t2.py").write_text("import sys\nfrom x import f, g\nsys.exit(0 if f(0) == 1 and g(3) == 6 else 1)\n",
                                   encoding="utf-8")
        before = (tmp / "x.py").read_bytes()
        spec = {"tests": {"t1": ["{python}", "t1.py"], "t2": ["{python}", "t2.py"]},
                "mutants": [{"id": "f+", "file": "x.py", "old": "v + 1", "new": "v + 2"},
                            {"id": "g*", "file": "x.py", "old": "v * 2", "new": "v * 3"},
                            {"id": "gone", "file": "x.py", "old": "zzz", "new": "y"}]}
        mx = build_matrix(spec, tmp, timeout=60)
        check("built matrix: f+ killed by both, g* only by t2, stale old text marked",
              mx == {"f+": ["t1", "t2"], "g*": ["t2"], "gone": None})
        check("target untouched by the build", (tmp / "x.py").read_bytes() == before)
        check("report shows t2 as the keystone", format_report(mx).splitlines()[1].startswith("t2"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("selftest:", "ALL PASS" if not fails else f"{fails} FAILED")
    return 0 if not fails else 1


def main(argv) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if argv[0] == "--selftest":
        return _selftest()
    try:
        if argv[0] == "--build":
            spec = json.loads(Path(argv[1]).read_text(encoding="utf-8"))
            root = argv[argv.index("--root") + 1] if "--root" in argv else "."
            mx = build_matrix(spec, root)
            print(json.dumps(mx, indent=1))
            print(format_report(mx, list(spec["tests"])))
            return 0
        mx = json.loads(Path(argv[0]).read_text(encoding="utf-8"))
        print(format_report(mx))
        return 0
    except (ValueError, KeyError, OSError, IndexError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
