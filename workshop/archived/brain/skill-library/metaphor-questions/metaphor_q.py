"""metaphor_q - ask a codebase metaphorical questions, and answer each with a measurement (backs metaphor-questions).

Max, 2026-10-07: "ask yourself a dozen metaphorical questions just like that to get us pondering about the nature of
our code". A metaphor only earns its place if it points at something you can count. Each question here is bound to a
cheap stdlib measurement of a Python repo:

  keystone   Who are its keystone species?            most-imported local modules
  forget     What would it forget first?              modules no test file mentions
  bleeding   Where does it bleed?                     bare/silent except blocks per file
  immune     Where is its immune system?              guards (raise / assert) per 100 lines
  deadwood   Where is its dead wood?                  top-level functions named nowhere else
  invasive   Who are the invasive species?            third-party imports
  growth     Where is it growing fastest?             lines per top-level package
  metabolism How fast is its metabolism?              commits in the last 30 days (git; skipped if not a repo)
  scars      How scarred is it?                       share of commits whose message says fix/bug/revert (git)

    from metaphor_q import ask
    ask(repo_path, only=["keystone", "bleeding"])
    python metaphor_q.py <repo> [--only keystone,forget]
    python metaphor_q.py --selftest
"""
from __future__ import annotations

import ast
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

QUESTIONS = {
    "keystone": "Who are its keystone species?", "forget": "What would it forget first?",
    "bleeding": "Where does it bleed?", "immune": "Where is its immune system?",
    "deadwood": "Where is its dead wood?", "invasive": "Who are the invasive species?",
    "growth": "Where is it growing fastest?", "metabolism": "How fast is its metabolism?",
    "scars": "How scarred is it?",
}
STDLIB = set(getattr(sys, "stdlib_module_names", ())) | {"__future__"}


def _py(repo, exclude=()):
    skip = {".git", "__pycache__", ".venv", "venv", "node_modules"} | set(exclude)
    return [p for p in Path(repo).rglob("*.py") if not skip & set(p.parts)]


def _trees(files):
    out = {}
    for f in files:
        try:
            out[f] = ast.parse(f.read_text(encoding="utf-8", errors="replace"))
        except SyntaxError:
            pass
    return out


def _git(repo, *args):
    try:
        r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return r.stdout if r.returncode == 0 else None


