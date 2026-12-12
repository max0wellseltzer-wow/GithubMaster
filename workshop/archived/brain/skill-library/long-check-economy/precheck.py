"""long-check-economy: never pay for a long check twice.

1. Before a long check, run its cheap gates first (lint, types, the vacuous-assert scan, tests.json) - seconds,
   not the 26-73 minutes the test suite takes.
2. Run the long check through a wrapper that tees the output to a log and ALWAYS saves the failing test ids
   (failed_ids.txt), parsed from the log and from a junit XML the wrapper asks pytest for (PYTEST_ADDOPTS), so a
   red result never needs a rerun just to learn which test failed.

    python precheck.py plan PROJECT                    # the check's steps from check.bat/check.sh, CHEAP or HEAVY
    python precheck.py gates PROJECT [--run]           # run the CHEAP steps + the built-in vacuous scan (dry without --run)
    python precheck.py vacuous PATH [PATH ...]         # x == x, assert True, assert (cond, "msg") ... (stdlib AST)
    python precheck.py run PROJECT [--log-dir DIR] [-- CMD ...]   # full check with tee + failed_ids.txt
    python precheck.py failed LOG [--junit XML]        # failing ids from a saved log (works on old logs too)
    python precheck.py --selftest

Exit codes: plan 0; gates 0 all cheap gates pass / 1 one failed; vacuous 1 if any found; run = the check's code;
failed 1 if any ids.
"""
from __future__ import annotations

import ast
import os
import re
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from pathlib import Path

HEAVY = re.compile(r"pytest|check_all|forge\.check|tv_core\.checklog|lens\.check|run_experiments|plant\.py")
SKIP_LINE = re.compile(r"^\s*(@?echo|rem\b|::|cd\b|set\b|setlocal|exit\b|#|$)", re.I)


# ---------- plan / gates ----------
def check_file(project: Path) -> Path | None:
    for n in ("check.bat", "check.sh"):
        if (project / n).is_file():
            return project / n
    return None


def steps(project: Path) -> list[dict]:
    f = check_file(project)
    if not f:
        return []
    out = []
    for line in f.read_text(encoding="utf-8", errors="replace").splitlines():
        if SKIP_LINE.match(line):
            continue
        cmd = re.split(r"\s+\|\|\s+|\s+&&\s+", line.strip())[0].strip()
        if not cmd or cmd.lower().startswith(("if ", "for ", "goto", "call :")):
            continue
        out.append({"cmd": cmd, "kind": "HEAVY" if HEAVY.search(cmd) else "CHEAP"})
    return out


def gates(project: Path, run: bool, timeout: float = 600) -> tuple[int, list[str]]:
    lines, rc = [], 0
    for s in steps(project):
        if s["kind"] == "HEAVY":
            lines.append(f"SKIP (heavy)  {s['cmd']}")
            continue
        if not run:
            lines.append(f"WOULD RUN     {s['cmd']}")
            continue
        t0 = time.monotonic()
        p = subprocess.run(s["cmd"], shell=True, cwd=project, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=timeout, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
        dt = time.monotonic() - t0
        tail = (p.stdout + p.stderr).strip().splitlines()[-3:]
        lines.append(f"{'PASS' if p.returncode == 0 else 'FAIL'} {dt:6.1f}s {s['cmd']}" +
                     ("" if p.returncode == 0 else "\n    " + "\n    ".join(tail)))
        if p.returncode != 0:
            return 1, lines + ["GATES FAILED: fix this before paying for the long check"]
    tests = project / "tests"
    if tests.is_dir():
        found, n = vacuous([tests])
        lines.append(f"{'PASS' if not found else 'FAIL'} vacuous scan: {len(found)} in {n} asserts")
        lines += ["    " + f for f in found[:10]]
        if found:
            rc = 1
    lines.append("GATES " + ("PASSED" if rc == 0 else "FAILED") + ("" if run else " (dry run: nothing executed)"))
    return rc, lines


# ---------- vacuous asserts ----------
def _why(test: ast.expr) -> str | None:
    if isinstance(test, ast.Tuple) and test.elts:
        return "TUPLE_ALWAYS_TRUE"
    if isinstance(test, ast.Constant) and test.value:
        return "CONSTANT_TRUE"
    if isinstance(test, ast.Compare) and len(test.ops) == 1 and \
            isinstance(test.ops[0], (ast.Eq, ast.Is, ast.LtE, ast.GtE)) and \
            ast.dump(test.left) == ast.dump(test.comparators[0]):
        return "SELF_COMPARE"
    return None


def vacuous(paths: list[Path]) -> tuple[list[str], int]:
    found, n = [], 0
    files = [p for x in paths for p in ([x] if x.is_file() else sorted(x.rglob("*.py")))]
    for f in files:
        try:
            tree = ast.parse(f.read_text(encoding="utf-8", errors="replace"))
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Assert):
                n += 1
                why = _why(node.test)
                if why:
                    found.append(f"{f}:{node.lineno}: {why}: assert {ast.unparse(node.test)[:80]}")
    return found, n


