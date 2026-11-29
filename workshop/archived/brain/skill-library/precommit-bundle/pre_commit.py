"""pre_commit - one fast pre-commit gate over the STAGED files only, bundling the checks whose misses became ~40
follow-up commits (backs the precommit-bundle skill, candidate #67):

  MARKERS    a staged blob still holds a merge-conflict marker (<<<<<<< / >>>>>>> at line start, ======= inside a hunk)
  TESTS      a staged test file defines a test function its nearest tests.json does not list (staged tests.json
             preferred; parametrized ids still need the project's test_tests_json.py)
  LINT       `ruff check` on the staged .py files (SKIP, not FAIL, when ruff is not installed; --no-lint to skip)
  GENERATED  a staged source changed but its generated file was not staged with it (rules from --generated
             "SOURCE_GLOB=>GENERATED_PATH" or the repo's .precommit_bundle.json {"generated": [{"sources": ..., "file": ...}]})
  TREE       with --checked-tree FILE: the index tree (git write-tree) must equal the tree the last green check ran
             on (the sha in FILE) - the commit is exactly what was checked

    python pre_commit.py [--repo DIR] [--no-lint] [--generated "src/*.py=>WORKSTATION.json"] [--checked-tree FILE]
    python pre_commit.py --print-install <repo>      # prints the hook shim and the command; installs NOTHING
    python pre_commit.py --selftest                  # builds a temp repo, installs the shim THERE, commits through it
Exit 0 pass, 1 blocked (git aborts the commit on any non-zero), 2 bad args / not a git repo. Stdlib only; reads only.
"""
from __future__ import annotations

import ast
import fnmatch
import json
import os
import posixpath
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path, PurePosixPath


def _git(repo: Path, *args: str, check: bool = True) -> str:
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True)
    if check and r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)}: {r.stderr.decode('utf-8', 'replace').strip()}")
    return r.stdout.decode("utf-8", "replace")


def staged(repo: Path) -> list:
    return [p for p in _git(repo, "diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z").split("\0") if p]


def blob(repo: Path, path: str) -> str | None:
    r = subprocess.run(["git", "-C", str(repo), "show", f":{path}"], capture_output=True)
    return r.stdout.decode("utf-8", "replace") if r.returncode == 0 else None


def markers(text: str) -> list:
    out, inside = [], False
    for i, line in enumerate(text.splitlines(), 1):
        if line.startswith("<<<<<<< ") or line == "<<<<<<<":
            inside = True
            out.append(i)
        elif line.startswith(">>>>>>> ") or line == ">>>>>>>":
            inside = False
            out.append(i)
        elif inside and (line == "=======" or line.startswith("||||||| ")):
            out.append(i)
    return out


def test_names(src: str) -> list:
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return []
    names = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test"):
            names.append(node.name)
        elif isinstance(node, ast.ClassDef) and node.name.startswith("Test"):
            names += [f"{node.name}::{f.name}" for f in node.body
                      if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)) and f.name.startswith("test")]
    return names


def _registered(repo: Path, tj_path: str) -> set | None:
    text = blob(repo, tj_path)
    if text is None:
        p = repo / tj_path
        text = p.read_text(encoding="utf-8") if p.exists() else None
    if text is None:
        return None
    try:
        checks = json.loads(text).get("checks", [])
    except ValueError:
        return set()
    reg = set()
    for c in checks:
        parts = str(c.get("test", "")).split("::")[1:]
        if parts:
            reg.add("::".join(parts).split("[")[0])
            reg.add(parts[-1].split("[")[0])
    return reg


def unregistered(repo: Path, path: str, src: str) -> tuple:
    """(tests.json path or None, [missing names])."""
    d = PurePosixPath(path).parent
    while True:
        tj = str(d / "tests.json") if str(d) != "." else "tests.json"
        reg = _registered(repo, tj)
        if reg is not None:
            return tj, [n for n in test_names(src) if n not in reg and n.split("::")[-1] not in reg]
        if str(d) in (".", ""):
            return None, []
        d = d.parent


def _entries(text: str | None) -> set:
    try:
        return {str(c.get("test", "")) for c in json.loads(text or "{}").get("checks", [])}
    except (ValueError, AttributeError):
        return set()


