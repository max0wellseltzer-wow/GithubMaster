"""One table for a repo and its submodules: branch, ahead/behind its upstream, changed files, and whether the root's
recorded pointer equals the submodule's checked-out commit. Read-only (with --fetch it runs `git fetch`, nothing else).

    python tree_status.py <repo root> [--fetch]
    python tree_status.py --selftest      (hermetic: temp git repos only)

Columns: repo | branch | ahead | behind | changed | pointer
  ahead    commits not on the upstream yet (unpushed work)
  behind   upstream commits not here (someone pushed; pull or rebase before landing)
  changed  modified + untracked files (`git status --porcelain` lines)
  pointer  for a submodule: "ok", "moved" (checked-out commit differs from what the root records: commit the pointer, or
           it was never pushed), or "-" for the root
A line of attention items follows: what to push, pull or commit (changed files count as "to commit"). Exit 0 always
(it reports; it decides nothing).
"""
from __future__ import annotations

import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path


def git(repo: Path, *args: str) -> tuple[int, str]:
    p = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return p.returncode, p.stdout.strip()


@dataclass
class Row:
    name: str
    branch: str
    ahead: int | None
    behind: int | None
    changed: int
    pointer: str


def status(repo: Path, name: str, pointer: str) -> Row:
    _, branch = git(repo, "rev-parse", "--abbrev-ref", "HEAD")
    code, counts = git(repo, "rev-list", "--left-right", "--count", "HEAD...@{upstream}")
    ahead = behind = None
    if code == 0 and counts:
        a, b = counts.split()
        ahead, behind = int(a), int(b)
    _, porcelain = git(repo, "status", "--porcelain")
    changed = len([ln for ln in porcelain.splitlines() if ln.strip()])
    return Row(name, branch, ahead, behind, changed, pointer)


def submodules(root: Path) -> list[tuple[str, str]]:
    """(path, 'ok' | 'moved' | 'missing') from `git submodule status` (+ = checked-out commit differs, - = not set up)."""
    _, out = git(root, "submodule", "status")
    found = []
    for line in out.splitlines():
        if not line.strip():
            continue
        flag, rest = line[0], line[1:].split()
        found.append((rest[1], {"+": "moved", "-": "missing"}.get(flag, "ok")))
    return found


def collect(root: Path, fetch: bool = False) -> list[Row]:
    repos = [(root, root.name, "-")] + [(root / p, p, s) for p, s in submodules(root)]
    rows = []
    for repo, name, pointer in repos:
        if not (repo / ".git").exists():
            rows.append(Row(name, "?", None, None, 0, pointer))
            continue
        if fetch:
            git(repo, "fetch", "-q")
        rows.append(status(repo, name, pointer))
    return rows


def attention(rows: list[Row]) -> list[str]:
    out = []
    for r in rows:
        if r.ahead:
            out.append(f"{r.name}: {r.ahead} commit(s) not pushed")
        if r.behind:
            out.append(f"{r.name}: {r.behind} upstream commit(s) not here - pull/rebase before landing")
        if r.changed:
            # The table showed 11 changed files while the footer said "Nothing to push, pull or commit." (survey
            # 2026-10-24): uncommitted changes are attention items too.
            out.append(f"{r.name}: {r.changed} changed file(s) not committed")
        if r.ahead is None and r.branch not in ("?", "HEAD"):
            out.append(f"{r.name}: branch {r.branch} has no upstream")
        if r.branch == "HEAD":
            out.append(f"{r.name}: detached HEAD")
        if r.pointer == "moved":
            out.append(f"{r.name}: root pointer differs from the checked-out commit - commit the pointer (after pushing)")
        if r.pointer == "missing":
            out.append(f"{r.name}: submodule not checked out")
    return out


def render(rows: list[Row]) -> str:
    def cell(v: int | None) -> str:
        return "?" if v is None else str(v)
    lines = ["| repo | branch | ahead | behind | changed | pointer |", "|---|---|---|---|---|---|"]
    lines += [f"| {r.name} | {r.branch} | {cell(r.ahead)} | {cell(r.behind)} | {r.changed} | {r.pointer} |" for r in rows]
    todo = attention(rows)
    lines += ["", "Attention:" if todo else "Nothing to push, pull or commit."] + [f"- {t}" for t in todo]
    return "\n".join(lines)


