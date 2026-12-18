"""Flips comparison and boolean operators in a Python file one at a time and reports which flips the tests miss.

    python -S -B .claude/hooks/mutate_flip.py <file.py> -- <test command>     [--timeout SECONDS]
    python -S -B .claude/hooks/mutate_flip.py <test_file.py> --asserts -- <test command>   flip only `==` in assert lines
    python mutate_flip.py --selftest

Operators: == <-> !=, < <-> >=, > <-> <=, and <-> or, True <-> False. For up to LIMIT of them (spread over the
file) the tool flips one, runs the test command from the current folder, and puts the file back. A flip the
command still passes is a SURVIVOR: logic the tests do not check; the report names its line. The file is restored
whatever happens (try/finally) and its bytes are compared at the end. The command must pass first. Run it on
one file and the narrowest test command: it runs once per flip.
Carries the assert-flip weak-assert finder (up to 5 asserts, `==` -> `!=`, a survivor is a weak assert; runs from the
current folder so sibling imports work) from proof.inverse (folded 2026-12-18).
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
sys.path[:0] = [str(HERE)]   # installed, then in GithubMaster
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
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


WARMRUN: list = []          # [GithubMaster's loadout/warmrun.py as a module, or None], loaded on first use


def warmrun():
    """warmrun.py beside this file (deep.check installs it into .claude/hooks/, 2026-12-14), else loadout/warmrun.py
    when this file sits in GithubMaster's loadout/, loaded by its path (no sys.path change); None without either,
    which runs every command plainly."""
    if not WARMRUN:
        WARMRUN.append(sys.modules.get("warmrun"))
        found = [p / "warmrun.py" for p in (HERE, *(p for p in HERE.parents if p.name == "loadout"))
                 if (p / "warmrun.py").is_file()][:1]
        if WARMRUN[0] is None and found:
            import importlib.util
            try:
                spec = importlib.util.spec_from_file_location("warmrun", found[0])
                WARMRUN[0] = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(WARMRUN[0])
                sys.modules["warmrun"] = WARMRUN[0]
            except Exception:
                WARMRUN[0] = None
    return WARMRUN[0]


def run_warm(command: str, timeout: float, env: dict | None, outs: tuple | None) -> tuple[bool, int | None]:
    """(taken, exit code or None past `timeout`): `python -m pytest ...` from warmrun's pytest server, forked from an
    interpreter that has imported pytest (2026-12-13: ~0.13 s less per run); (False, None) wherever only the shell
    command is sure to give the same result."""
    warm = warmrun()
    argv = warm.words(command) if warm else None
    if not argv:
        return False, None
    shell = warm.shell_env(env, os.getcwd(), argv[0])
    if not shell:
        return False, None
    null = open(os.devnull, "wb") if outs is None else None
    try:
        done = warm.shared("pytest").run(argv, env=shell, timeout=timeout, new_session=True, outs=outs or (null, null),
                                         warm_only=True)
    except subprocess.TimeoutExpired:
        return True, None
    finally:
        if null is not None:
            null.close()
    return (False, None) if done is None else (True, done.returncode)


def run_capped(command: str, timeout: float, env: dict | None = None, outs: tuple | None = None) -> int | None:
    """The command's exit code, or None when it ran past `timeout`. On a timeout the whole process group is killed
    (POSIX), not only the shell: a test runner left alive would keep reading a flipped file after it is put back.
    `outs`: two open files for stdout and stderr (deep.check keeps this run as twice.diff's first, 2026-12-13).
    A `python -m pytest ...` command runs warm where warmrun can (run_warm)."""
    taken, code = run_warm(command, timeout, env, outs)
    if taken:
        return code
    posix = hasattr(os, "killpg")
    out, err = outs or (subprocess.DEVNULL, subprocess.DEVNULL)
    proc = subprocess.Popen(command, shell=True, env=env, stdout=out, stderr=err, start_new_session=posix)
    try:
        return proc.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, 9) if posix else proc.kill()
        except OSError:
            pass
        proc.wait()
        return None


def flip(path: Path, command: str, timeout: int = 600, passed: bool = False, asserts: bool = False) -> tuple[list, int, str]:
    """(survivors as (line, from, to), flips tried, problem or ""). `passed`: the caller has just seen the command
    pass on this very file, so the baseline run is skipped (deep.check, 2026-12-13: one pytest run less per file).
    `asserts`: file is a test; flip only the `==` of its assert lines (a survivor is a weak assert). The command runs
    from the current folder, so a test that imports a sibling folder still finds it."""
    original, stat = path.read_bytes(), path.stat()
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    def passes() -> bool:
        return run_capped(command, timeout, env) == 0
    found = sites(original)
    if asserts:
        rows = original.decode("utf-8", "replace").splitlines()
        found = [x for x in found if x[1] == "==" and rows[x[2] - 1].lstrip().startswith("assert")]
    step = max(1, -(-len(found) // LIMIT))
    chosen, alive, problem = (found[:5] if asserts else found[::step][:LIMIT]), [], ""
    try:
        if not passed and not passes():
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
    (top / "m2.py").write_text("def h(a, b):\n    return a and b\n\n\ndef k(a, b):\n    return a or b\n", encoding="utf-8")
    both, count, _ = flip(top / "m2.py", f'"{sys.executable}" -S -B -c pass')
    bad += [f"and / or flips: {both} of {count}"] * (sorted(both) != [(2, "and", "or"), (6, "or", "and")] or count != 2)
    import time
    began = time.time()
    capped = run_capped(f'"{sys.executable}" -c "import time; time.sleep(30)"', 0.5)
    bad += [f"a command past its limit was not stopped: {capped} after {time.time() - began:.0f}s"] * (capped is not None or time.time() - began > 15)
    bad += ["a passing command's exit code was lost"] * (run_capped(f'"{sys.executable}" -c pass', 30) != 0)
    me = [sys.executable, "-S", "-B", str(Path(__file__).resolve())]

    def cli(*words):
        return subprocess.run([*me, *words], cwd=top, capture_output=True, text=True, timeout=300)
    said = cli("m.py", "--", sys.executable, "-S", "-B", "t.py")
    bad += [f"cli on m.py: {said.returncode} {said.stdout[-200:]!r}"] * (
        said.returncode != 0 or not said.stdout.startswith("4 flips tried in m.py; 3 survived (untested logic):\n")
        or any(f"line {n}:" not in said.stdout for n in (6, 7, 8)))
    bad += ["cli put m.py back wrong"] * ((top / "m.py").read_bytes() != before)
    (top / "no.py").write_text("raise SystemExit(1)\n", encoding="utf-8")
    broken = cli("m.py", "--", sys.executable, "-S", "-B", "no.py")
    bad += [f"cli on a failing baseline: {broken.returncode} {broken.stdout!r}"] * (broken.returncode != 1 or "fails before any change" not in broken.stdout)
    for words in (("m.py",), ("m.py", "--"), ("nofile.py", "--", "echo", "x")):
        gave = cli(*words)
        bad += [f"{words}: not exit 2 with a usage line"] * (gave.returncode != 2 or "usage: mutate_flip.py" not in gave.stdout)
    home = HERE / "install.py"       # in GithubMaster: install copies the tool and hookkit
    if home.is_file():
        import tempfile
        repo = Path(tempfile.mkdtemp())
        subprocess.run([sys.executable, "-B", str(home), str(repo)], capture_output=True, timeout=60)
        bad += [f"install did not place {n}" for n in ("mutate_flip.py", "hookkit.py") if not (repo / ".claude" / "hooks" / n).is_file()]
    return kit.report("MUTATE FLIP", bad)


def main() -> int:
    cut = sys.argv.index("--") if "--" in sys.argv else len(sys.argv)
    ask = argparse.ArgumentParser(description="flip operators one at a time; report the flips the tests miss")
    ask.add_argument("file")
    ask.add_argument("--timeout", type=int, default=600)
    ask.add_argument("--asserts", action="store_true")
    got = ask.parse_args(sys.argv[1:cut])
    command = " ".join(sys.argv[cut + 1:])
    if not command or not Path(got.file).is_file():
        print("usage: mutate_flip.py <file.py> -- <test command>")
        return 2
    alive, tried, problem = flip(Path(got.file), command, got.timeout, asserts=got.asserts)
    if problem:
        print(problem)
        return 1
    print(f"{tried} flips tried in {got.file}; {len(alive)} survived (" + ("weak asserts" if got.asserts else "untested logic") + "):")
    print("\n".join(f"  line {line}: {a} -> {b} still passes" for line, a, b in alive))
    return 0


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else sys.exit(main())
