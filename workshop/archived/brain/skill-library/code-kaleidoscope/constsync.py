"""constsync.py - prose that states a different number than the code constant it names, ACROSS files.

code-kaleidoscope's `echo` lens compares a constant with comments in its own file. The drift that cost errata was
in OTHER files: CLAUDE.md, design docs, RUNBOOK, toml comments, llms.txt, .bat comments ("runs :00-:17" while
FORWARD_TICK_SLOT = (0, 19); "16 tools" while there were 17; "fee 0.26%" while the sourced fee was 0.80%).

    python constsync.py ROOT [ROOT ...] [--alias fee=TAKER_FEE,slot=FORWARD_TICK_SLOT] [--json]
    python constsync.py --selftest

Constants: module-level UPPER_CASE = number, or a tuple/list of numbers, in any .py under ROOT.
Prose: every line of .md/.txt/.rst/.toml/.cfg/.ini, comment lines of .py/.bat/.cmd/.ps1/.sh, and .py docstrings.
A prose line that names the constant (or an --alias word, then only numbers within 40 characters after the word)
and carries numbers, none of which is the constant's value (a tuple: every element must appear; 0.008 also matches
"0.8%"), is a MISMATCH. Dates, E/D ids, versions and file:line refs are not numbers here. Exit 1 when any mismatch.
"""
from __future__ import annotations

import ast
import json
import re
import sys
import tempfile
from pathlib import Path

PROSE_EXT = {".md", ".txt", ".rst", ".toml", ".cfg", ".ini"}
COMMENT_EXT = {".py": "#", ".sh": "#", ".ps1": "#", ".bat": "rem", ".cmd": "rem"}
SKIP_DIRS = {".git", "__pycache__", ".venv", "venv", "node_modules", ".pytest_cache", ".mypy_cache"}
NOISE = re.compile(r"20\d\d-\d\d-\d\d(?:[T ][\d:.]+Z?)?|\b[EDW]\d+\b|\b\d+\.\d+\.\d+\b|\.\w{1,4}:\d+|"
                   r"\b[0-9a-f]{7,40}\b|L\d+\b|#\d+")
HISTORY = re.compile(r"^(errata|progress|DECISIONS|MAX_PROMPTS|CHANGELOG)|LEDGER", re.I)
NUM = re.compile(r"(?<![\w.])-?\d+(?:\.\d+)?(%?)")


def _files(roots: list[Path]):
    for r in roots:
        for p in ([r] if r.is_file() else r.rglob("*")):
            if p.is_file() and not (set(p.parts) & SKIP_DIRS):
                yield p


def constants(roots: list[Path]) -> dict[str, list[tuple[tuple, str]]]:
    out: dict[str, list[tuple[tuple, str]]] = {}
    for p in _files(roots):
        if p.suffix != ".py" or p.name.startswith("test_") or "tests" in p.parts:
            continue                                  # fixtures' constants are not the code's
        try:
            tree = ast.parse(p.read_text(encoding="utf-8", errors="replace"))
        except (SyntaxError, ValueError):
            continue
        for n in tree.body:
            if isinstance(n, (ast.Assign, ast.AnnAssign)):
                tgt = n.targets[0] if isinstance(n, ast.Assign) and len(n.targets) == 1 else getattr(n, "target", None)
                if not isinstance(tgt, ast.Name) or not tgt.id.isupper() or n.value is None:
                    continue
                try:
                    v = ast.literal_eval(n.value)
                except (ValueError, SyntaxError, TypeError):
                    continue
                vals = (v,) if isinstance(v, (int, float)) and not isinstance(v, bool) else \
                    tuple(v) if isinstance(v, (tuple, list)) and v and all(
                        isinstance(x, (int, float)) and not isinstance(x, bool) for x in v) else None
                if vals:
                    out.setdefault(tgt.id, []).append((vals, f"{p}:{n.lineno}"))
    return out