def _rmtree(path: Path) -> None:
    """shutil.rmtree that also removes git's read-only object files on Windows."""
    import os
    import shutil
    import stat

    def _retry(func, p, _exc):
        os.chmod(p, stat.S_IWRITE)
        func(p)
    if sys.version_info >= (3, 12):
        shutil.rmtree(path, onexc=_retry)
    else:
        shutil.rmtree(path, onerror=_retry)


def _selftest() -> bool:
    """Hermetic: pure checks on attention/render, then a temp bare "origin" and a clone (fetch only from the temp
    origin). Prints PASS/FAIL per check."""
    import tempfile

    ok: dict[str, bool] = {}
    clean = [Row("root", "main", 0, 0, 0, "-"), Row("sub", "main", 0, 0, 0, "ok")]
    ok["a clean tree has no attention items"] = (attention(clean) == []
                                                 and "Nothing to push, pull or commit." in render(clean))
    todo = attention([Row("sub", "main", 2, 3, 0, "moved")])
    ok["planted: unpushed + upstream + moved pointer are all named"] = (
        "sub: 2 commit(s) not pushed" in todo and any(t.startswith("sub: 3 upstream") for t in todo)
        and any("root pointer differs" in t for t in todo))
    ok["no upstream / detached / missing submodule are named"] = (
        attention([Row("a", "feat", None, None, 0, "-")]) == ["a: branch feat has no upstream"]
        and attention([Row("b", "HEAD", None, None, 0, "-")]) == ["b: detached HEAD"]
        and attention([Row("c", "?", None, None, 0, "missing")]) == ["c: submodule not checked out"])
    ok["render prints '?' for unknown counts"] = "| a | feat | ? | ? | 0 | - |" in render([Row("a", "feat", None, None, 0, "-")])
    dirty = [Row("Autotrade", "master", 0, 0, 11, "-"), Row("tv-forward", "master", 0, 0, 1, "ok"),
             Row("tv-screener", "master", 0, 0, 1, "ok")]
    ok["survey 2026-10-24: changed files alone are named; the footer is not 'Nothing to push, pull or commit'"] = (
        attention(dirty) == ["Autotrade: 11 changed file(s) not committed", "tv-forward: 1 changed file(s) not committed",
                             "tv-screener: 1 changed file(s) not committed"]
        and "Nothing to push, pull or commit." not in render(dirty) and "Attention:" in render(dirty))

    tmp = Path(tempfile.mkdtemp(prefix="tree_status_selftest_"))
    try:
        def g(cwd: Path, *args: str) -> None:
            subprocess.run(["git", "-c", "user.name=selftest", "-c", "user.email=selftest@invalid", *args],
                           cwd=cwd, check=True, capture_output=True)
        origin, root = tmp / "origin.git", tmp / "root"
        g(tmp, "init", "-q", "--bare", "-b", "main", str(origin))
        g(tmp, "init", "-q", "-b", "main", str(root))
        (root / "a.txt").write_text("a\n", encoding="utf-8")
        g(root, "add", "a.txt")
        g(root, "commit", "-q", "-m", "a")
        g(root, "remote", "add", "origin", str(origin))
        g(root, "push", "-q", "-u", "origin", "main")
        rows = collect(root, fetch=True)
        ok["temp repo: in sync with its temp origin -> 0 ahead, 0 behind"] = (
            len(rows) == 1 and (rows[0].ahead, rows[0].behind, rows[0].changed) == (0, 0, 0))
        (root / "b.txt").write_text("b\n", encoding="utf-8")
        g(root, "add", "b.txt")
        g(root, "commit", "-q", "-m", "b")
        (root / "dirty.txt").write_text("x\n", encoding="utf-8")
        r = collect(root)[0]
        ok["planted: an unpushed commit and an untracked file are counted"] = (r.ahead, r.behind, r.changed) == (1, 0, 1)
        r = collect(tmp)[0]
        ok["a non-repo folder reports '?' instead of crashing"] = r.branch == "?" and r.ahead is None
    except Exception as e:  # a crash is a FAIL line, not a traceback
        ok[f"temp-repo checks ran ({type(e).__name__}: {e})"] = False
    finally:
        _rmtree(tmp)
    for name, passed in ok.items():
        print(f"{'PASS' if passed else 'FAIL'} {name}")
    return all(ok.values())


def main(argv: list[str]) -> int:
    if argv and argv[0] == "--selftest":
        return 0 if _selftest() else 1
    if not argv:
        print(__doc__)
        return 2
    print(render(collect(Path(argv[0]), "--fetch" in argv)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
