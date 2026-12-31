"""mutants - does a piece's selftest fail when the piece is wrong? Plants one small bug at a time in a throwaway copy
of a piece, runs the piece's own selftest on each copy, and lists every bug the selftest still passes. Such a bug
is a SURVIVOR: a wrong piece the selftest does not see. It says what survived, and claims nothing more: a survivor
can be an equivalent mutant (the same behaviour), which only a person can judge.

    python -B workshop/bench/mutantsGHM.py <piece folder, file, or name>     # e.g. lift.decider
        [--sample N] [--seed S] [--json FILE]     # N=0 tries every site; default N=25
    python -B workshop/bench/mutantsGHM.py --all [--sample 25] [--seed 1] [--budget SECONDS] [--jobs 4] [--json FILE]
                                                  # every piece that has a selftest; one table
    python -B workshop/bench/mutantsGHM.py --changed [--base REF] [--sample 25]
                                                  # only the lines you changed since REF (default: where your branch left
                                                  # origin/master), committed or not: which of them could be wrong with
                                                  # every selftest still green? exit 1 when any could
    python -B workshop/bench/mutantsGHM.py --selftest

Mutants (ast finds each site; the source text is changed at the site's own position, so the rest of the file is
byte-identical):
    cmp      a comparison flipped:  < <=   > >=   == !=
    not      a `not` dropped
    num      an int or float literal changed by one
    andor    `and` swapped with `or` (one per operator)
    retnone  a `return` value replaced by None
    cond     an if / elif / while / ternary test forced to True, and to False
    stmt     a simple statement (assign, augmented, annotated with a value, expression, return, assert, raise)
             replaced by `pass`
Two more kinds, for guards only (guard_sites; vaccineGHM.py --immune plants them and judges by its payloads, not by
a selftest; --all never plants them):
    regex    a pattern narrowed by one top-level alternative dropped, or widened to "" (matches everything)
    refuse   exit(2) made exit(0), a "deny" / "ask" / "block" literal made "allow"
Not planted: docstrings and bare string statements, the `if __name__ == "__main__"` block, any function named
selftest (in any file), annotations, and f-strings. A mutant that does not compile is dropped and another drawn.

Runs: each piece's selftest files (every .py with `def selftest(`) are run as `python -B <file> --selftest` in the
copy. A mutant is CAUGHT when any of them exits non-zero (a timeout counts as caught and is counted apart). The
copy holds the piece, `loadout/settings_merge.py` and the pieces the piece names by string (found with
settings_merge.find_piece). Nothing in the repo is written. A piece whose selftest fails before any mutant is
planted is reported as BASELINE FAILS, with no score. A selftest over 60 seconds is SKIPPED. Then the CANARY: a
comment added to every file of the piece, nothing else. A selftest that fails on it checks bytes (a hash, a copy
compared) or is flaky, so its catches say nothing: CANARY FAILS, no score (2026-12-14: a hash-only selftest scored
8 of 8 before). Each share is printed with its 95% Wilson interval: 2 caught of 3 is 21%-94%.

Why: three reviews of new pieces found bugs by reading that their selftests missed (ticket 19, "Corrections").
A selftest that passes proves nothing until a planted bug makes it fail. Standard library only, and
settings_merge.find_piece for a name.

Cost: a piece costs one selftest run per mutant (0.1 to 5 seconds each here). `--all` with the default sample is
about 25 runs a piece; four workers run pieces side by side, and `--budget` ends the run early and says which
pieces were cut.

Measured: see the ticket 29 table. Not measured: what a survivor means (equivalent or a real hole), and whether
the planted bugs are the kind that happen. Parallel pieces share the machine's temp folder, so a selftest that
writes a fixed file there could fail or pass by accident; a surprising score is rerun with --jobs 1.
"""

from __future__ import annotations

import argparse
import ast
import contextlib
import hashlib
import io
import json
import os
import random
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOADOUT = HERE.parents[1] / "loadout"            # GithubMaster/workshop/bench -> GithubMaster/loadout
sys.path.insert(0, str(LOADOUT))
import settings_merge  # noqa: E402  (find_piece: a piece by its name, at any depth)

CUT = 60                                          # a selftest over this many seconds is skipped
ENV = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}   # as benchGHM runs them
CMP = {ast.Lt: "<", ast.LtE: "<=", ast.Gt: ">", ast.GtE: ">=", ast.Eq: "==", ast.NotEq: "!="}
FLIP = {"<": "<=", "<=": "<", ">": ">=", ">=": ">", "==": "!=", "!=": "=="}
OPTEXT = re.compile(r"<=|>=|==|!=|<|>")
JOIN = re.compile(r"\b(?:and|or)\b")
NOT = re.compile(r"not[ \t]*")
SIMPLE = (ast.Assign, ast.AugAssign, ast.AnnAssign, ast.Expr, ast.Return, ast.Assert, ast.Raise)
KINDS = ("cmp", "not", "num", "andor", "retnone", "cond", "stmt")
CANARY = "# mutantsGHM canary: a comment, no behaviour\n"