def prose_lines(roots: list[Path]):
    for p in _files(roots):
        ext = p.suffix.lower()
        if ext not in PROSE_EXT and ext not in COMMENT_EXT or HISTORY.search(p.name):
            continue                                  # history records state PAST values on purpose
        try:
            text = p.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        doc_lines: set[int] = set()
        if ext == ".py":
            try:
                for n in ast.walk(ast.parse(text)):
                    if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef)) and n.body \
                            and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant) \
                            and isinstance(n.body[0].value.value, str):
                        doc_lines |= set(range(n.body[0].lineno, n.body[0].end_lineno + 1))
            except (SyntaxError, ValueError):
                pass
        for i, line in enumerate(text.splitlines(), 1):
            if ext in COMMENT_EXT and ext not in PROSE_EXT:
                mark = COMMENT_EXT[ext]
                s = line.strip()
                if i in doc_lines:
                    yield p, i, line
                elif mark == "#" and "#" in line:
                    yield p, i, line[line.index("#"):]
                elif mark == "rem" and (s.lower().startswith("rem ") or s.startswith("::")):
                    yield p, i, line
            else:
                yield p, i, line


def numbers(text: str) -> list[float]:
    clean = NOISE.sub(" ", text)
    out = []
    for m in NUM.finditer(clean):
        x = float(m.group(0).rstrip("%"))
        out.append(x / 100 if m.group(1) else x)
        if m.group(1):
            out.append(x)                     # "0.8%" may also be meant literally
    return out


def _same(a: float, b: float) -> bool:
    return abs(a - b) <= 1e-9 * max(1.0, abs(a), abs(b))


NUMEXPR = r"\(?\s*:?-?\d+(?:\.\d+)?%?(?:\s*(?:,|-|to)\s*:?-?\d+(?:\.\d+)?%?)*\s*\)?"


def stated(line: str, name: str) -> list[str]:
    """Only the numbers the prose STATES for the name: `NAME = 5`, `NAME is 5`, `NAME: 5`, `NAME (0, 19)`,
    `NAME 12 tools`, `:00-:17 (NAME)`, `16 tools (NAME)`. Arithmetic like `NAME * (k + 1)` states nothing."""
    n = re.escape(name)
    pats = [rf"\b{n}\b\s*(?:==|=|:|\bis\b)?\s*(?P<v>{NUMEXPR})(?![\w*/+])",
            rf"(?P<v>{NUMEXPR})\s*(?:[A-Za-z]+\s+){{0,2}}\(\s*{n}\s*\)"]
    return [m.group("v") for pat in pats for m in re.finditer(pat, line)]


def sync(roots: list[Path], aliases: dict[str, str]) -> list[dict]:
    consts = {k: v for k, v in constants(roots).items() if len(k) >= 5 or "_" in k}   # N, T, K: too generic
    rx = {name: re.compile(rf"\b{re.escape(name)}\b") for name in consts}
    arx = {w: re.compile(rf"\b{re.escape(w)}\b", re.I) for w in aliases}
    out = []
    for p, i, line in prose_lines(roots):
        hits = []
        for n, r in rx.items():
            if r.search(line):
                hits.append((n, " ".join(stated(line, n))))
        for w, r in arx.items():
            m = r.search(line)
            if m and aliases[w] in consts and not rx[aliases[w]].search(line):
                after = re.match(rf"\s*(?:\w+\s+){{0,2}}?{NUMEXPR}", line[m.end():m.end() + 40])
                hits.append((aliases[w], after.group(0) if after else ""))
        for name, seg in hits:
            defs = consts[name]
            if any(f"{p}:{i}" == where for _, where in defs):
                continue
            nums = numbers(seg)
            if not nums:
                continue
            if any(all(any(_same(v, x) for x in nums) for v in vals) for vals, _ in defs):
                continue
            out.append({"path": str(p), "line": i, "name": name, "prose": [x for x in nums],
                        "code": [list(v) if len(v) > 1 else v[0] for v, _ in defs], "where": defs[0][1],
                        "text": line.strip()[:120]})
    return out


