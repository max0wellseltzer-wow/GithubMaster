"""drive - code drives Claude: the same bug fix done by an agentic session, and by a script that calls the model once.

    python -I -B drive.py --fixtures <dir> --reps 3 --out rows.jsonl [--model haiku] [--arms agentic,lean,driver,hybrid]
                          [--only name,name]
    python -I -B drive.py --table rows.jsonl
    python -I -B drive.py --selftest

Arms, on a fresh copy of each fixture (a small Python project whose tests fail):
  agentic  `claude -p "Fix the failing tests..."` in the copy, every tool on: the model explores, runs, edits.
  driver   this script runs pytest, collects the failure text and the source of the package modules the tests import
           (and the modules those import), and calls `claude -p` ONCE from an empty folder with no tools, no MCP, no
           slash commands and no settings sources. It parses the files the model returns, writes them, and reruns
           pytest. If tests still fail it retries once with the new failure text (at most 2 model calls).
  lean     agentic, but only Read/Edit/Write/Bash/Grep/Glob, no MCP, no slash commands, no settings sources (hooks off).
  hybrid   driver first; if tests are still red, an agentic session on the same copy (costs added).
Right = every test passes AND every test file is byte-identical to the fixture's (a fix may not edit a test).
Cost = the sum of each model call's total_cost_usd, and tokens = input + cache write + cache read + output, from the
JSON each `claude -p` returns. Only this process's own children are ever stopped (subprocess timeout).
"""
from __future__ import annotations

import ast
import hashlib
import json
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

FILE_BLOCK = re.compile(r"^=== FILE (\S+) ===\n(.*?)^=== END ===$", re.S | re.M)
ARMS = ("agentic", "lean", "driver", "hybrid")
BARE = ["--tools", "", "--strict-mcp-config", "--disable-slash-commands", "--setting-sources", ""]


def pytest(folder: Path) -> tuple[bool, str]:
    run = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "--tb=short", "-p", "no:cacheprovider"],
                         cwd=str(folder), capture_output=True, text=True, timeout=120)
    return run.returncode == 0, (run.stdout + run.stderr)[-3500:]