def is_main_guard(node: ast.If) -> bool:
    test = node.test
    return isinstance(test, ast.Compare) and isinstance(test.left, ast.Name) and test.left.id == "__name__"


class Sites(ast.NodeVisitor):
    """Every site one file offers, as (start, end, kind, replacement) character offsets into the text."""

    def __init__(self, text: str):
        self.text = text
        self.lines = re.findall(r"[^\r\n]*(?:\r\n|\r|\n)|[^\r\n]+\Z", text)   # the line ends ast counts
        self.starts = [0]
        for line in self.lines:
            self.starts.append(self.starts[-1] + len(line))
        self.found: list[tuple[int, int, str, str]] = []

    def at(self, line: int, col: int) -> int:
        """An ast position (line, column in UTF-8 bytes) as a character offset."""
        return self.starts[line - 1] + len(self.lines[line - 1].encode("utf-8")[:col].decode("utf-8", "ignore"))

    def span(self, node: ast.AST, kind: str, repl: str) -> None:
        self.found.append((self.at(node.lineno, node.col_offset), self.at(node.end_lineno, node.end_col_offset), kind, repl))

    def cond(self, test: ast.expr) -> None:
        if not isinstance(test, ast.Constant):
            self.span(test, "cond", "True")
            self.span(test, "cond", "False")

    def visit(self, node):
        if isinstance(node, SIMPLE) and not (isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant)):
            if not (isinstance(node, ast.AnnAssign) and node.value is None):
                self.span(node, "stmt", "pass")
        return super().visit(node)

    def visit_FunctionDef(self, node):
        if node.name == "selftest":
            return
        for child in [*node.decorator_list, *node.args.defaults, *(d for d in node.args.kw_defaults if d), *node.body]:
            self.visit(child)

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_ClassDef(self, node):
        for child in [*node.decorator_list, *node.body]:
            self.visit(child)

    def visit_AnnAssign(self, node):
        self.visit(node.target)
        if node.value is not None:
            self.visit(node.value)

    def visit_If(self, node):
        if is_main_guard(node):
            return
        self.cond(node.test)
        self.generic_visit(node)

    def visit_While(self, node):
        self.cond(node.test)
        self.generic_visit(node)

    def visit_IfExp(self, node):
        self.cond(node.test)
        self.generic_visit(node)

    def visit_JoinedStr(self, node):
        return

    def visit_Constant(self, node):
        if type(node.value) in (int, float):              # bool is not planted
            self.span(node, "num", repr(node.value + 1))

    def visit_Compare(self, node):
        left = node.left
        for op, right in zip(node.ops, node.comparators):
            if type(op) in CMP:
                a = self.at(left.end_lineno, left.end_col_offset)
                b = self.at(right.lineno, right.col_offset)
                m = OPTEXT.search(self.text, a, b)        # the gap holds only this operator and parentheses
                if m:
                    self.found.append((m.start(), m.end(), "cmp", FLIP[m.group()]))
            left = right
        self.generic_visit(node)

    def visit_BoolOp(self, node):
        for left, right in zip(node.values, node.values[1:]):
            m = JOIN.search(self.text, self.at(left.end_lineno, left.end_col_offset), self.at(right.lineno, right.col_offset))
            if m:
                self.found.append((m.start(), m.end(), "andor", "or" if m.group() == "and" else "and"))
        self.generic_visit(node)

    def visit_UnaryOp(self, node):
        if isinstance(node.op, ast.Not):
            a = self.at(node.lineno, node.col_offset)
            m = NOT.match(self.text, a)
            if m:
                self.found.append((a, m.end(), "not", ""))
        self.generic_visit(node)

    def visit_Return(self, node):
        if node.value is not None and not (isinstance(node.value, ast.Constant) and node.value.value is None):
            self.span(node.value, "retnone", "None")
        self.generic_visit(node)

    def visit_arg(self, node):
        return                                            # annotations are not planted


def sites_of(text: str) -> list[tuple[int, int, str, str]]:
    walker = Sites(text)
    walker.visit(ast.parse(text))
    return sorted(set(walker.found))


RE_CALLS = {"compile", "search", "match", "fullmatch", "findall", "finditer", "sub", "subn", "split"}
RE_SHAPE = re.compile(r"\\[bsdwSDWB]|\(\?|\[\^?[^\]]+\]|[^\\]\|")


def top_alternatives(pattern: str) -> list[str]:
    """A regex cut at its top-level `|` (not inside (), [] or after a backslash)."""
    parts, depth, klass, i, start = [], 0, False, 0, 0
    while i < len(pattern):
        c = pattern[i]
        if c == "\\":
            i += 2
            continue
        if klass:
            klass = c != "]"
        elif c == "[":
            klass = True
        elif c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
        elif c == "|" and depth == 0:
            parts.append(pattern[start:i])
            start = i + 1
        i += 1
    return parts + [pattern[start:]]


