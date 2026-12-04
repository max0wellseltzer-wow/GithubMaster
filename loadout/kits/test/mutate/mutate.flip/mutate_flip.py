"""Flips comparison and boolean operators in a Python file one at a time and reports which flips the tests miss.

    python -S -B .claude/hooks/mutate_flip.py <file.py> -- <test command>     [--timeout SECONDS]
    python mutate_flip.py --selftest

Operators: == <-> !=, < <-> >=, > <-> <=, and <-> or, True <-> False. For up to LIMIT of them (spread over the
file) the tool flips one, runs the test command from the current folder, and puts the file back. A flip the
command still passes is a SURVIVOR: logic the tests do not check; the report names its line. The file is restored
whatever happens (try/finally) and its bytes are compared at the end. The command must pass first. Run it on
one file and the narrowest test command: it runs once per flip.
"""

from __future__ import annotations

import argparse
import ast
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]   # installed, then in GithubMaster
import hookkit as kit  # noqa: E402

LIMIT = 20
SWAP = {"==": "!=", "!=": "==", "<": ">=", ">=": "<", ">": "<=", "<=": ">", "and": "or", "or": "and",
        "True": "False", "False": "True"}
TOKEN = {ast.Eq: "==", ast.NotEq: "!=", ast.Lt: "<", ast.GtE: ">=", ast.Gt: ">", ast.LtE: "<="}


def spot(src: bytes, line: int, col: int) -> int:
    return sum(len(row) for row in src.splitlines(True)[:line - 1]) + col


def find(src: bytes, start: int, stop: int, op: str) -> int | None:
    pattern = rb"\b" + op.encode() + rb"\b" if op.isalpha() else re.escape(op.encode()) + (rb"(?!=)" if op in "<>" else b"")
    found = re.search(pattern, src[start:stop])
    return start + found.start() if found else None


def sites(src: bytes) -> list:
    """(offset, operator, line) of each flippable operator, in source order."""
    found = []
    for node in ast.walk(ast.parse(src)):
        if isinstance(node, ast.Compare):
            left = node.left
            for op, right in zip(node.ops, node.comparators):
                if type(op) in TOKEN:
                    at = find(src, spot(src, left.end_lineno, left.end_col_offset), spot(src, right.lineno, right.col_offset), TOKEN[type(op)])
                    found += [(at, TOKEN[type(op)], left.end_lineno)] * (at is not None)
                left = right
        elif isinstance(node, ast.BoolOp):
            word = "and" if isinstance(node.op, ast.And) else "or"
            for a, b in zip(node.values, node.values[1:]):
                at = find(src, spot(src, a.end_lineno, a.end_col_offset), spot(src, b.lineno, b.col_offset), word)
                found += [(at, word, a.end_lineno)] * (at is not None)
        elif isinstance(node, ast.Constant) and isinstance(node.value, bool):
            found.append((spot(src, node.lineno, node.col_offset), str(node.value), node.lineno))
    return sorted(set(found))


def run_capped(command: str, timeout: float, env: dict | None = None) -> int | None:
    """The command's exit code, or None when it ran past `timeout`. On a timeout the whole process group is killed
    (POSIX), not only the shell: a test runner left alive would keep reading a flipped file after it is put back."""
    posix = hasattr(os, "killpg")
    proc = subprocess.Popen(command, shell=True, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            start_new_session=posix)
    try:
        return proc.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, 9) if posix else proc.kill()
        except OSError:
            pass
        proc.wait()
        return None


