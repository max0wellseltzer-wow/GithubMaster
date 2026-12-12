"""Check a plan's "to build" items against git before anyone calls the plan ready.

Items file (JSON list), one object per item:
  {"id": "GT37", "kind": "branch", "repo": "C:/Autotrade", "branch": "origin/wip/x/gt37", "base": "origin/main"}
  {"id": "O3",   "kind": "defect", "repo": "C:/Autotrade/tv-blend", "ref": "origin/master",
   "path": "tv_blend/__main__.py", "pattern": "Highest rung reached by any operator: 4 of 12"}
  {"id": "T1",   "kind": "pr", "gh_repo": "owner/name", "number": 58}
  {"id": "T2",   "kind": "file", "path": "C:/Users/Max/.claude/settings.json", "pattern": "whisper_gate.py"}
Verdicts: branch -> LANDED (ancestor of base), OPEN (commits ahead), MISSING (ref absent);
          defect -> OPEN (pattern still present, with its line), GONE (file present, pattern absent), MISSING (no file);
          pr     -> LANDED (merged, with its merge sha), OPEN, GONE (closed unmerged), MISSING (gh cannot see it);
          file   -> like defect, but reads the file on disk as it is now (for files git does not track).

    python plan_vs_git.py items.json
    python plan_vs_git.py --selftest
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path


def _git(repo: str, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True)


def _gh(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["gh", *args], capture_output=True, text=True, encoding="utf-8", errors="replace")


def _find(text: str, pattern: str, path: str, where: str) -> tuple[str, str]:
    for n, line in enumerate(text.splitlines(), 1):
        if pattern in line:
            return "OPEN", f"{path}:{n}"
    return "GONE", f"pattern absent from {path}{where}"


def check(item: dict) -> tuple[str, str]:
    if item["kind"] == "pr":
        try:
            r = _gh("pr", "view", str(item["number"]), "-R", item["gh_repo"], "--json", "state,mergeCommit")
        except OSError:
            return "MISSING", "gh is not installed"
        if r.returncode != 0:
            return "MISSING", (r.stderr.strip().splitlines() or ["gh failed"])[0]
        pr = json.loads(r.stdout)
        if pr["state"] == "MERGED":
            return "LANDED", f"PR #{item['number']} merged as {(pr.get('mergeCommit') or {}).get('oid', '?')[:8]}"
        return ("OPEN", f"PR #{item['number']} is open") if pr["state"] == "OPEN" else (
            "GONE", f"PR #{item['number']} closed without merging")
    if item["kind"] == "file":
        p = Path(item["path"])
        if not p.is_file():
            return "MISSING", f"{p} does not exist"
        return _find(p.read_text(encoding="utf-8", errors="replace"), item["pattern"], str(p), " (on disk now)")
    repo = item["repo"]
    if item["kind"] == "branch":
        br, base = item["branch"], item["base"]
        if _git(repo, "rev-parse", "--verify", "--quiet", br).returncode != 0:
            return "MISSING", f"{br} not found"
        if _git(repo, "merge-base", "--is-ancestor", br, base).returncode == 0:
            return "LANDED", f"{br} is in {base}"
        ahead = _git(repo, "rev-list", "--count", f"{base}..{br}").stdout.strip()
        return "OPEN", f"{ahead} commit(s) ahead of {base}"
    if item["kind"] == "defect":
        r = _git(repo, "show", f"{item['ref']}:{item['path']}")
        if r.returncode != 0:
            return "MISSING", f"{item['path']} not at {item['ref']}"
        return _find(r.stdout, item["pattern"], item["path"], f" at {item['ref']}")
    return "BAD_ITEM", f"unknown kind {item.get('kind')}"


def run(items: list[dict]) -> list[tuple[str, str, str]]:
    return [(it.get("id", "?"), *check(it)) for it in items]


def _selftest() -> int:
    with tempfile.TemporaryDirectory() as d:
        g = lambda *a: subprocess.run(["git", "-C", d, *a], capture_output=True, check=True)  # noqa: E731
        g("init", "-q", "-b", "main")
        g("config", "user.email", "t@t")
        g("config", "user.name", "t")
        (Path(d) / "f.py").write_text("x = 1\nprint('4 of 12')\n")
        g("add", "f.py")
        g("commit", "-qm", "1")
        g("branch", "done")
        g("switch", "-qc", "todo")
        (Path(d) / "f.py").write_text("x = 2\n")
        g("commit", "-qam", "2")
        g("switch", "-q", "main")
        got = dict((i, v) for i, v, _ in run([
            {"id": "a", "kind": "branch", "repo": d, "branch": "done", "base": "main"},
            {"id": "b", "kind": "branch", "repo": d, "branch": "todo", "base": "main"},
            {"id": "c", "kind": "branch", "repo": d, "branch": "nope", "base": "main"},
            {"id": "d", "kind": "defect", "repo": d, "ref": "main", "path": "f.py", "pattern": "4 of 12"},
            {"id": "e", "kind": "defect", "repo": d, "ref": "todo", "path": "f.py", "pattern": "4 of 12"},
            {"id": "f", "kind": "defect", "repo": d, "ref": "main", "path": "g.py", "pattern": "x"},
            {"id": "g", "kind": "file", "path": str(Path(d) / "f.py"), "pattern": "4 of 12"},
            {"id": "h", "kind": "file", "path": str(Path(d) / "f.py"), "pattern": "whisper"},
            {"id": "i", "kind": "file", "path": str(Path(d) / "nope.json"), "pattern": "x"}]))
    global _gh
    real_gh, answers = _gh, iter([
        (0, '{"state": "MERGED", "mergeCommit": {"oid": "f31c0d18abc"}}'), (0, '{"state": "OPEN"}'),
        (0, '{"state": "CLOSED", "mergeCommit": null}'), (1, "")])
    _gh = lambda *a: subprocess.CompletedProcess(a, *next(answers), "no such PR")  # noqa: E731
    try:
        rows = run([{"id": k, "kind": "pr", "gh_repo": "o/r", "number": 1} for k in "jklm"])
    finally:
        _gh = real_gh
    got.update((i, v) for i, v, _ in rows)
    want = {"a": "LANDED", "b": "OPEN", "c": "MISSING", "d": "OPEN", "e": "GONE", "f": "MISSING",
            "g": "OPEN", "h": "GONE", "i": "MISSING", "j": "LANDED", "k": "OPEN", "l": "GONE", "m": "MISSING"}
    bad = {k: (got.get(k), v) for k, v in want.items() if got.get(k) != v}
    if not bad and "f31c0d18" not in rows[0][2]:
        bad = {"j": "merge sha not shown"}
    print(f"SELFTEST PASS {len(want)}/{len(want)}" if not bad else f"SELFTEST FAIL {bad}")
    return 0 if not bad else 1


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(_selftest())
    rows = run(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")))
    for i, v, ev in rows:
        print(f"{i:<10} {v:<8} {ev}")
    print(f"items={len(rows)} " + " ".join(f"{k}={sum(1 for _, v, _ in rows if v == k)}"
                                           for k in ("LANDED", "OPEN", "GONE", "MISSING")))