def guard_sites(text: str, most: int = 6) -> list[tuple[int, int, str, str]]:
    """The mutants a guard's refusal hangs on, beside sites_of's (used by vaccineGHM --immune; not in KINDS, so --all
    is unchanged). `regex`: a pattern (a str literal given to re.* or shaped like one, and compiling) narrowed by one
    top-level alternative dropped (up to `most` a pattern), and widened to "" (matches everything). `refuse`: an
    exit(2) made exit(0), and a "deny", "ask" or "block" literal made "allow". selftest() bodies and docstrings skipped."""
    tree, walker = ast.parse(text), Sites(text)
    skip = [(walker.at(n.lineno, n.col_offset), walker.at(n.end_lineno, n.end_col_offset)) for n in ast.walk(tree)
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == "selftest"]
    docs = {id(n.value) for n in ast.walk(tree) if isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant)}
    given = {id(n.args[0]) for n in ast.walk(tree) if isinstance(n, ast.Call) and n.args and isinstance(n.func, ast.Attribute)
             and n.func.attr in RE_CALLS and isinstance(n.func.value, ast.Name) and n.func.value.id == "re"}
    fstr = {id(v) for n in ast.walk(tree) if isinstance(n, ast.JoinedStr) for v in n.values}
    for n in ast.walk(tree):
        if isinstance(n, ast.Call) and isinstance(n.func, (ast.Name, ast.Attribute)) and len(n.args) == 1 \
                and (getattr(n.func, "id", None) or getattr(n.func, "attr", None)) == "exit" \
                and isinstance(n.args[0], ast.Constant) and n.args[0].value == 2:
            walker.span(n.args[0], "refuse", "0")
        if not isinstance(n, ast.Constant) or not isinstance(n.value, str) or id(n) in docs or id(n) in fstr:
            continue
        if n.value in ("deny", "ask", "block"):
            walker.span(n, "refuse", '"allow"')
            continue
        if id(n) not in given and not RE_SHAPE.search(n.value):
            continue
        try:
            re.compile(n.value)
        except (re.error, RecursionError):
            continue
        alts = top_alternatives(n.value)
        for k in range(min(len(alts), most) if len(alts) > 1 else 0):
            walker.span(n, "regex", repr("|".join(alts[:k] + alts[k + 1:])))
        walker.span(n, "regex", '""')
    return sorted({s for s in walker.found if not any(a <= s[0] < b for a, b in skip)})


def unit_of(path: Path) -> Path:
    """The unit a file belongs to: a top-level tool is its own unit; any other file, its folder (the piece)."""
    return path if path.parent == LOADOUT else path.parent


def rel_of(path: Path) -> str:
    try:
        return path.relative_to(LOADOUT).as_posix()
    except ValueError:
        return path.name


def py_files(unit: Path) -> list[Path]:
    files = [unit] if unit.is_file() else sorted(unit.rglob("*.py"))
    return [p for p in files if "__pycache__" not in p.parts]


def has_selftest(path: Path) -> bool:
    return "def selftest(" in path.read_text(encoding="utf-8", errors="replace")