def ask(repo, only=None, top=5, exclude=()) -> dict:
    repo = Path(repo)
    if not repo.is_dir():
        raise ValueError(f"not a directory: {repo}")
    files = _py(repo, exclude)
    trees = _trees(files)
    local = {f.stem for f in files}
    imports = {f: [] for f in trees}
    for f, t in trees.items():
        for n in ast.walk(t):
            if isinstance(n, ast.Import):
                imports[f] += [a.name.split(".")[0] for a in n.names]
            elif isinstance(n, ast.ImportFrom) and n.module and n.level == 0:
                imports[f].append(n.module.split(".")[0])
    want = only or list(QUESTIONS)
    ans = {}
    if "keystone" in want:
        c = Counter(m for f, ms in imports.items() for m in set(ms) if m in local and m != f.stem)
        ans["keystone"] = c.most_common(top)
    if "forget" in want:
        tests = " ".join(f.read_text(encoding="utf-8", errors="replace") for f in files if f.name.startswith("test_"))
        ans["forget"] = sorted(f.stem for f in files if not f.name.startswith("test_") and f.stem != "__init__"
                               and not re.search(rf"\b{re.escape(f.stem)}\b", tests))[:top * 4]
    if "bleeding" in want:
        bl = Counter()
        for f, t in trees.items():
            for n in ast.walk(t):
                if isinstance(n, ast.ExceptHandler) and (n.type is None or all(isinstance(s, ast.Pass) for s in n.body)):
                    bl[str(f.relative_to(repo))] += 1
        ans["bleeding"] = bl.most_common(top)
    if "immune" in want:
        imm = []
        for f, t in trees.items():
            lines = max(1, len(f.read_text(encoding="utf-8", errors="replace").splitlines()))
            g = sum(isinstance(n, (ast.Raise, ast.Assert)) for n in ast.walk(t))
            imm.append((str(f.relative_to(repo)), round(100 * g / lines, 2)))
        ans["immune"] = sorted(imm, key=lambda x: x[1])[:top]                  # weakest immune systems first
    if "deadwood" in want:
        text = " ".join(f.read_text(encoding="utf-8", errors="replace") for f in files)
        dead = []
        for f, t in trees.items():
            for n in t.body:
                if isinstance(n, ast.FunctionDef) and not n.name.startswith("_") and n.name != "main":
                    if len(re.findall(rf"\b{re.escape(n.name)}\b", text)) <= 1:
                        dead.append(f"{f.stem}.{n.name}")
        ans["deadwood"] = dead[:top * 4]
    if "invasive" in want:
        ans["invasive"] = Counter(m for ms in imports.values() for m in ms
                                  if m not in STDLIB and m not in local).most_common(top)
    if "growth" in want:
        g = Counter()
        for f in files:
            rel = f.relative_to(repo).parts
            g[rel[0] if len(rel) > 1 else "(root)"] += len(f.read_text(encoding="utf-8", errors="replace").splitlines())
        ans["growth"] = g.most_common(top)
    if "metabolism" in want or "scars" in want:
        log = _git(repo, "log", "--since=30 days ago", "--format=%s")
        alllog = _git(repo, "log", "--format=%s")
        if log is None:
            ans["metabolism"] = ans["scars"] = "not a git repo - skipped"
        else:
            msgs = [m for m in (alllog or "").splitlines() if m]
            ans["metabolism"] = f"{len([m for m in log.splitlines() if m])} commits in 30 days"
            sc = sum(bool(re.search(r"\b(fix|bug|revert|hotfix)", m, re.I)) for m in msgs)
            ans["scars"] = f"{sc}/{len(msgs)} commits are repairs ({sc / len(msgs):.0%})" if msgs else "no commits"
    return {k: {"question": QUESTIONS[k], "answer": v} for k, v in ans.items() if k in want}


def _selftest() -> bool:
    ok = {}
    d = Path(tempfile.mkdtemp(prefix="metaphor_q_"))
    try:
        (d / "pkg").mkdir()
        (d / "pkg" / "core.py").write_text("def used():\n    return 1\n\ndef unused_thing():\n    return 2\n", encoding="utf-8")
        (d / "pkg" / "a.py").write_text("import core\nimport numpy\ntry:\n    core.used()\nexcept:\n    pass\n", encoding="utf-8")
        (d / "pkg" / "b.py").write_text("import core\nfrom core import used\nassert used() == 1\n", encoding="utf-8")
        (d / "test_b.py").write_text("import b\n", encoding="utf-8")
        r = ask(d)
        ok["keystone: the most-imported local module is found"] = r["keystone"]["answer"][0][0] == "core"
        ok["forget: modules no test mentions are listed"] = set(r["forget"]["answer"]) >= {"a", "core"} and "b" not in r["forget"]["answer"]
        ok["bleeding: a planted bare except is located"] = r["bleeding"]["answer"][0][0].endswith("a.py")
        ok["deadwood: a function named nowhere else is found"] = "core.unused_thing" in r["deadwood"]["answer"]
        ok["invasive: third-party imports are counted"] = r["invasive"]["answer"] == [("numpy", 1)]
        ok["no git: history questions are skipped, not faked"] = "skipped" in str(r["metabolism"]["answer"])
        try:
            ask(d / "nope")
            ok["planted bad input (missing repo) is rejected"] = False
        except ValueError:
            ok["planted bad input (missing repo) is rejected"] = True
    finally:
        shutil.rmtree(d, ignore_errors=True)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    only = argv[argv.index("--only") + 1].split(",") if "--only" in argv else None
    exclude = argv[argv.index("--exclude") + 1].split(",") if "--exclude" in argv else ()
    for k, v in ask(argv[0], only, exclude=exclude).items():
        print(f"{v['question']}\n   {v['answer']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