# ----------------------------------------------------------------------------------------------------- selftest
def _selftest() -> bool:
    ok = True

    def check(name: str, cond: bool) -> None:
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    with tempfile.TemporaryDirectory() as td:
        r = Path(td)
        (r / "forward").mkdir()
        (r / "forward" / "schedule.py").write_text(
            '"""Ticks run in FORWARD_TICK_SLOT = (0, 19) minutes."""\nFORWARD_TICK_SLOT = (0, 19)\n'
            "TOOL_COUNT = 17\nTAKER_FEE = 0.008\nWINDOW_DAYS = 30\n", encoding="utf-8")
        (r / "CLAUDE.md").write_text(
            "The forward tick runs at :00-:17 (FORWARD_TICK_SLOT).\n"
            "TOOL_COUNT is 16 tools exposed.\n"
            "WINDOW_DAYS was set on 2026-10-15 (E33).\n", encoding="utf-8")
        (r / "RUNBOOK.md").write_text("FORWARD_TICK_SLOT = (0, 19), so :00-:19.\nTOOL_COUNT: 17 tools.\n"
                                      "Desk fee 0.80% per side.\n", encoding="utf-8")
        (r / "desk.toml").write_text("# taker fee 0.26% (kraken)\nwindow = 30  # WINDOW_DAYS = 30\n", encoding="utf-8")
        (r / "run.bat").write_text("rem TOOL_COUNT 12 tools\necho TOOL_COUNT 99\n", encoding="utf-8")
        found = sync([r], {"fee": "TAKER_FEE"})
        where = {(Path(f["path"]).name, f["line"], f["name"]) for f in found}
        check("a slot range that drifted (:00-:17 vs (0, 19)) is a MISMATCH", ("CLAUDE.md", 1, "FORWARD_TICK_SLOT") in where)
        check("a tool count that drifted (16 vs 17) is a MISMATCH", ("CLAUDE.md", 2, "TOOL_COUNT") in where)
        check("an alias word (fee 0.26% vs 0.008) is a MISMATCH", ("desk.toml", 1, "TAKER_FEE") in where)
        check("a .bat rem comment is read; an echo line is not", ("run.bat", 1, "TOOL_COUNT") in where
              and ("run.bat", 2, "TOOL_COUNT") not in where)
        check("matching prose is silent (RUNBOOK (0, 19), 17 tools, 0.80%; toml 30; the docstring)",
              not any(n in ("RUNBOOK.md", "schedule.py") or (n == "desk.toml" and ln == 2) for n, ln, _ in where))
        check("a line whose only numbers are a date and an E-id is silent", ("CLAUDE.md", 3, "WINDOW_DAYS") not in where)
        check("exactly 4 mismatches", len(found) == 4)
        if len(found) != 4:
            print("   ", where)
        check("numbers(): 0.8% matches 0.008, 2026-10-15 and E33 are not numbers",
              any(_same(x, 0.008) for x in numbers("0.8%")) and numbers("2026-10-15 E33") == [])
    print("SELFTEST", "PASS" if ok else "FAIL")
    return ok


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 2
    if argv[0] == "--selftest":
        return 0 if _selftest() else 1
    aliases = {}
    if "--alias" in argv:
        for pair in argv[argv.index("--alias") + 1].split(","):
            w, _, c = pair.partition("=")
            aliases[w.strip()] = c.strip()
    skip = {argv.index(a) + 1 for a in ("--alias",) if a in argv}
    roots = [Path(a) for k, a in enumerate(argv) if not a.startswith("--") and k not in skip]
    found = sync(roots, aliases)
    if "--json" in argv:
        print(json.dumps(found, indent=1))
    else:
        for f in found:
            print(f"MISMATCH {f['path']}:{f['line']}  {f['name']}: prose {f['prose']} vs code {f['code']} "
                  f"({f['where']})\n         {f['text']}")
        print(f"{len(found)} mismatch(es)")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
