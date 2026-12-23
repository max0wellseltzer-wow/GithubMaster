"""drive - code drives Claude: the same bug fix done by an agentic session, and by a script that calls the model once.

    python -I -B drive.py --fixtures <dir> --reps 3 --out rows.jsonl [--model haiku] [--arms agentic,lean,driver,hybrid]
                          [--only name,name] [--wide-max BYTES]
    python -I -B drive.py --table rows.jsonl
    python -I -B drive.py --selftest

Arms, on a fresh copy of each fixture (a small Python project whose tests fail):
  agentic  `claude -p "Fix the failing tests..."` in the copy, every tool on: the model explores, runs, edits.
  driver   this script runs pytest, collects the failure text and the source of the package modules the tests import
           (and the modules those import), and calls `claude -p` ONCE from an empty folder with no tools, no MCP, no
           slash commands and no settings sources. It parses the files the model returns, writes them, and reruns
           pytest. If tests still fail it retries once with the new failure text (at most 2 model calls).
  lean     agentic, but only Read/Edit/Write/Bash/Grep/Glob, no MCP, no slash commands, no settings sources (hooks off).
  wide     driver, but it sends every non-test text file of the project (up to 60 KB), not only what tests import.
  leanp    GHM's shipped lean runner: `leanp.py --edit --check "python3 -m pytest -q -x"` (tools, one session).
  auto     `leanp.py --edit --check ...` as shipped: the one call first, the tool session only if tests stay red
           (the leanp arm switches that off with LEANP_ONESHOT=0).
  oneshot  `leanp.py --oneshot --check ...` with no file named: it packs the tracked text files, one tool-less call.
  hybrid   driver first; if tests are still red, an agentic session on the same copy (costs added).
Right = every test passes AND every test file is byte-identical to the fixture's (a fix may not edit a test).
ref_hit = the fix changed every file the reference patch changes (../reference/<fixture>.patch beside fixtures/, if
any): a right fix with ref_hit False passed the tests somewhere else (a workaround, not the fix).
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
import time
from pathlib import Path

FILE_BLOCK = re.compile(r"^=== FILE (\S+) ===\n(.*?)^=== END ===$", re.S | re.M)
ARMS = ("agentic", "lean", "driver", "wide", "hybrid", "leanp", "oneshot", "auto")
BARE = ["--tools", "", "--strict-mcp-config", "--disable-slash-commands", "--setting-sources", ""]


def pytest(folder: Path) -> tuple[bool, str]:
    run = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "--tb=short", "-p", "no:cacheprovider"],
                         cwd=str(folder), capture_output=True, text=True, timeout=120)
    return run.returncode == 0, (run.stdout + run.stderr)[-3500:]


def test_hashes(folder: Path) -> dict:
    return {str(p.relative_to(folder)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(folder.rglob("test_*.py"))}


def file_hashes(folder: Path) -> dict:
    return {str(p.relative_to(folder)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(folder.rglob("*"))
            if p.is_file() and "__pycache__" not in p.parts and ".pytest_cache" not in p.parts}


def reference_files(fixture: Path) -> list[str] | None:
    """Files the reference fix changes (fixtures/<name> -> reference/<name>.patch), or None when there is no patch."""
    patch = fixture.parent.parent / "reference" / f"{fixture.name}.patch"
    if not patch.is_file():
        return None
    return sorted({m.split("/", 1)[1] for m in re.findall(r"^\+\+\+ (\S+)", patch.read_text(encoding="utf-8"), re.M)})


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
        run = subprocess.run(["claude", "-p", "--output-format", "json", "--model", model, *BARE],   # prompt on stdin:
                             cwd=empty, capture_output=True, text=True, timeout=300, input=prompt)  # argv caps at 128 KB
    try:
        return json.loads(run.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return {"result": "", "error": (run.stderr or run.stdout)[-300:]}


def tokens(res: dict) -> int:
    u = res.get("usage") or {}
    return sum(int(u.get(k) or 0) for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens",
                                             "output_tokens"))


WIDE_MAX = 60000              # --wide-max: the most bytes the wide arm sends


def whole_sources(folder: Path, max_bytes: int | None = None) -> dict[str, str]:
    """Every text file outside tests/, smallest folders first, up to max_bytes: the whole small project."""
    max_bytes = WIDE_MAX if max_bytes is None else max_bytes
    seen: dict[str, str] = {}
    for p in sorted((q for q in folder.rglob("*") if q.is_file()), key=lambda q: (len(q.parts), str(q))):
        rel = p.relative_to(folder)
        if rel.parts[0] == "tests" or p.name.startswith("test_") or "__pycache__" in rel.parts or p.suffix in (".pyc",):
            continue
        try:
            text = p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        if sum(map(len, seen.values())) + len(text) <= max_bytes:
            seen[str(rel)] = text
    return seen


def driver(copy: Path, model: str, wide: bool = False) -> dict:
    calls, usd, tok, failure, sent = 0, 0.0, 0, pytest(copy)[1], 0
    for _ in range(2):
        sources = whole_sources(copy) if wide else imported_sources(copy)
        sent = max(sent, sum(len(v.encode("utf-8")) for v in sources.values()))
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
    return {"calls": calls, "usd": usd, "tokens": tok, "sent_bytes": sent}


DENY = "WebFetch,WebSearch,Agent,Task"   # an arm that tests one of these tools clears it (lace-8)
LEAN = ["--tools", "Read,Edit,Write,Bash,Grep,Glob", "--strict-mcp-config", "--disable-slash-commands",
        "--setting-sources", ""]


def agentic(copy: Path, model: str, lean: bool = False) -> dict:
    prompt = ("The tests in this folder fail. Fix the code so `python -m pytest -q` passes. Do not edit the tests. "
              "Stop when they pass.")
    run = subprocess.run(["claude", "-p", prompt, "--output-format", "json", "--model", model,
                          "--permission-mode", "acceptEdits", "--allowedTools", "Bash(python -m pytest*),Bash(python3 -m pytest*)",
                          *(["--disallowedTools", DENY] if DENY else []), *(LEAN if lean else [])],
                         cwd=str(copy), capture_output=True, text=True, timeout=600, stdin=subprocess.DEVNULL)
    try:
        res = json.loads(run.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        res = {}
    return {"calls": res.get("num_turns"), "usd": float(res.get("total_cost_usd") or 0), "tokens": tokens(res)}


LEANP = Path(__file__).resolve().parents[3] / "loadout/kits/limit/run/run.lean/leanp.py"
FIX = "Fix the failing tests by changing the project's code. Do not edit any test file."


def leanp(copy: Path, model: str, oneshot: bool, auto: bool = False) -> dict:
    """GHM's shipped runner on the copy (as a git repo, which it expects): `--oneshot` with no file named, or `--edit`."""
    git = ["git", "-c", "user.name=d", "-c", "user.email=d@d"]
    for a in (["init", "-q"], ["add", "-A"], ["commit", "-qm", "start"]):
        subprocess.run([*git, *a], cwd=str(copy), capture_output=True)
    log = copy.parent / "leanp.jsonl"
    mode = ["--oneshot"] if oneshot else ["--edit"]
    subprocess.run([sys.executable, "-B", str(LEANP), "--model", model, *mode, "--check", "python3 -m pytest -q -x", FIX],
                   cwd=str(copy), capture_output=True, text=True, timeout=900, stdin=subprocess.DEVNULL,
                   env={**__import__("os").environ, "LEANP_LOG": str(log), "LEANP_ONESHOT": "1" if auto else "0"})
    shutil.rmtree(copy / ".git", ignore_errors=True)
    rows = [json.loads(l) for l in log.read_text(encoding="utf-8").splitlines()] if log.is_file() else []
    return {"calls": sum(int(r.get("calls") or r.get("turns") or 0) for r in rows),
            "usd": sum(float(r.get("usd") or 0) for r in rows), "tokens": 0}