# ---------- failing ids ----------
ID_LINE = re.compile(r"^(FAILED|ERROR)\s+(\S+?\.py(?:::\S+)?)(?:\s+-\s+.*)?$")
HEADER = re.compile(r"^_{3,}\s+(?:(ERROR|FAILED) at (?:setup|teardown) of\s+)?(\S.*?)\s+_{3,}$")
LOC = re.compile(r"^(\S+?\.py):\d+:\s+\w+")


def failed_ids(log_text: str, junit: Path | None = None) -> list[str]:
    ids: list[str] = []

    def add(x: str) -> None:
        x = x.replace("\\", "/")
        if x not in ids:
            ids.append(x)
    lines = log_text.splitlines()
    for ln in lines:
        m = ID_LINE.match(ln.strip())
        if m:
            add(f"{m.group(1)} {m.group(2)}")
    if not ids:                                   # no short summary (e.g. -rsxX): pair section headers with locations
        cur = None
        for ln in lines:
            h = HEADER.match(ln.strip())
            if h and h.group(2) not in ("FAILURES", "ERRORS", "warnings summary", "short test summary info"):
                cur = (h.group(1) or "FAILED", h.group(2))
                continue
            loc = LOC.match(ln.strip())
            if cur and loc:
                add(f"{cur[0]} {loc.group(1)}::{cur[1]}")
                cur = None
    if junit and junit.is_file():
        try:
            for tc in ET.parse(junit).getroot().iter("testcase"):
                bad = [c.tag for c in tc if c.tag in ("failure", "error")]
                if bad:
                    cls = tc.get("classname", "").replace(".", "/")
                    path = (tc.get("file") or (cls + ".py")).replace("\\", "/")
                    kind = "ERROR" if "error" in bad else "FAILED"
                    nid = f"{kind} {path}::{tc.get('name')}"
                    if not any(i.endswith("::" + str(tc.get("name"))) for i in ids):
                        add(nid)
        except ET.ParseError:
            pass
    return ids


def run_check(project: Path, log_dir: Path, cmd: list[str] | None = None) -> int:
    log_dir.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    log, junit = log_dir / f"{project.name}_{stamp}.log", log_dir / f"{project.name}_{stamp}_junit.xml"
    if cmd is None:
        f = check_file(project)
        if not f:
            print(f"no check.bat/check.sh in {project}")
            return 2
        cmd = ["cmd", "/c", f.name] if f.suffix == ".bat" else ["sh", f.name]
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1",
           "PYTEST_ADDOPTS": (os.environ.get("PYTEST_ADDOPTS", "") + f" --junitxml={junit}").strip()}
    t0 = time.monotonic()
    with log.open("w", encoding="utf-8") as fh:
        p = subprocess.Popen(cmd, cwd=project, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env,
                             text=True, encoding="utf-8", errors="replace")
        for ln in p.stdout:
            fh.write(ln)
            fh.flush()
            sys.stdout.write(ln)
        rc = p.wait()
    ids = failed_ids(log.read_text(encoding="utf-8", errors="replace"), junit)
    ids_file = log.with_name(log.stem + "_failed_ids.txt")
    ids_file.write_text("\n".join(ids) + ("\n" if ids else ""), encoding="utf-8")
    print(f"[long-check-economy] exit {rc} after {time.monotonic() - t0:.0f}s; log {log}; "
          f"{len(ids)} failing ids -> {ids_file}")
    for i in ids:
        print("  " + i)
    return rc


# ---------- selftest ----------
BLEND_LOG = """================================== FAILURES ===================================
_________________ test_the_scan_runs_green_on_this_repository _________________

>       assert p.returncode == 0, p.stdout + p.stderr
E       vacuous asserts: 1 in 1233 asserts

tests\\test_tools.py:50: AssertionError
============================== warnings summary ===============================
1 failed, 507 passed, 1 warning in 1576.98s (0:26:16)
CHECK FAILED: pytest
"""
FORGE_LOG = """=========================== short test summary info ===========================
ERROR tests/test_yield.py::test_the_packet_carries_the_yield_by_method - Asse...
689 passed, 1 error in 4412.91s (1:13:32)
"""
FAKE_PYTEST = r'''import os, sys
ad = os.environ.get("PYTEST_ADDOPTS", "")
path = ad.split("--junitxml=")[1].split()[0] if "--junitxml=" in ad else None
print("..F.", flush=True)
print("2 passed, 1 failed in 0.01s")
if path:
    open(path, "w").write('<testsuites><testsuite><testcase classname="tests.test_a" name="test_ok"/>'
                          '<testcase classname="tests.test_a" name="test_bad"><failure message="x"/></testcase>'
                          '</testsuite></testsuites>')
sys.exit(1)
'''


