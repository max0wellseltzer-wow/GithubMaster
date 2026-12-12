"""recent_writes - every file written under a root since time T, grouped by top-level folder, git status per file.

    python recent_writes.py ROOT (--since ISO | --minutes N | --since-file PATH) [--skip REGEX] [--no-git]
                            [--hide IGNORED] [--max-per-group 40] [--json]
    python recent_writes.py --selftest

--since-file uses that file's modification time (e.g. the last state packet). Pruned always: .git, __pycache__,
node_modules, .venv, venv, .pytest_cache, .mypy_cache, .ruff_cache, .tox, and any path matching --skip (default:
personal-notes folders). Each file is labelled by the git repo that contains it (nearest folder with .git,
submodules included): UNTRACKED, MODIFIED (tracked, differs from HEAD), COMMITTED (tracked, clean - written then
committed, or touched without change), IGNORED, or NO-GIT. Git is asked once per repo (ls-files, diff, ignored
list), never per file. Read-only. Exit 0 files found, 1 none, 2 bad args.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

PRUNE = {".git", "__pycache__", "node_modules", ".venv", "venv", ".pytest_cache", ".mypy_cache", ".ruff_cache", ".tox"}


def walk(root: Path, since: float, skip: re.Pattern | None) -> list:
    out = []
    stack = [root]
    while stack:
        d = stack.pop()
        try:
            it = list(os.scandir(d))
        except OSError:
            continue
        for e in it:
            if skip and skip.search(e.path.replace("\\", "/")):
                continue
            try:
                if e.is_dir(follow_symlinks=False):
                    if e.name not in PRUNE:
                        stack.append(Path(e.path))
                elif e.is_file(follow_symlinks=False):
                    m = e.stat().st_mtime
                    if m >= since:
                        out.append((Path(e.path), m))
            except OSError:
                continue
    return out


def repo_of(p: Path, root: Path, cache: dict) -> Path | None:
    d = p.parent
    chain = []
    while True:
        if d in cache:
            r = cache[d]
            break
        chain.append(d)
        if (d / ".git").exists():
            r = d
            break
        if d == root or d.parent == d:
            r = None
            break
        d = d.parent
    for c in chain:
        cache[c] = r
    return r


def _git(repo: Path, *args: str) -> set:
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True)
    if r.returncode != 0:
        return set()
    return {x.decode("utf-8", "replace") for x in r.stdout.split(b"\0") if x}


def git_state(repo: Path) -> dict:
    return {"tracked": _git(repo, "ls-files", "-z"),
            "modified": _git(repo, "diff", "--name-only", "-z", "HEAD"),
            "ignored": _git(repo, "ls-files", "-z", "--others", "--ignored", "--exclude-standard", "--directory")}


def label(rel: str, st: dict) -> str:
    if rel in st["modified"]:
        return "MODIFIED"
    if rel in st["tracked"]:
        return "COMMITTED"
    if rel in st["ignored"] or any(i.endswith("/") and rel.startswith(i) for i in st["ignored"]):
        return "IGNORED"
    return "UNTRACKED"


def survey(root: Path, since: float, skip: re.Pattern | None, use_git: bool = True) -> dict:
    files = walk(root, since, skip)
    cache: dict = {}
    states: dict = {}
    groups: dict = {}
    for p, m in sorted(files, key=lambda x: -x[1]):
        rel_root = p.relative_to(root)
        group = rel_root.parts[0] if len(rel_root.parts) > 1 else "."
        lab = "NO-GIT"
        if use_git:
            repo = repo_of(p, root, cache)
            if repo is not None:
                if repo not in states:
                    states[repo] = git_state(repo)
                lab = label(p.relative_to(repo).as_posix(), states[repo])
        groups.setdefault(group, []).append({"path": rel_root.as_posix(), "mtime": m, "git": lab})
    return groups


def parse_since(a) -> float:
    if a.since:
        t = datetime.fromisoformat(a.since.replace("Z", "+00:00"))
        return (t if t.tzinfo else t.astimezone()).timestamp()
    if a.minutes is not None:
        return time.time() - 60 * a.minutes
    return Path(a.since_file).stat().st_mtime


def main(argv: list) -> int:
    ap = argparse.ArgumentParser(description="files written under ROOT since T, grouped, with git status")
    ap.add_argument("root", nargs="?")
    ap.add_argument("--since")
    ap.add_argument("--minutes", type=float)
    ap.add_argument("--since-file")
    ap.add_argument("--skip", default=r"personal ?notes")
    ap.add_argument("--no-git", action="store_true")
    ap.add_argument("--hide", default="", help="comma list of git labels to leave out, e.g. IGNORED")
    ap.add_argument("--max-per-group", type=int, default=40)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return _selftest()
    if not a.root or not Path(a.root).is_dir() or sum(x is not None for x in (a.since, a.minutes, a.since_file)) != 1:
        print("bad args: ROOT (a folder) and exactly one of --since / --minutes / --since-file", file=sys.stderr)
        return 2
    try:
        since = parse_since(a)
    except (ValueError, OSError) as ex:
        print(f"bad args: {ex}", file=sys.stderr)
        return 2
    root = Path(a.root).resolve()
    groups = survey(root, since, re.compile(a.skip, re.I) if a.skip else None, not a.no_git)
    hide = {h.strip().upper() for h in a.hide.split(",") if h.strip()}
    groups = {g: [r for r in v if r["git"] not in hide] for g, v in groups.items()}
    groups = {g: v for g, v in groups.items() if v}
    if a.json:
        print(json.dumps(groups))
        return 0 if groups else 1
    n = sum(len(v) for v in groups.values())
    print(f"recent-writes: {n} files under {root} since {datetime.fromtimestamp(since, timezone.utc):%Y-%m-%d %H:%M}Z")
    for g, rows in sorted(groups.items(), key=lambda kv: -max(r["mtime"] for r in kv[1])):
        counts: dict = {}
        for r in rows:
            counts[r["git"]] = counts.get(r["git"], 0) + 1
        print(f"  [{g}] {len(rows)} files  " + " ".join(f"{k}={v}" for k, v in sorted(counts.items())))
        for r in rows[:a.max_per_group]:
            t = datetime.fromtimestamp(r["mtime"], timezone.utc).strftime("%m-%d %H:%M")
            print(f"    {t}Z  {r['git']:9s}  {r['path']}")
        if len(rows) > a.max_per_group:
            print(f"    ... {len(rows) - a.max_per_group} more")
    return 0 if n else 1


def _selftest() -> int:
    ok = {}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        root = Path(td)
        old = time.time() - 7200
        def mk(rel: str, t: float | None = None, text: str = "x\n") -> Path:
            p = root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8")
            if t:
                os.utime(p, (t, t))
            return p
        mk("proj/old.txt", old)
        mk("proj/__pycache__/a.pyc")
        mk("proj/node_modules/x.js")
        mk("notes/maxwellsPersonalnotes/secret.md")
        mk("proj/new.txt")
        mk("top.txt")
        repo = root / "proj"
        g = lambda *x: subprocess.run(["git", "-C", str(repo), *x], capture_output=True)
        have_git = g("init", "-q").returncode == 0
        if have_git:
            g("config", "user.email", "t@t"); g("config", "user.name", "t")
            mk("proj/tracked.txt"); mk("proj/.gitignore", None, "ign.log\n")
            g("add", "tracked.txt", ".gitignore"); g("commit", "-q", "-m", "x")
            mk("proj/tracked.txt", None, "changed\n"); mk("proj/ign.log"); mk("proj/committed_clean.txt")
            g("add", "committed_clean.txt"); g("commit", "-q", "-m", "y")
        since = time.time() - 600
        groups = survey(root, since, re.compile(r"personal ?notes", re.I))
        paths = {r["path"]: r["git"] for v in groups.values() for r in v}
        ok["an old file is not listed"] = "proj/old.txt" not in paths
        ok["caches and node_modules are pruned"] = not any("__pycache__" in p or "node_modules" in p for p in paths)
        ok["personal-notes paths are skipped"] = not any("secret.md" in p for p in paths)
        ok["a new file outside any repo is NO-GIT in group '.'"] = paths.get("top.txt") == "NO-GIT" and "." in groups
        if have_git:
            ok["an untracked new file is UNTRACKED"] = paths.get("proj/new.txt") == "UNTRACKED"
            ok["a changed tracked file is MODIFIED"] = paths.get("proj/tracked.txt") == "MODIFIED"
            ok["a written-then-committed file is COMMITTED"] = paths.get("proj/committed_clean.txt") == "COMMITTED"
            ok["an ignored file is IGNORED"] = paths.get("proj/ign.log") == "IGNORED"
        else:
            print("SKIP git labels (git not available)")
        ok["files group by top-level folder"] = "proj" in groups
        ok["exit 2 without a time bound"] = main([str(root)]) == 2
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print("SELFTEST " + ("OK" if all(ok.values()) else "FAILED"))
    return 0 if all(ok.values()) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