def orphans(repo: Path, tj: str) -> list:
    """Entries ADDED to a staged tests.json whose test function is not in the staged test file (tv-screener 1f55eb6:
    registered in tests.json, the test file change left out of the commit)."""
    head = subprocess.run(["git", "-C", str(repo), "show", f"HEAD:{tj}"], capture_output=True)
    added = _entries(blob(repo, tj)) - _entries(head.stdout.decode("utf-8", "replace") if head.returncode == 0 else None)
    base = PurePosixPath(tj).parent
    out = []
    for e in sorted(added):
        if "::" not in e:
            continue
        f, rest = e.split("::", 1)
        path = posixpath.normpath(str(base / f)) if str(base) != "." else f   # tools/../experiments/x.py -> experiments/x.py
        names = test_names(blob(repo, path) or "")
        want = rest.split("[")[0]
        if want not in names and want.split("::")[-1] not in [n.split("::")[-1] for n in names]:
            out.append(f"{tj} lists {e} but the staged {path} has no such test (file change left out?)")
    return out


def _rules(repo: Path, extra: list) -> list:
    rules = []
    for g in extra:
        if "=>" in g:
            s, f = g.split("=>", 1)
            rules.append((s.strip(), f.strip()))
    cfg = repo / ".precommit_bundle.json"
    if cfg.exists():
        for r in json.loads(cfg.read_text(encoding="utf-8")).get("generated", []):
            rules.append((r["sources"], r["file"]))
    return rules


def _ruff() -> list | None:
    exe = shutil.which("ruff")
    if exe:
        return [exe]
    r = subprocess.run([sys.executable, "-m", "ruff", "--version"], capture_output=True)
    return [sys.executable, "-m", "ruff"] if r.returncode == 0 else None


def run(repo: Path, lint: bool = True, generated: list | None = None, checked_tree: str | None = None) -> list:
    """[(check, PASS|FAIL|SKIP, detail)]."""
    files = staged(repo)
    res = []
    bad = []
    for p in files:
        t = blob(repo, p)
        if t is not None and "\0" not in t[:8000]:
            ln = markers(t)
            if ln:
                bad.append(f"{p}:{ln[0]}")
    res.append(("MARKERS", "FAIL" if bad else "PASS", ", ".join(bad) or f"{len(files)} staged file(s) clean"))
    miss = []
    for p in files:
        name = PurePosixPath(p).name
        if name.startswith("test_") and name.endswith(".py"):
            tj, m = unregistered(repo, p, blob(repo, p) or "")
            if m:
                miss.append(f"{p}: {', '.join(m)} not in {tj}")
    for p in files:
        if PurePosixPath(p).name == "tests.json":
            miss += orphans(repo, p)
    res.append(("TESTS", "FAIL" if miss else "PASS", "; ".join(miss) or "every staged test function is registered"))
    py = [p for p in files if p.endswith(".py")]
    if not lint or not py:
        res.append(("LINT", "SKIP", "no staged .py" if lint else "--no-lint"))
    else:
        cmd = _ruff()
        if cmd is None:
            res.append(("LINT", "SKIP", "ruff not installed"))
        else:
            r = subprocess.run(cmd + ["check", *py], cwd=str(repo), capture_output=True)
            out = r.stdout.decode("utf-8", "replace").strip().splitlines()
            res.append(("LINT", "PASS" if r.returncode == 0 else "FAIL", out[-1] if out else ""))
    gen_bad = []
    for src_glob, gen in _rules(repo, generated or []):
        hits = [p for p in files if fnmatch.fnmatch(p, src_glob) and p != gen]
        if hits and gen not in files:
            gen_bad.append(f"{hits[0]} changed but {gen} is not staged (regenerate it)")
    res.append(("GENERATED", "FAIL" if gen_bad else "PASS", "; ".join(gen_bad) or "no generated file left behind"))
    if checked_tree:
        want = Path(checked_tree).read_text(encoding="utf-8").strip() if Path(checked_tree).exists() else ""
        have = _git(repo, "write-tree").strip()
        res.append(("TREE", "PASS" if want == have else "FAIL",
                    f"index tree {have[:12]} {'==' if want == have else '!='} checked tree {want[:12] or '(none recorded)'}"))
    return res