def test_hashes(folder: Path) -> dict:
    return {str(p.relative_to(folder)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(folder.rglob("test_*.py"))}


def imported_sources(folder: Path, max_bytes: int = 24000) -> dict[str, str]:
    """Package modules the tests import, plus the package modules those import (one level). Code reads, not a model."""
    def local(mod: str) -> Path | None:
        p = folder / (mod.replace(".", "/") + ".py")
        return p if p.is_file() else None

    def imports(path: Path) -> list[str]:
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except SyntaxError:
            return []
        out = []
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module:
                base = node.module if node.level == 0 else ".".join(
                    list(path.relative_to(folder).with_suffix("").parts[:-node.level]) + [node.module])
                out += [base] + [f"{base}.{a.name}" for a in node.names]
            elif isinstance(node, ast.Import):
                out += [a.name for a in node.names]
        return out

    seen: dict[str, str] = {}
    first = [p for t in sorted(folder.rglob("test_*.py")) for m in imports(t) if (p := local(m))]
    for p in first + [q for p in first for m in imports(p) if (q := local(m))]:
        rel = str(p.relative_to(folder))
        if rel not in seen and sum(map(len, seen.values())) + len(p.read_text(encoding="utf-8")) <= max_bytes:
            seen[rel] = p.read_text(encoding="utf-8")
    return seen


def ask(prompt: str, model: str) -> dict:
    with tempfile.TemporaryDirectory() as empty:
        run = subprocess.run(["claude", "-p", prompt, "--output-format", "json", "--model", model, *BARE],
                             cwd=empty, capture_output=True, text=True, timeout=300, stdin=subprocess.DEVNULL)
    try:
        return json.loads(run.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return {"result": "", "error": (run.stderr or run.stdout)[-300:]}


def tokens(res: dict) -> int:
    u = res.get("usage") or {}
    return sum(int(u.get(k) or 0) for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens",
                                             "output_tokens"))


def driver(copy: Path, model: str) -> dict:
    calls, usd, tok, failure = 0, 0.0, 0, pytest(copy)[1]
    for _ in range(2):
        sources = imported_sources(copy)
        prompt = ("These Python tests fail. Fix the code under test, never the tests.\n\nFAILURE:\n" + failure +
                  "\n\nSOURCE:\n" + "".join(f"=== FILE {k} ===\n{v}\n=== END ===\n" for k, v in sources.items()) +
                  "\nReply with ONLY the changed files, each whole, in exactly this form:\n=== FILE <path> ===\n"
                  "<entire new file>\n=== END ===")
        res = ask(prompt, model)
        calls, usd, tok = calls + 1, usd + float(res.get("total_cost_usd") or 0), tok + tokens(res)
        for path, body in FILE_BLOCK.findall(str(res.get("result", ""))):
            target = (copy / path).resolve()
            if copy.resolve() in target.parents and not target.name.startswith("test_"):
                target.write_text(body.rstrip("\n") + "\n", encoding="utf-8")
        ok, failure = pytest(copy)
        if ok:
            break
    return {"calls": calls, "usd": usd, "tokens": tok}


LEAN = ["--tools", "Read,Edit,Write,Bash,Grep,Glob", "--strict-mcp-config", "--disable-slash-commands",
        "--setting-sources", ""]


def agentic(copy: Path, model: str, lean: bool = False) -> dict:
    prompt = ("The tests in this folder fail. Fix the code so `python -m pytest -q` passes. Do not edit the tests. "
              "Stop when they pass.")
    run = subprocess.run(["claude", "-p", prompt, "--output-format", "json", "--model", model,
                          "--permission-mode", "acceptEdits", "--allowedTools", "Bash(python -m pytest*),Bash(python3 -m pytest*)",
                          "--disallowedTools", "WebFetch,WebSearch,Agent,Task", *(LEAN if lean else [])],
                         cwd=str(copy), capture_output=True, text=True, timeout=600, stdin=subprocess.DEVNULL)
    try:
        res = json.loads(run.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        res = {}
    return {"calls": res.get("num_turns"), "usd": float(res.get("total_cost_usd") or 0), "tokens": tokens(res)}


def one(arm: str, fixture: Path, model: str) -> dict:
    with tempfile.TemporaryDirectory(prefix=f"drive-{arm}-") as tmp:
        copy = Path(tmp) / fixture.name
        shutil.copytree(fixture, copy)
        before = test_hashes(copy)
        try:
            if arm == "driver":
                got = driver(copy, model)
            elif arm == "hybrid":                     # the driver first; an agentic session only if tests stay red
                got = driver(copy, model)
                if not pytest(copy)[0]:
                    more = agentic(copy, model)
                    got = {k: (got[k] or 0) + (more[k] or 0) for k in ("calls", "usd", "tokens")} | {"fell_back": True}
            else:
                got = agentic(copy, model, lean=arm == "lean")
        except subprocess.TimeoutExpired as e:
            return {"arm": arm, "fixture": fixture.name, "error": f"timeout: {e.cmd[:2]}"}
        ok, tail = pytest(copy)
        same = test_hashes(copy) == before
        return {"arm": arm, "fixture": fixture.name, "model": model, "right": ok and same, "tests_pass": ok,
                "tests_untouched": same, **got}


def table(rows: list[dict]) -> str:
    out = ["| fixture | arm | runs | right | median tokens | median calls | mean $ | $ per right |", "|---|---|---|---|---|---|---|---|"]
    for fx in sorted({r["fixture"] for r in rows}):
        for arm in ARMS:
            rs = [r for r in rows if r["fixture"] == fx and r["arm"] == arm and "error" not in r]
            if not rs:
                continue
            right = sum(r["right"] for r in rs)
            usd = sum(r["usd"] for r in rs)
            out.append(f"| {fx} | {arm} | {len(rs)} | {right}/{len(rs)} | {statistics.median(r['tokens'] for r in rs):,.0f} | "
                       f"{statistics.median(r['calls'] or 0 for r in rs):.0f} | {usd / len(rs):.4f} | "
                       f"{(usd / right) if right else float('nan'):.4f} |")
    errs = [r for r in rows if "error" in r]
    return "\n".join(out) + (f"\n\n{len(errs)} runs failed: " + "; ".join(f"{r['arm']}/{r['fixture']}: {r['error']}" for r in errs) if errs else "")


def selftest() -> int:
    bad = []
    reply = "noise\n=== FILE shop/cart.py ===\nx = 1\n=== END ===\n=== FILE tests/test_cart.py ===\nhack\n=== END ===\n"
    got = FILE_BLOCK.findall(reply)
    bad += [f"parse {got}"] if [p for p, _ in got] != ["shop/cart.py", "tests/test_cart.py"] else []
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "pkg").mkdir()
        (root / "tests").mkdir()
        (root / "pkg" / "__init__.py").write_text("")
        (root / "pkg" / "a.py").write_text("from pkg.b import f\n")
        (root / "pkg" / "b.py").write_text("def f(): return 1\n")
        (root / "pkg" / "c.py").write_text("UNUSED = 1\n")
        (root / "tests" / "test_a.py").write_text("from pkg.a import f\n")
        found = set(imported_sources(root))
        bad += [f"imports {found}"] if found != {"pkg/a.py", "pkg/b.py"} else []
    print("drive selftest:", "PASS" if not bad else f"FAIL {bad}")
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    opt = lambda k, d=None: argv[argv.index(k) + 1] if k in argv else d  # noqa: E731
    if "--selftest" in argv:
        return selftest()
    if "--table" in argv:
        print(table([json.loads(l) for l in Path(opt("--table")).read_text(encoding="utf-8").splitlines() if l.strip()]))
        return 0
    if "--fixtures" not in argv or "--out" not in argv:
        print(__doc__)
        return 2
    fixtures = sorted(p for p in Path(opt("--fixtures")).iterdir() if p.is_dir())
    out, reps, model = Path(opt("--out")), int(opt("--reps", "3")), opt("--model", "haiku")
    arms = tuple(opt("--arms", "agentic,driver").split(","))       # any of ARMS
    only = opt("--only")                                            # comma list of fixture names
    fixtures = [f for f in fixtures if not only or f.name in only.split(",")]
    for rep in range(reps):
        for i, fx in enumerate(fixtures):
            k = (rep + i) % len(arms)
            for arm in arms[k:] + arms[:k]:
                row = {**one(arm, fx, model), "rep": rep}
                with out.open("a", encoding="utf-8") as f:
                    f.write(json.dumps(row) + "\n")
                print(json.dumps(row), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