def flip(path: Path, command: str, timeout: int = 600) -> tuple[list, int, str]:
    """(survivors as (line, from, to), flips tried, problem or "")."""
    original, stat = path.read_bytes(), path.stat()
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    def passes() -> bool:
        return run_capped(command, timeout, env) == 0
    found = sites(original)
    step = max(1, -(-len(found) // LIMIT))
    chosen, alive, problem = found[::step][:LIMIT], [], ""
    try:
        if not passes():
            return [], 0, "the test command fails before any change: fix it first"
        for number, (at, op, line) in enumerate(chosen, 1):
            path.write_bytes(original[:at] + SWAP[op].encode() + original[at + len(op):])
            os.utime(path, ns=(stat.st_atime_ns, stat.st_mtime_ns + number * 2_000_000_000))
            alive += [(line, op, SWAP[op])] * passes()
    finally:
        path.write_bytes(original)
        os.utime(path, ns=(stat.st_atime_ns, stat.st_mtime_ns))
    if path.read_bytes() != original:
        problem = "RESTORE FAILED: the file differs from the original"
    return alive, len(chosen), problem


def selftest() -> int:
    top = kit.sandbox()
    (top / "m.py").write_text("def f(a, b):\n    return a < b\n\n\ndef g(a):\n    if a == 3:\n        return True\n    return False\n",
                              encoding="utf-8")
    (top / "t.py").write_text("from m import f\nassert f(1, 2) and not f(2, 1) and not f(2, 2)\n", encoding="utf-8")
    before = (top / "m.py").read_bytes()
    old = os.getcwd()
    os.chdir(top)
    try:
        alive, tried, problem = flip(top / "m.py", f'"{sys.executable}" -S -B t.py')
        failing = flip(top / "m.py", f'"{sys.executable}" -c "raise SystemExit(1)"')
    finally:
        os.chdir(old)
    lines = {item[0] for item in alive}
    bad = ["file not restored"] * ((top / "m.py").read_bytes() != before or bool(problem))
    bad += ["tested < survived"] * (2 in lines)
    bad += ["untested logic not reported"] * (not {6, 7, 8} <= lines)
    bad += ["flips not counted"] * (tried != 4)
    bad += ["a failing baseline was not refused"] * (not failing[2] or failing[1] != 0)
    (top / "n.py").write_text("def h(a, b):\n    x = a <= b\n    y = a >= b\n    z = a > b\n    w = a < b\n"
                              "    return x, y, z, w\n\n\ndef k(a, b):\n    return a and b\n\n\ndef m(a, b):\n    return a or b\n",
                              encoding="utf-8")
    nsrc = (top / "n.py").read_bytes()
    got = [(op, line) for _, op, line in sites(nsrc)]
    bad += ["<=, >=, >, < or and/or sites not all found once"] * (sorted(got) != sorted(
        [("<=", 2), (">=", 3), (">", 4), ("<", 5), ("and", 10), ("or", 14)]))
    (top / "tn.py").write_text("from n import h, k, m\nassert h(1, 2) == (True, False, False, True)\n"
                               "assert h(2, 2) == (True, True, False, False)\nassert h(3, 2) == (False, True, True, False)\n"
                               "assert k(1, 0) == 0 and k(1, 2) == 2\n", encoding="utf-8")
    os.chdir(top)
    try:
        two = flip(top / "n.py", f'"{sys.executable}" -S -B tn.py')
        syn = (top / "s.py")
        syn.write_text("def f(:\n", encoding="utf-8")
        try:
            sites(syn.read_bytes())
            bad += ["a syntax error was not raised"]
        except SyntaxError:
            pass
        try:
            flip(syn, f'"{sys.executable}" -c "pass"')
            bad += ["flip accepted a file with a syntax error"]
        except SyntaxError:
            pass
        slow = flip(top / "n.py", f'"{sys.executable}" -S -B -c "import time; time.sleep(30)"', 1)
    finally:
        os.chdir(old)
    lines2 = {(item[0], item[1]) for item in two[0]}
    bad += ["<=/>=/>/< flips survived the tests"] * bool({(2, "<="), (3, ">="), (4, ">"), (5, "<"), (10, "and")} & lines2)
    bad += ["untested `or` did not survive"] * ((14, "or") not in lines2)
    bad += ["n.py not restored"] * (((top / "n.py").read_bytes() != nsrc) or bool(two[2]))
    bad += ["a hanging baseline was not refused"] * (not slow[2] or slow[1] != 0)
    bad += ["syntax-error file was altered"] * ((top / "s.py").read_bytes() != b"def f(:\n")
    return kit.report("MUTATE FLIP", bad)


def main() -> int:
    cut = sys.argv.index("--") if "--" in sys.argv else len(sys.argv)
    ask = argparse.ArgumentParser(description="flip operators one at a time; report the flips the tests miss")
    ask.add_argument("file")
    ask.add_argument("--timeout", type=int, default=600)
    got = ask.parse_args(sys.argv[1:cut])
    command = " ".join(sys.argv[cut + 1:])
    if not command or not Path(got.file).is_file():
        print("usage: mutate_flip.py <file.py> -- <test command>")
        return 2
    alive, tried, problem = flip(Path(got.file), command, got.timeout)
    if problem:
        print(problem)
        return 1
    print(f"{tried} flips tried in {got.file}; {len(alive)} survived (untested logic):")
    print("\n".join(f"  line {line}: {a} -> {b} still passes" for line, a, b in alive))
    return 0


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else sys.exit(main())