def shim(tool: Path) -> str:
    return f'#!/bin/sh\nexec python "{tool.as_posix()}" --repo "$(git rev-parse --show-toplevel)"\n'


def _selftest() -> bool:
    ok = {}
    td = tempfile.mkdtemp()
    try:
        repo = Path(td) / "repo"
        repo.mkdir()
        env_git = ["-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false"]
        _git(repo, "init", "-q")
        (repo / "tests").mkdir()
        (repo / "tests.json").write_text(json.dumps({"checks": [
            {"id": "a", "test": "tests/test_mfi.py::test_a", "status": "passing"},
            {"id": "p", "test": "tests/test_mfi.py::test_param[x]", "status": "passing"}]}), encoding="utf-8")
        (repo / "tests" / "test_mfi.py").write_text("def test_a():\n    pass\n\n\ndef test_param():\n    pass\n",
                                                    encoding="utf-8")
        _git(repo, "add", "-A")
        r = run(repo, lint=False)
        ok["registered tests (parametrized base name too) -> all PASS"] = all(s == "PASS" for c, s, d in r if c != "LINT")
        _git(repo, *env_git, "commit", "-q", "-m", "base")
        orig = (repo / "tests.json").read_text(encoding="utf-8")
        tj0 = json.loads(orig)
        tj0["checks"].append({"id": "m", "test": "tests/test_mfi.py::test_mfi_cancelling_sums", "status": "passing"})
        (repo / "tests.json").write_text(json.dumps(tj0), encoding="utf-8")
        _git(repo, "add", "tests.json")
        r0 = dict((c, (s, d)) for c, s, d in run(repo, lint=False))
        ok["tests.json entry added without its test (1f55eb6's miss) -> TESTS FAIL"] = r0["TESTS"][0] == "FAIL" and \
            "test_mfi_cancelling_sums" in r0["TESTS"][1]
        (repo / "tests.json").write_text(orig, encoding="utf-8")
        _git(repo, "add", "tests.json")
        (repo / "tests" / "test_mfi.py").write_text(
            "def test_a():\n    pass\n\n\ndef test_param():\n    pass\n\n\ndef test_cancelling_sums():\n    pass\n\n\n"
            "class TestEdges:\n    def test_empty(self):\n        pass\n", encoding="utf-8")
        _git(repo, "add", "-A")
        r = dict((c, (s, d)) for c, s, d in run(repo, lint=False))
        ok["new test not in tests.json -> TESTS FAIL naming it (2dafa5d / W3's miss)"] = r["TESTS"][0] == "FAIL" and \
            "test_cancelling_sums" in r["TESTS"][1] and "TestEdges::test_empty" in r["TESTS"][1]
        tj = json.loads((repo / "tests.json").read_text(encoding="utf-8"))
        tj["checks"] += [{"id": "c", "test": "tests/test_mfi.py::test_cancelling_sums", "status": "passing"},
                         {"id": "e", "test": "tests/test_mfi.py::TestEdges::test_empty", "status": "passing"}]
        (repo / "tests.json").write_text(json.dumps(tj), encoding="utf-8")
        r2 = dict((c, s) for c, s, _ in run(repo, lint=False))
        ok["tests.json changed in the work tree but NOT staged -> still FAIL (staged copy wins)"] = r2["TESTS"] == "FAIL"
        _git(repo, "add", "tests.json")
        ok["staged registration -> TESTS PASS"] = dict((c, s) for c, s, _ in run(repo, lint=False))["TESTS"] == "PASS"
        (repo / "notes.md").write_text("a\n<<<<<<< ours\nx\n=======\ny\n>>>>>>> theirs\n", encoding="utf-8")
        (repo / "prose.md").write_text("a line of ======= is fine outside a hunk\n=======\n", encoding="utf-8")
        _git(repo, "add", "notes.md", "prose.md")
        r3 = dict((c, (s, d)) for c, s, d in run(repo, lint=False))
        ok["staged conflict markers -> MARKERS FAIL at notes.md:2; prose ======= ignored"] = r3["MARKERS"] == ("FAIL", "notes.md:2")
        _git(repo, "rm", "-q", "--cached", "notes.md")
        (repo / "src.py").write_text("x = 1\n", encoding="utf-8")
        _git(repo, "add", "src.py")
        r4 = dict((c, s) for c, s, _ in run(repo, lint=False, generated=["*.py=>WORKSTATION.json"]))
        ok["source staged without its generated file -> GENERATED FAIL"] = r4["GENERATED"] == "FAIL"
        (repo / "WORKSTATION.json").write_text("{}", encoding="utf-8")
        _git(repo, "add", "WORKSTATION.json")
        ok["generated file staged too -> GENERATED PASS"] = dict((c, s) for c, s, _ in run(
            repo, lint=False, generated=["*.py=>WORKSTATION.json"]))["GENERATED"] == "PASS"
        ct = Path(td) / "checked_tree.txt"
        ct.write_text(_git(repo, "write-tree").strip(), encoding="utf-8")
        ok["index tree == checked tree -> TREE PASS"] = dict((c, s) for c, s, _ in run(repo, False, None, str(ct)))["TREE"] == "PASS"
        (repo / "late.py").write_text("y = 2\n", encoding="utf-8")
        _git(repo, "add", "late.py")
        ok["a file staged after the check -> TREE FAIL"] = dict((c, s) for c, s, _ in run(repo, False, None, str(ct)))["TREE"] == "FAIL"
        # end to end through a real `git commit` with the shim installed in THIS temp repo only
        hook = repo / ".git" / "hooks" / "pre-commit"
        hook.write_text(shim(Path(__file__).resolve()).replace("--repo", "--no-lint --repo"), encoding="utf-8", newline="\n")
        hook.chmod(hook.stat().st_mode | stat.S_IEXEC)
        (repo / "bad.md").write_text("<<<<<<< a\n=======\n>>>>>>> b\n", encoding="utf-8")
        _git(repo, "add", "bad.md")
        c1 = subprocess.run(["git", "-C", str(repo), *env_git, "commit", "-q", "-m", "x"], capture_output=True)
        _git(repo, "rm", "-q", "--cached", "bad.md")
        c2 = subprocess.run(["git", "-C", str(repo), *env_git, "commit", "-q", "-m", "y"], capture_output=True)
        ok["real git commit: violating commit blocked, clean commit passes"] = c1.returncode != 0 and c2.returncode == 0
        ok["--print-install installs nothing"] = main(["--print-install", str(repo)]) == 0 and \
            "--no-lint" in hook.read_text(encoding="utf-8")
    finally:
        def _onerr(func, path, _exc):
            os.chmod(path, stat.S_IWRITE)
            func(path)
        shutil.rmtree(td, onerror=_onerr)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv: list) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
    if argv and argv[0] == "--selftest":
        return 0 if _selftest() else 1
    if argv and argv[0] == "--print-install":
        repo = Path(argv[1] if len(argv) > 1 else ".")
        print(f"# write this file to {repo / '.git' / 'hooks' / 'pre-commit'} (LF line endings), per repo:")
        print(shim(Path(__file__).resolve()))
        print("# NOT installed by this tool. Max's call; one way, from Git Bash in the repo:")
        print(f"#   python \"{Path(__file__).resolve().as_posix()}\" --print-install . | sed -n '2,3p' > .git/hooks/pre-commit")
        return 0
    repo, lint, gen, tree = Path("."), True, [], None
    it = iter(argv)
    for x in it:
        if x == "--repo":
            repo = Path(next(it, "."))
        elif x == "--no-lint":
            lint = False
        elif x == "--generated":
            gen.append(next(it, ""))
        elif x == "--checked-tree":
            tree = next(it, None)
        else:
            print(f"unknown argument {x}", file=sys.stderr)
            return 2
    try:
        res = run(repo, lint, gen, tree)
    except RuntimeError as e:
        print(f"pre_commit: {e}", file=sys.stderr)
        return 2
    for c, s, d in res:
        print(f"{s:<4} {c:<9} {d}")
    if any(s == "FAIL" for _, s, _ in res):
        print("commit BLOCKED - fix the FAIL lines (or `git commit --no-verify` only with Max's say-so)")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