def stage(unit: Path, root: Path) -> list[Path]:
    """Copy into root (a `loadout` folder) what a unit's selftest needs; returns the copy of the unit, first. A unit
    under loadout/ gets all of loadout/ (about 4 MB): pieces read the files beside them (stacks, presets, the
    settings_merge library), and a copy of the piece alone fails for those. Only the unit's files are ever planted.
    A tool elsewhere in GithubMaster gets loadout/ and the files of its own folder. Anything else (the selftest's own
    fixture) is copied alone, with settings_merge."""
    if unit.resolve().is_relative_to(LOADOUT.resolve()):
        shutil.copytree(LOADOUT, root, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"), dirs_exist_ok=True)
        for beside in ("CONTRACT.md", "README.md"):       # `ghm`, the tool everything goes through, reads its own contract:
            if (LOADOUT.parent / beside).is_file():       # its selftest failed in every copy, so it was never examined (2026-12-26)
                shutil.copy2(LOADOUT.parent / beside, root.parent / beside)
        return [root / rel_of(unit)]
    top = LOADOUT.parent.resolve()
    if unit.is_file() and unit.resolve().is_relative_to(top):     # a workshop tool: it finds loadout/ and the tools beside it
        shutil.copytree(LOADOUT, root, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"), dirs_exist_ok=True)
        folder = root.parent / unit.resolve().parent.relative_to(top)
        folder.mkdir(parents=True, exist_ok=True)
        for path in unit.parent.iterdir():
            if path.is_file():
                shutil.copy2(path, folder / path.name)
        return [folder / unit.name]
    shutil.copy2(LOADOUT / "settings_merge.py", root / "settings_merge.py")
    dest = root / rel_of(unit)
    if unit.is_file():
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(unit, dest)
    else:
        shutil.copytree(unit, dest, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"), dirs_exist_ok=True)
    return [dest]


def run_selftest(files: list[Path], timeout: float) -> tuple[str, float, str]:
    """Run each selftest file. Returns (pass | fail | timeout, seconds, the last line of its error output)."""
    began, why = time.time(), ""
    for path in files:
        proc = subprocess.Popen([sys.executable, "-B", str(path), "--selftest"], cwd=str(path.parent), stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace", env=ENV,
                                start_new_session=True)               # its own process group: stop() ends all of it
        try:
            _, said = proc.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            stop(proc)
            return "timeout", time.time() - began, f"{path.name} ran past {timeout:.0f} s"
        if proc.returncode:
            why = f"{path.name} exit {proc.returncode}: " + (said.strip().splitlines() or ["no output"])[-1][:120]
            return "fail", time.time() - began, why
    return "pass", time.time() - began, why


def stop(proc: subprocess.Popen) -> None:
    """End a selftest that ran past its limit, with every process it started. A planted bug can make a selftest's
    own child loop for ever (an installer's selftest runs the installed script, which runs another); ending only
    the selftest left that child at full speed. Found 2026-12-04: four such children, 90 minutes old, on 4 CPUs."""
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True)
        else:
            os.killpg(proc.pid, signal.SIGKILL)
    except OSError:
        pass
    proc.kill()
    try:
        proc.communicate(timeout=10)
    except subprocess.TimeoutExpired:
        pass


def shown(text: str, limit: int = 60) -> str:
    first = text.split("\n")[0].strip()
    return (first[:limit] + "...") if len(first) > limit else first


def lines_since(repo: Path, base: str = "") -> dict[Path, set[int]]:
    """Each .py file changed since base, and the numbers of its new or changed lines as it is now. An untracked file is
    new whole."""
    def git(*words):
        return subprocess.run(["git", "-C", str(repo), "-c", "core.quotePath=false", *words], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
    base = base or git("merge-base", "HEAD", "origin/master").strip() or "HEAD"
    out, path = {}, None
    for line in git("diff", "-U0", "--no-color", "--no-ext-diff", "--no-prefix", base, "--", "*.py").splitlines():
        if line.startswith("+++ "):
            path = None if line == "+++ /dev/null" else repo / line[4:].rstrip("\t")
        elif line.startswith("@@ ") and path:
            first, _, many = re.search(r"\+(\d+)(,(\d+))?", line).groups()
            out.setdefault(path, set()).update(range(int(first), int(first) + int(many if many is not None else 1)))
    for name in git("ls-files", "--others", "--exclude-standard", "--", "*.py").splitlines():
        out[repo / name] = set(range(1, len((repo / name).read_text(encoding="utf-8", errors="replace").splitlines()) + 1))
    return {p: lines for p, lines in out.items() if lines and p.is_file()}


def score(unit: Path, sample: int, seed: int, deadline: float | None = None, only: dict[Path, set[int]] | None = None) -> dict:
    """Plant mutants in a copy of one unit and run its selftests on each; with `only`, just on those lines of its files.
    See the docstring."""
    name = rel_of(unit)
    result = {"piece": name, "status": "scored", "tried": 0, "caught": 0, "timeouts": 0, "invalid": 0, "sites": 0,
              "partial": False, "base_secs": 0.0, "survivors": [], "mutants": []}
    tmp = Path(tempfile.mkdtemp(prefix="mutants-"))
    try:
        root = tmp / "loadout"
        root.mkdir()
        copies = stage(unit, root)
        mine = copies[0]
        own = [p for p in py_files(unit)]
        copy_of = {p: (mine / p.relative_to(unit)) if unit.is_dir() else mine for p in own}
        defs = [copy_of[p] for p in own if has_selftest(p)]
        if not defs:
            return {**result, "status": "no selftest"}
        status, secs, why = run_selftest(defs, timeout=120)
        result["base_secs"] = round(secs, 2)
        if status == "timeout" or secs > CUT:
            return {**result, "status": f"skipped: selftest over {CUT} s"}
        if status != "pass":
            return {**result, "status": "baseline fails in the copy: " + why}
        texts = {copy_of[p]: p.read_text(encoding="utf-8", errors="strict") for p in own}
        # The canary: a comment added to every file of the piece, nothing else. A selftest that fails on it checks the
        # piece's bytes (a hash, a copy compared) or is flaky, so every mutant it "catches" says nothing.
        for path, text in texts.items():
            path.write_text(text + ("" if text.endswith("\n") else "\n") + CANARY, encoding="utf-8", newline="")
        verdict, _, why = run_selftest(defs, timeout=min(CUT, max(10.0, 4 * secs + 2)))
        for path, text in texts.items():
            path.write_text(text, encoding="utf-8", newline="")
        if verdict != "pass":
            return {**result, "status": f"canary fails: the selftest fails when only a comment is added ({why or verdict}); no score"}
        result["canary"] = "pass"
        pool = []
        for path in sorted(texts, key=lambda q: q.as_posix()):
            lines = None if only is None else {n for p, ns in only.items() if copy_of.get(p) == path for n in ns}
            for a, b, kind, repl in sites_of(texts[path]):
                if lines is None or texts[path].count("\n", 0, a) + 1 in lines:
                    pool.append((path, a, b, kind, repl))
        result["sites"] = len(pool)
        order = random.Random(f"{seed}/{name}").sample(pool, len(pool))   # the same seed gives the same draw
        chosen = []
        for path, a, b, kind, repl in order:
            if sample and len(chosen) >= sample:
                break
            new = texts[path][:a] + repl + texts[path][b:]
            try:
                ast.parse(new)
            except SyntaxError:
                result["invalid"] += 1
                continue
            chosen.append((path, a, b, kind, repl, new))
        limit = min(CUT, max(10.0, 4 * secs + 2))
        for path, a, b, kind, repl, new in chosen:
            if deadline is not None and time.time() > deadline:
                result["partial"] = True
                break
            original = texts[path]
            path.write_text(new, encoding="utf-8", newline="")
            verdict, took, _ = run_selftest(defs, timeout=limit)
            path.write_text(original, encoding="utf-8", newline="")
            caught = verdict != "pass"
            line = original.count("\n", 0, a) + 1
            where = (("loadout/" if unit.is_dir() or unit.parent == LOADOUT else "") + path.relative_to(root).as_posix()
                     if path.is_relative_to(root) else path.relative_to(root.parent).as_posix())
            mutant = {"file": where, "line": line, "kind": kind, "orig": shown(original[a:b]) or "(nothing)",
                      "mutant": shown(repl) if repl else "(deleted)", "before": original.split("\n")[line - 1].rstrip("\r"),
                      "after": new.split("\n")[line - 1].rstrip("\r"), "verdict": verdict, "caught": caught,
                      "secs": round(took, 2)}
            result["mutants"].append(mutant)
            result["tried"] += 1
            result["caught"] += caught
            result["timeouts"] += verdict == "timeout"
            if not caught:
                result["survivors"].append(mutant)
        result["share"] = round(result["caught"] / result["tried"], 3) if result["tried"] else None
        return result
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def wilson(caught: int, tried: int) -> tuple[float, float]:
    """The 95% Wilson interval of a caught share: what `caught of tried` says about the share of ALL sites. A sample of
    3 caught 2 is (0.21, 0.94), so a weakest-link table on 3 mutants a piece ranks guesses, not grades."""
    if not tried:
        return 0.0, 1.0
    z, p = 1.96, caught / tried
    mid, half = p + z * z / (2 * tried), z * ((p * (1 - p) + z * z / (4 * tried)) / tried) ** 0.5
    lo, hi = (mid - half) / (1 + z * z / tried), (mid + half) / (1 + z * z / tried)
    return max(0.0, lo), (1.0 if caught == tried else min(1.0, hi))


def units_with_selftest(root: Path = LOADOUT) -> list[Path]:
    found = {unit_of(p) for p in root.rglob("*.py") if "__pycache__" not in p.parts and has_selftest(p)}
    return sorted(found, key=rel_of)


def resolve(arg: str) -> Path:
    path = Path(arg)
    if path.exists():
        path = path.resolve()
        return path if path.is_dir() else unit_of(path)
    return settings_merge.find_piece(arg)


def report(res: dict) -> None:
    print(f"piece: {res['piece']}  ({res['status']}; selftest {res['base_secs']} s)")
    if res["status"] != "scored":
        return
    share = "n/a" if res["share"] is None else "{:.0%}, 95% {:.0%}-{:.0%}".format(res["share"], *wilson(res["caught"], res["tried"]))
    print(f"sites: {res['sites']}   tried: {res['tried']}   caught: {res['caught']} ({share}; "
          f"timeouts counted caught: {res['timeouts']})   dropped as not compiling: {res['invalid']}"
          + ("   BUDGET: partial" if res["partial"] else ""))
    if not res["survivors"]:
        print(f"no survivors among the {res['tried']} of {res['sites']} sites tried" + ("" if res["tried"] + res["invalid"] >= res["sites"] and not res["partial"] else ' (a sample: the rest are untested, not clean)'))
    for s in res["survivors"]:
        print(f"  SURVIVED {s['file']}:{s['line']}  {s['kind']}  {s['orig']!r} -> {s['mutant']!r}")
        print(f"      before: {s['before'].strip()}")
        print(f"      after:  {s['after'].strip()}")


def table(results: list[dict]) -> None:
    scored = [r for r in results if r["status"] == "scored"]
    print(f"{'piece':52} {'tried':>5} {'caught':>6} {'share':>6} {'95%':>7} {'surv':>4}  status")
    for r in sorted(results, key=lambda r: r["piece"]):
        share = "" if r.get("share") is None else "{:.0%}".format(r["share"])
        band = "" if r.get("share") is None else "{:.0f}-{:.0f}".format(*(100 * x for x in wilson(r["caught"], r["tried"])))
        print(f"{r['piece']:52} {r['tried']:>5} {r['caught']:>6} {share:>6} {band:>7} {len(r['survivors']):>4}  "
              f"{'' if r['status'] == 'scored' else r['status']}")
    tried = sum(r["tried"] for r in scored)
    caught = sum(r["caught"] for r in scored)
    if tried:
        print(f"\n{len(scored)} pieces scored, {tried} mutants, {caught} caught ({caught / tried:.0%} pooled)")
    else:
        print("\nnothing scored")


def score_every_piece(sample: int, seed: int, budget: float, jobs: int) -> list[dict]:
    units = units_with_selftest()
    deadline = time.time() + budget

    def one(unit: Path) -> dict:
        if time.time() > deadline:
            return {"piece": rel_of(unit), "status": "not run: budget used up", "tried": 0, "caught": 0,
                    "survivors": [], "mutants": []}
        try:
            return score(unit, sample, seed, deadline)
        except Exception as err:                          # one broken piece is a row, not the end of the run
            return {"piece": rel_of(unit), "status": f"error: {type(err).__name__}: {err}", "tried": 0, "caught": 0,
                    "survivors": [], "mutants": []}

    with ThreadPoolExecutor(jobs) as pool:
        return list(pool.map(one, units))


# --- the tool's own selftest -------------------------------------------------------------------------------------
# The made-up piece. good() is checked on every branch by selftest(); loose() is never called, so every mutant in it
# must survive. selftest() itself is never planted.
FIXTURE = '''"""A made-up piece for mutantsGHM's selftest: good() is checked, loose() is never called."""
import sys


def good(x, y):
    if x < y:
        return y - x
    if not y:
        return 0
    return x * 2 + 1 if x > 0 else -y


def loose(x):
    if x == 0 and x != 1:
        return "zero"
    return "big" if x > 10 or x < -10 else "small"


def selftest() -> int:
    cases = [((1, 2), 1), ((3, 3), 7), ((5, 0), 0), ((0, -3), 3), ((3, 2), 7),
             ((-1, -2), 2), ((2, 5), 3), ((4, 4), 9), ((1, -1), 3)]
    bad = [args for args, want in cases if good(*args) != want]
    return 1 if bad else 0


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(selftest())
'''


# A two-file piece: hook.py has no selftest, install.py has the only one and checks both files.
TWO_HOOK = '''"""Made-up hook file: no selftest of its own."""


def wire(a):
    return a + 1 if a > 0 else 0
'''
TWO_INSTALL = '''"""Made-up install file: its selftest checks place() and hook.wire()."""
import sys

import hook


def place(a):
    return a * 2 if a > 0 else -1


def selftest() -> int:
    ok = place(3) == 6 and place(1) == 2 and place(0) == -1 and place(-2) == -1 and hook.wire(3) == 4 and hook.wire(1) == 2 and hook.wire(0) == 0 and hook.wire(-1) == 0
    return 0 if ok else 1


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(selftest())
'''


# A piece whose selftest only checks the bytes of logic.py (GOLD is its sha256): every mutant fails it.
FROZEN_INSTALL = '''"""Made-up install file: its selftest compares logic.py's bytes to a hash, and tests nothing."""
import hashlib
import sys
from pathlib import Path


def selftest() -> int:
    data = (Path(__file__).parent / "logic.py").read_bytes()
    return 0 if hashlib.sha256(data).hexdigest() == "GOLD" else 1


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(selftest())
'''


def selftest() -> int:
    problems = []
    tmp = Path(tempfile.mkdtemp(prefix="mutants-selftest-"))
    try:
        piece = tmp / "fixpiece"
        piece.mkdir()
        (piece / "install.py").write_text(FIXTURE, encoding="utf-8", newline="\n")
        spans = {n.name: (n.lineno, n.end_lineno) for n in ast.walk(ast.parse(FIXTURE)) if isinstance(n, ast.FunctionDef)}
        inside = lambda line, name: spans[name][0] <= line <= spans[name][1]   # noqa: E731
        res = score(piece, sample=0, seed=1)
        if res["status"] != "scored":
            problems.append(f"fixture not scored: {res['status']}")
        else:
            good_m = [m for m in res["mutants"] if inside(m["line"], "good")]
            loose_m = [m for m in res["mutants"] if inside(m["line"], "loose")]
            other = [m for m in res["mutants"] if not inside(m["line"], "good") and not inside(m["line"], "loose")]
            if other:
                problems.append(f"mutants outside good and loose: {other[:2]}")
            if not good_m or not loose_m:
                problems.append(f"too few mutants: good {len(good_m)}, loose {len(loose_m)}")
            missed = [m for m in good_m if not m["caught"]]
            if missed:
                problems.append(f"good() survived {len(missed)}: {missed[:3]}")
            if any(m["caught"] for m in loose_m):
                problems.append("a mutant of loose() was caught, but no test calls loose()")
            if len(res["survivors"]) != len(loose_m):
                problems.append("the survivors are not exactly the loose() mutants")
            if {m["kind"] for m in res["mutants"]} != set(KINDS):
                problems.append(f"kinds planted: {sorted({m['kind'] for m in res['mutants']})}")
            if any(m["line"] >= spans["selftest"][0] and m["line"] <= spans["selftest"][1] for m in res["mutants"]):
                problems.append("a mutant landed inside selftest()")
            for m in res["mutants"]:
                if m["kind"] == "cmp" and m["orig"] not in CMP.values() and m["orig"] not in FLIP:
                    problems.append(f"cmp site text {m['orig']!r}")
        five = [(m["file"], m["line"], m["kind"], m["mutant"]) for m in score(piece, sample=5, seed=3)["mutants"]]
        again = [(m["file"], m["line"], m["kind"], m["mutant"]) for m in score(piece, sample=5, seed=3)["mutants"]]
        if len(five) != 5 or five != again:
            problems.append("a sample of 5 is not the same twice for one seed")
        if (piece / "install.py").read_text(encoding="utf-8") != FIXTURE:
            problems.append("the fixture file was changed")
        hang, beat = tmp / "hang.py", tmp / "beat.txt"       # a selftest whose own child never ends: both are stopped
        hang.write_text("import subprocess, sys, time\nfrom pathlib import Path\nbeat = Path(__file__).with_name('beat.txt')\n"
                        "if '--child' in sys.argv:\n    while True:\n        with beat.open('a') as f:\n            f.write('.')\n"
                        "        time.sleep(0.05)\nsubprocess.Popen([sys.executable, __file__, '--child'])\ntime.sleep(600)\n",
                        encoding="utf-8", newline="\n")
        status = run_selftest([hang], timeout=4)[0]
        size = beat.stat().st_size if beat.is_file() else 0
        time.sleep(0.6)
        if status != "timeout" or not size or beat.stat().st_size != size:
            problems.append(f"a selftest past its limit ({status}) was not ended together with the child it started "
                            f"(the child wrote {size} then {beat.stat().st_size if beat.is_file() else 0} beats)")
        # A mutant in file F is judged by every selftest of the piece: here only install.py has one, hook.py has none,
        # so a mutant in install.py's place() and one in hook.py's wire() must both be caught by install.py's selftest.
        two = tmp / "twofiles"
        two.mkdir()
        (two / "hook.py").write_text(TWO_HOOK, encoding="utf-8", newline="\n")
        (two / "install.py").write_text(TWO_INSTALL, encoding="utf-8", newline="\n")
        res2 = score(two, sample=0, seed=1)
        if res2["status"] != "scored":
            problems.append(f"two-file piece not scored: {res2['status']}")
        else:
            for name in ("install.py", "hook.py"):
                ms = [m for m in res2["mutants"] if m["file"].endswith("/" + name) or m["file"] == name]
                if not ms or not all(m["caught"] for m in ms):
                    problems.append(f"{name} mutants not all caught by the piece's selftest: {len(ms)} planted, "
                                    f"{sum(not m['caught'] for m in ms)} survived")
        # A selftest that checks the piece's bytes, not its behaviour, "catches" every mutant. The canary (a comment
        # added, nothing else) must fail it, and the piece gets no score (2026-12-14, Goodhart audit of this tool).
        frozen = tmp / "frozen"
        frozen.mkdir()
        (frozen / "logic.py").write_text(TWO_HOOK, encoding="utf-8", newline="\n")
        gold = hashlib.sha256(TWO_HOOK.encode("utf-8")).hexdigest()
        (frozen / "install.py").write_text(FROZEN_INSTALL.replace("GOLD", gold), encoding="utf-8", newline="\n")
        res3 = score(frozen, sample=0, seed=1)
        if not res3["status"].startswith("canary"):
            problems.append(f"a selftest that only hashes the file was scored: {res3['status']}, "
                            f"{res3['caught']} of {res3['tried']} caught")
        if res.get("canary") != "pass":
            problems.append(f"the fixture's canary did not pass: {res.get('canary')}")
        # The caught share of a few mutants is a guess: its 95% interval is printed beside it.
        lo, hi = wilson(2, 3)
        if not (0.15 < lo < 0.25 and 0.9 < hi < 0.97) or wilson(0, 0) != (0.0, 1.0) or wilson(25, 25)[1] != 1.0:
            problems.append(f"wilson(2, 3) = {(lo, hi)}, want about (0.21, 0.94)")
        # guard_sites: the refusal and regex mutants vaccineGHM --immune plants in a guard.
        guard = ('import re, sys\nBAD = re.compile(r"rm\\s+-rf|curl[^|]*\\|\\s*sh|push --force")\n'
                 'def decide(cmd):\n    """A docstring with a|b in it."""\n    return "deny" if BAD.search(cmd) else "allow"\n'
                 'def selftest():\n    return "block"\nif BAD.search(sys.argv[-1]):\n    sys.exit(2)\n')
        got = guard_sites(guard)
        kinds = sorted((k, r) for _, _, k, r in got)
        want = sorted([("regex", repr(r"curl[^|]*\|\s*sh|push --force")), ("regex", repr(r"rm\s+-rf|push --force")),
                       ("regex", repr(r"rm\s+-rf|curl[^|]*\|\s*sh")), ("regex", '""'), ("refuse", '"allow"'), ("refuse", "0")])
        if kinds != want:
            problems.append(f"guard_sites: {kinds}")
        if top_alternatives(r"a(b|c)|[x|y]|\|z") != ["a(b|c)", "[x|y]", r"\|z"]:
            problems.append("top_alternatives cut inside a group, a class or an escape")
        # --changed: only lines that changed since the base, in a tool of its own beside the pieces and in a new file
        repo = tmp / "changed"
        repo.mkdir()
        tail = "\n\ndef selftest():\n    return 0 if old(1) == 2 and new(1) == 2 else 1\n\n\nif __name__ == '__main__':\n    raise SystemExit(selftest())\n"
        (repo / "tool.py").write_text("def old(x):\n    return x + 1\n\n\ndef new(x):\n    return 2" + tail, encoding="utf-8")
        (repo / "same.py").write_text("y = 1\n", encoding="utf-8")
        for words in (["init", "-q"], ["add", "."], ["-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/nonexistent", "commit", "-qm", "a"]):
            subprocess.run(["git", "-c", "core.autocrlf=false", "-c", "core.safecrlf=false", "-C", str(repo), *words], check=True, capture_output=True)
        (repo / "tool.py").write_text("def old(x):\n    return x + 1\n\n\ndef new(x):\n    spare = 7\n    return x + 1" + tail, encoding="utf-8")
        (repo / "added.py").write_text("a = 1\nb = 2\n", encoding="utf-8")
        lines = {p.name: n for p, n in lines_since(repo).items()}
        if lines != {"tool.py": {6, 7}, "added.py": {1, 2}}:
            problems.append(f"--changed read the lines wrong: {lines}")
        only = score(repo / "tool.py", 0, 1, None, {repo / "tool.py": lines.get("tool.py", set())})
        if {m["line"] for m in only["mutants"]} != {6, 7} or {m["line"] for m in only["survivors"]} != {6}:
            problems.append(f"--changed planted outside the changed lines, or judged them wrong: {only['mutants']}")
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            code = score_changed(repo, argparse.Namespace(base="", sample=0, seed=1, jobs=1, json=None))
        if code != 1 or "no selftest  added.py" not in said.getvalue() or "SURVIVED tool.py:6" not in said.getvalue():
            problems.append(f"--changed said {code}: {said.getvalue()[-300:]}")
        print("mutantsGHM selftest: the fixture's good() is caught, its loose() survives, the file is untouched")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for p in problems:
        print("FAIL:", p)
    return 1 if problems else 0


def score_changed(repo: Path, a: argparse.Namespace) -> int:
    """--changed: every unit under loadout/ with a changed line, and only those lines. 0: every planted bug was caught."""
    touched, units = lines_since(repo, a.base), {}
    for path, lines in touched.items():
        unit = unit_of(path) if path.is_relative_to(LOADOUT) else path
        units.setdefault(unit, {})[path] = lines
    ready = {u: only for u, only in units.items() if any(has_selftest(p) for p in py_files(u))}
    for unit in units.keys() - ready.keys():
        print(f"no selftest  {rel_of(unit)}: nothing would notice a mistake in what you changed there")
    with ThreadPoolExecutor(max(1, a.jobs)) as pool:
        results = list(pool.map(lambda u: score(u, a.sample, a.seed, None, ready[u]), sorted(ready)))
    results = [r for r in results if r["sites"] or r["status"] != "scored"]
    for res in results:
        report(res)
    missed, tried = sum(len(r["survivors"]) for r in results), sum(r["tried"] for r in results)
    print(f"your changed lines: {tried} small bugs planted, {tried - missed} caught, {missed} missed" + (
        ". Each one missed is a line that could be wrong with every selftest green: add the case that tells them apart, "
        "or drop the code if nothing can." if missed else "") if tried else "your changed lines: nothing there to plant a bug in")
    unread = [r["piece"] for r in results if r["status"] != "scored"]
    if unread:
        print(f"NOT CHECKED: {', '.join(unread)} (why is on its line above)")
    if a.json:
        Path(a.json).write_text(json.dumps(results, indent=1), encoding="utf-8")
    return 1 if missed or unread or units.keys() - ready.keys() else 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Plant bugs in a piece and see which its selftest misses.")
    ap.add_argument("piece", nargs="?", help="a piece's folder, a file, or its name (lift.decider)")
    ap.add_argument("--all", action="store_true", help="every piece that has a selftest")
    ap.add_argument("--changed", action="store_true", help="only the lines changed since --base")
    ap.add_argument("--base", default="", help="--changed: compare with this commit (default: the merge base with origin/master)")
    ap.add_argument("--sample", type=int, default=25, help="mutants per piece; 0 tries every site")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--budget", type=float, default=1500, help="--all: seconds for the whole run")
    ap.add_argument("--jobs", type=int, default=4, help="--all: pieces run at once")
    ap.add_argument("--json", help="write every result, with every mutant, to this file")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    if a.all:
        results = score_every_piece(a.sample, a.seed, a.budget, a.jobs)
        table(results)
    elif a.changed:
        return score_changed(HERE.parents[1], a)
    elif a.piece:
        try:
            unit = resolve(a.piece)
        except LookupError as err:
            print(err)
            return 2
        results = [score(unit, a.sample, a.seed)]
        report(results[0])
        if results[0]["status"] != "scored":
            return 1
    else:
        ap.print_help()
        return 2
    if a.json:
        Path(a.json).write_text(json.dumps(results, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