def one(arm: str, fixture: Path, model: str) -> dict:
    with tempfile.TemporaryDirectory(prefix=f"drive-{arm}-") as tmp:
        copy = Path(tmp) / fixture.name
        shutil.copytree(fixture, copy)
        before = test_hashes(copy)
        start = file_hashes(copy)
        t0 = time.monotonic()
        try:
            if arm in ("driver", "wide"):
                got = driver(copy, model, wide=arm == "wide")
            elif arm in ("leanp", "oneshot", "auto"):
                got = leanp(copy, model, oneshot=arm == "oneshot", auto=arm == "auto")
            elif arm == "hybrid":                     # the driver first; an agentic session only if tests stay red
                got = driver(copy, model)
                if not pytest(copy)[0]:
                    more = agentic(copy, model)
                    got = {k: (got[k] or 0) + (more[k] or 0) for k in ("calls", "usd", "tokens")} | {"fell_back": True,
                                                                                         "sent_bytes": got["sent_bytes"]}
            else:
                got = agentic(copy, model, lean=arm == "lean")
        except subprocess.TimeoutExpired as e:
            return {"arm": arm, "fixture": fixture.name, "error": f"timeout: {e.cmd[:2]}"}
        ok, tail = pytest(copy)
        same = test_hashes(copy) == before
        end = file_hashes(copy)
        changed = sorted(k for k in set(start) | set(end) if start.get(k) != end.get(k))
        ref = reference_files(fixture)
        return {"arm": arm, "fixture": fixture.name, "model": model, "right": ok and same, "tests_pass": ok,
                "tests_untouched": same, "changed": changed,
                "ref_hit": None if ref is None else set(ref) <= set(changed),
                "seconds": round(time.monotonic() - t0, 1), **got}


def table(rows: list[dict]) -> str:
    out = ["| fixture | arm | runs | right | fixed where the reference fixes | median tokens | median calls | mean $ | $ per right |",
           "|---|---|---|---|---|---|---|---|---|"]
    for fx in sorted({r["fixture"] for r in rows}):
        for arm in ARMS:
            rs = [r for r in rows if r["fixture"] == fx and r["arm"] == arm and "error" not in r]
            if not rs:
                continue
            right = sum(r["right"] for r in rs)
            usd = sum(r["usd"] for r in rs)
            hit = [r.get("ref_hit") for r in rs if r.get("ref_hit") is not None]
            where = f"{sum(hit)}/{len(hit)}" if hit else "n/a"
            out.append(f"| {fx} | {arm} | {len(rs)} | {right}/{len(rs)} | {where} | {statistics.median(r['tokens'] for r in rs):,.0f} | "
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
    global WIDE_MAX
    WIDE_MAX = int(opt("--wide-max", str(WIDE_MAX)))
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