def _selftest() -> int:
    ok: dict[str, bool] = {}
    with tempfile.TemporaryDirectory(prefix="lce_selftest_") as t:
        t = Path(t)
        proj = t / "proj"
        (proj / "tests").mkdir(parents=True)
        py = "python"
        (proj / "check.bat").write_text(
            "@echo off\nrem demo\ncd /d \"%~dp0\"\nset PYTHONDONTWRITEBYTECODE=1\n"
            f"{py} -c \"print('lint ok')\" || (echo CHECK FAILED: lint & exit /b 1)\n"
            f"{py} -m pytest -q tests || (echo CHECK FAILED: pytest & exit /b 1)\n"
            f"{py} -c \"import sys; sys.exit(3)\" || (echo CHECK FAILED: types & exit /b 1)\n"
            "echo CHECK PASSED\n", encoding="utf-8")
        st = steps(proj)
        ok["plan: 3 steps, pytest is HEAVY, the two -c lines CHEAP, echo/rem/cd/set skipped"] = (
            [s["kind"] for s in st] == ["CHEAP", "HEAVY", "CHEAP"])
        rc, lines = gates(proj, run=False)
        ok["dry gates execute nothing and pass"] = rc == 0 and any(l.startswith("WOULD RUN") for l in lines)
        rc, lines = gates(proj, run=True)
        ok["known-bad cheap gate (exit 3) fails the gates before the heavy step"] = (
            rc == 1 and any(l.startswith("FAIL") for l in lines) and lines[-1].startswith("GATES FAILED"))
        (proj / "tests" / "test_v.py").write_text(
            "def test_a():\n    x = 1\n    assert x == x\n    assert True\n    assert (x > 2, 'msg')\n"
            "    assert x == 1\n    assert x is not None\n", encoding="utf-8")
        found, n = vacuous([proj / "tests"])
        ok["vacuous: x == x, assert True, tuple assert found; real asserts not"] = (
            n == 5 and len(found) == 3 and {f.split(": ")[1] for f in found} ==
            {"SELF_COMPARE", "CONSTANT_TRUE", "TUPLE_ALWAYS_TRUE"})
        (proj / "check.bat").write_text(f"@echo off\n{py} -c \"print(1)\"\n", encoding="utf-8")
        rc, lines = gates(proj, run=True)
        ok["vacuous asserts fail the gates even when every cheap step passes"] = rc == 1
        ok["blend log without a short summary: id from header + location"] = failed_ids(BLEND_LOG) == [
            "FAILED tests/test_tools.py::test_the_scan_runs_green_on_this_repository"]
        ok["forge log: the ERROR line is kept"] = failed_ids(FORGE_LOG) == [
            "ERROR tests/test_yield.py::test_the_packet_carries_the_yield_by_method"]
        ok["a green log gives no ids"] = failed_ids("....\n508 passed in 1688.29s\nCHECK PASSED\n") == []
        (t / "fake_pytest.py").write_text(FAKE_PYTEST, encoding="utf-8")
        logs = t / "logs"
        rc = run_check(proj, logs, [sys.executable, str(t / "fake_pytest.py")])
        idf = list(logs.glob("*_failed_ids.txt"))
        ok["run: exit code kept, log written, failing id saved from junit via PYTEST_ADDOPTS"] = (
            rc == 1 and len(list(logs.glob("*.log"))) == 1 and len(idf) == 1 and
            idf[0].read_text(encoding="utf-8").strip() == "FAILED tests/test_a.py::test_bad")
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    n = sum(ok.values())
    print(f"[long-check-economy] selftest {n}/{len(ok)} PASS")
    return 0 if n == len(ok) else 1


def main(argv: list[str]) -> int:
    if argv[:1] == ["--selftest"]:
        return _selftest()
    if len(argv) >= 2 and argv[0] == "plan":
        st = steps(Path(argv[1]))
        f = check_file(Path(argv[1]))
        print(f"{f}: {len(st)} steps")
        for s in st:
            print(f"  {s['kind']:5} {s['cmd']}")
        if st and all(s["kind"] == "HEAVY" for s in st):
            print("  (one opaque runner: its own lints run inside it; `gates` can only add the vacuous scan)")
        return 0
    if len(argv) >= 2 and argv[0] == "gates":
        rc, lines = gates(Path(argv[1]), "--run" in argv)
        print("\n".join(lines))
        return rc
    if len(argv) >= 2 and argv[0] == "vacuous":
        found, n = vacuous([Path(a) for a in argv[1:]])
        print("\n".join(found))
        print(f"[long-check-economy] vacuous asserts: {len(found)} in {n} asserts")
        return 1 if found else 0
    if len(argv) >= 2 and argv[0] == "failed":
        j = Path(argv[argv.index("--junit") + 1]) if "--junit" in argv else None
        ids = failed_ids(Path(argv[1]).read_text(encoding="utf-8", errors="replace"), j)
        print("\n".join(ids) if ids else "no failing ids found")
        return 1 if ids else 0
    if len(argv) >= 2 and argv[0] == "run":
        proj = Path(argv[1])
        log_dir = Path(argv[argv.index("--log-dir") + 1]) if "--log-dir" in argv else proj.parent / "check_logs"
        cmd = argv[argv.index("--") + 1:] if "--" in argv else None
        return run_check(proj, log_dir, cmd)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
